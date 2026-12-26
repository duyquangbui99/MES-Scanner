"""Backtest one round of entry rules on the development data, split into discovery and validation periods.

    uv run python scripts/run_rules.py --round 5

A rule QUALIFIES only if, in BOTH periods, it has at least MIN_TRADES trades and a positive net expectancy (after costs), and the
confidence range of its VALIDATION expectancy (resampled by day) is above zero at a level that tightens with every rule tried
(Bonferroni: 1 - 0.05 / rules tried). Win rate is reported but is not a pass criterion: it is easy to inflate with a small
target and says nothing about profit. The holdout is never loaded.

Each rule is appended to experiments/log.jsonl once per (rule, config); re-running a round re-reports without double counting.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import backtest as bt  # noqa: E402
from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import rules as qr  # noqa: E402
from quant import stats as st  # noqa: E402

SPLIT = pd.Timestamp("2024-01-01")  # discovery: 2019-05 .. 2023-12; validation: 2024-01 .. 2026-03-24 (development data only)
MIN_TRADES = 150


def logged(round_no: int | None = None) -> list[dict]:
    log = ROOT / "experiments" / "log.jsonl"
    rows = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    return [r for r in rows if r["name"].startswith("rule:") and (round_no is None or r["results"].get("round") == round_no)]


def period(o: pd.DataFrame, which: str) -> pd.DataFrame:
    return o[o["trading_day"] < SPLIT] if which == "discovery" else o[o["trading_day"] >= SPLIT]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--round", type=int, required=True)
    args = ap.parse_args()
    cfg = qc.load()
    bars, _ = qd.load_clean(ROOT / "data" / "clean", cfg.instrument.name)
    tf = qr.FRAME_MINUTES[args.round]
    f = qr.add_columns(qf.build_features(bars, cfg, tf), tf)
    tape = bt.Tape.from_bars(bars)
    sig_data = {"bars": len(bars), "last_day": str(bars["trading_day"].max().date())}
    seen = {(r["name"], r["config_sha"]) for r in logged()}
    n_before = len({r["name"] for r in logged() if r["results"].get("round", 99) < args.round})
    tried = n_before + len(qr.ROUNDS[args.round])
    alpha = 0.05 / tried  # every rule tried so far counts against each one
    lines = [f"# Entry-rule search, round {args.round}", "",
             f"{tf}-minute bars | rules tried before this round: {n_before}, including it: {tried} | validation range at {100 * (1 - alpha):.2f}% confidence (Bonferroni) | "
             f"config `{cfg.sha}` | discovery < {SPLIT.date()} <= validation | holdout untouched", ""]
    rows = []
    for rule in qr.ROUNDS[args.round]:
        name = rule.__name__
        if getattr(rule, "direct", False):
            o = rule(bars, cfg)
            n_signals = len(o)
        else:
            s = qr.signals(f, cfg, rule)
            o = bt.simulate_all(tape, s, cfg) if len(s) else pd.DataFrame()
            n_signals = len(s)
        row = {"rule": name, "signals": n_signals}
        ok = True
        for which in ("discovery", "validation"):
            d = st.summarize(period(o, which)) if len(o) else {"trades": 0}
            tag = which[:3]
            row[f"n_{tag}"], row[f"win_{tag}"] = d["trades"], d.get("win_rate", float("nan"))
            row[f"exp_{tag}"], row[f"pf_{tag}"] = d.get("expectancy", float("nan")), d.get("profit_factor", float("nan"))
            ok &= d["trades"] >= MIN_TRADES and d.get("expectancy", -1) > 0
        val = period(o, "validation") if len(o) else o
        row["val_low_95"] = st.bootstrap_expectancy(val)[0] if len(val) else float("nan")
        row["val_low_adj"] = st.bootstrap_expectancy(val, alpha=alpha)[0] if len(val) else float("nan")
        row["qualifies"] = bool(ok and row["val_low_adj"] > 0)
        rows.append(row)
        if (f"rule:{name}", cfg.sha) not in seen:
            st.log_experiment(f"rule:{name}", cfg, sig_data, {"round": args.round, **{k: (None if pd.isna(v) else v) for k, v in row.items() if k != "rule"}})
    t = pd.DataFrame(rows).set_index("rule")
    show = t[["signals", "n_dis", "win_dis", "exp_dis", "pf_dis", "n_val", "win_val", "exp_val", "pf_val", "val_low_95", "val_low_adj", "qualifies"]]
    lines += [show.round(3).to_markdown(), "", f"- qualifies (net expectancy > 0 in both periods, at least {MIN_TRADES} trades in each, validation range above zero at the adjusted level): "
              f"{int(t['qualifies'].sum())} of {len(t)}", f"- positive in discovery: {int((t['exp_dis'] > 0).sum())} of {len(t)}; positive in both periods: {int(((t['exp_dis'] > 0) & (t['exp_val'] > 0)).sum())}"]
    out = ROOT / "reports" / f"rules_round{args.round}.md"
    out.write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
