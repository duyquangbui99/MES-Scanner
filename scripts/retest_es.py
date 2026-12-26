"""Out-of-sample retest on ES 2010-06 to 2019-05, data no rule was built or chosen on.

    uv run python scripts/retest_es.py

Results are in POINTS, net of slippage (1 tick each way, the same 0.25 points on ES and MES) and BEFORE commission, which differs by
contract and is converted by hand (config/baseline_points.yaml). Frozen rules only: nothing is tuned here.
Pre-registered confirmations (4 tests, so ranges are at 98.75% confidence): gap_go, slow_orb, overnight_drift, daily gap_fade.
Every other rule is run too, as a descriptive table; it is not used to pick anything.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import backtest as bt  # noqa: E402
from quant import config as qc  # noqa: E402
from quant import daily as qd2  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import rules as qr  # noqa: E402
from quant import setups as qs  # noqa: E402
from quant import stats as st  # noqa: E402

CONFIRM = ["gap_go", "slow_orb", "overnight_drift", "daily_gap_fade"]
ALPHA = 0.05 / len(CONFIRM)


class Data:
    """One dataset's bars with its feature frames built once per bar size."""

    def __init__(self, bars, cfg):
        self.bars, self.cfg, self.frames = bars, cfg, {}
        self.tape = bt.Tape.from_bars(bars)

    def frame(self, tf):
        if tf not in self.frames:
            self.frames[tf] = qr.add_columns(qf.build_features(self.bars, self.cfg, tf), tf)
        return self.frames[tf]

    def run(self, name):
        cfg = self.cfg
        if name == "daily_gap_fade":
            t = qd2.target_set(qd2.daily_table(self.bars, cfg), "rth")
            cost = 2 * cfg.costs.slippage_ticks * cfg.instrument.tick
            x = qd2.pnl(t, -np.sign(t["gap"]), cost)
            return pd.DataFrame({"trading_day": t.index, "entry_time": t.index.tz_localize("UTC"), "pnl_pts": x.to_numpy(), "reason": "timeout", "both_touched": False})
        if name in ("sweep", "pullback"):
            s = qs.find_signals(self.frame(5), cfg)
            return bt.simulate_all(self.tape, s[s["setup"] == name].reset_index(drop=True), cfg)
        rule = next(r for rs in qr.ROUNDS.values() for r in rs if r.__name__ == name)
        if getattr(rule, "direct", False):
            return rule(self.bars, cfg)
        tf = next(qr.FRAME_MINUTES[n] for n, rs in qr.ROUNDS.items() if rule in rs)
        s = qr.signals(self.frame(tf), cfg, rule)
        return bt.simulate_all(self.tape, s, cfg) if len(s) else pd.DataFrame()


def line(o, alpha):
    if o is None or len(o) == 0:
        return {"n": 0, "net": np.nan, "win": np.nan, "pf": np.nan, "low": np.nan}
    d = st.summarize(o)
    return {"n": d["trades"], "net": d["expectancy"], "win": d["win_rate"], "pf": d["profit_factor"], "low": st.bootstrap_expectancy(o, alpha=alpha)[0]}


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    es = Data(qd.load_clean(ROOT / "data" / "clean", "ES")[0], cfg)
    mes = Data(qd.load_clean(ROOT / "data" / "clean", "MES")[0], cfg)
    sig = {"es_days": int(es.bars["trading_day"].nunique()), "es_last": str(es.bars["trading_day"].max().date())}
    out = ["# Retest on ES 2010-06 to 2019-05 (never used to build or pick a rule)", "",
           f"Points per trade, net of slippage, before commission. config `{cfg.sha}`. Confirmations at {100 * (1 - ALPHA):.2f}% confidence (4 tests). ES: {sig['es_days']} trading days; MES development data for comparison.", ""]
    rows = []
    for name in CONFIRM:
        e, m = line(es.run(name), ALPHA), line(mes.run(name), ALPHA)
        rows.append({"rule": name, "ES n": e["n"], "ES net": e["net"], "ES win": e["win"], "ES PF": e["pf"], "ES low": e["low"], "MES n": m["n"], "MES net": m["net"], "MES PF": m["pf"],
                     "confirmed": bool(e["n"] >= 150 and e["net"] > 0 and e["low"] > 0)})
        st.log_experiment(f"confirm:{name}", cfg, sig, {k: (None if pd.isna(v) else v) for k, v in rows[-1].items() if k != "rule"})
    t = pd.DataFrame(rows).set_index("rule")
    out += ["## Pre-registered confirmations", t.round(3).to_markdown(), "", f"- confirmed: {int(t['confirmed'].sum())} of {len(t)}", ""]
    per_year = {}
    for name in CONFIRM:
        o = es.run(name)
        per_year[name] = o.groupby(o["trading_day"].dt.year)["pnl_pts"].mean()
    out += ["Net points per trade by ES year:", pd.DataFrame(per_year).round(2).to_markdown(), ""]
    names = ["sweep", "pullback"] + [r.__name__ for rs in qr.ROUNDS.values() for r in rs]
    desc = []
    for name in names:
        e, m = line(es.run(name), 0.05), line(mes.run(name), 0.05)
        desc.append({"rule": name, "ES n": e["n"], "ES net": e["net"], "ES PF": e["pf"], "MES n": m["n"], "MES net": m["net"], "MES PF": m["pf"]})
    d = pd.DataFrame(desc).set_index("rule")
    out += ["## Every other rule on the same two datasets (descriptive: not used to pick anything)", d.round(3).to_markdown(), "",
            f"- positive on ES: {int((d['ES net'] > 0).sum())} of {len(d)}; positive on both ES and MES: {int(((d['ES net'] > 0) & (d['MES net'] > 0)).sum())}"]
    (ROOT / "reports" / "retest_es.md").write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
