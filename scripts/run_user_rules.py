"""Backtest the five rules as written, on MES 2019-05..2026-03 (development data) and ES 2010-06..2019-05 (out of sample).

    uv run python scripts/run_user_rules.py

POINTS, per contract. 'net' = after slippage (a tick on the entry and on every stop or time exit), BEFORE commission (config/baseline_points.yaml).
'gross' = no costs at all. 'taken' = one position at a time, nothing else. The MES holdout is never loaded.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import backtest as bt  # noqa: E402
from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import edge_report as er  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import rules as qr  # noqa: E402
from quant import stats as st  # noqa: E402
from quant import user_rules as ur  # noqa: E402

MES_COMMISSION_PTS = 0.5  # $2.50 a round trip / $5 a point, shown as a separate line so it can be subtracted by hand
OUT = ROOT / "reports" / "user_rules"


def run_dataset(name, bars, cfg, free):
    f = qr.add_columns(qf.build_features(bars, cfg, 5), 5)
    tape = bt.Tape.from_bars(bars)
    res = {}
    for label, rule in ur.RULES.items():
        s = rule(f, cfg)
        o = bt.simulate_all(tape, s, cfg) if len(s) else pd.DataFrame()
        g = bt.simulate_all(tape, s, free) if len(s) else pd.DataFrame()
        res[label] = {"signals": len(s), "all": o, "gross": g, "taken": bt.sequential(o).query("taken") if len(o) else o}
    return res


def card(r):
    o, g, t = r["all"], r["gross"], r["taken"]
    if len(o) == 0:
        return {"signals": r["signals"], "trades": 0}
    h = er.headline(t, 1.0)
    lo, hi = st.bootstrap_expectancy(t)
    return {"signals": r["signals"], "skipped": r["signals"] - len(o), "all trades": len(o), "taken": len(t), "win": h["win_rate"], "breakeven": h["breakeven_win_rate"],
            "avg win": h["avg_win_usd"], "avg loss": h["avg_loss_usd"], "avg R win/loss": f"{h['avg_win_r']:+.2f}/{h['avg_loss_r']:+.2f}", "PF": h["profit_factor"],
            "net pts/trade": h["expectancy_usd"], "95% range": f"{lo:+.2f} to {hi:+.2f}", "after MES comm.": h["expectancy_usd"] - MES_COMMISSION_PTS,
            "gross pts/trade": g["pnl_pts"].mean(), "all-signals net": o["pnl_pts"].mean(), "total pts": h["total_usd"], "max DD pts": h["max_drawdown_usd"],
            "losing streak": h["longest_losing_streak"], "avg hold min": h["avg_hold_minutes"]}


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    free = copy.deepcopy(cfg)
    free.costs.commission_round_trip_points, free.costs.slippage_ticks, free.costs.target_through_ticks = 0, 0, 0
    data = {"MES 2019-05 to 2026-03": qd.load_clean(ROOT / "data" / "clean", "MES")[0], "ES 2010-06 to 2019-05 (out of sample)": qd.load_clean(ROOT / "data" / "clean", "ES")[0]}
    OUT.mkdir(parents=True, exist_ok=True)
    out = ["# The five rules as written, backtested", "",
           f"Points per contract. net = after slippage (1 tick on the entry and on stop/time exits; targets are limit fills that must trade 1 tick through), BEFORE commission; "
           f"'after MES comm.' subtracts {MES_COMMISSION_PTS} pt ($2.50). gross = no costs at all. taken = one position at a time. Entries 8:30-14:00 CT, flat by 3 PM CT, no other time stop. "
           f"config `{cfg.sha}`. MES holdout untouched.", ""]
    allres = {}
    for ds, bars in data.items():
        allres[ds] = run_dataset(ds, bars, cfg, free)
        tbl = pd.DataFrame({k: card(v) for k, v in allres[ds].items()}).T
        out += [f"## {ds}", tbl.round(3).to_markdown(), ""]
        yr = pd.DataFrame({k: v["taken"].groupby(v["taken"]["trading_day"].dt.year)["pnl_pts"].sum() for k, v in allres[ds].items() if len(v["taken"])})
        out += ["Total net points by year (taken trades):", yr.round(0).to_markdown(), ""]
        side = pd.DataFrame({k: v["taken"].groupby(v["taken"]["side"].map({1: "long", -1: "short"}))["pnl_pts"].agg(["size", "mean"]) .stack() for k, v in allres[ds].items() if len(v["taken"])})
        out += ["Long vs short (trades, net points per trade):", side.round(2).to_markdown(), ""]
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for label in ur.RULES:
        fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
        for ax, (ds, res) in zip(axes, allres.items()):
            t = res[label]["taken"]
            if len(t):
                t = t.sort_values("entry_time")
                ax.plot(t["entry_time"], t["pnl_pts"].cumsum(), lw=0.9)
            ax.axhline(0, color="grey", lw=0.5)
            ax.set_title(f"{label}: {ds.split(' (')[0]}", fontsize=9)
            ax.set_ylabel("cumulative net points")
            ax.grid(alpha=0.2)
        fig.tight_layout()
        fig.savefig(OUT / f"{label.split()[0]}.png", dpi=100)
        plt.close(fig)
    for ds, res in allres.items():
        for label, r in res.items():
            if len(r["all"]):
                st.log_experiment(f"user:{label}", cfg, {"dataset": ds}, {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v) for k, v in card(r).items()})
    (ROOT / "reports" / "user_rules.md").write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
