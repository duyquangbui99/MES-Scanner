"""Replay parity harness over MES development sessions (quant/replay.py). The gate for any live display (docs/scanner_design.md).

    uv run python scripts/replay_parity.py            # 24 sessions, every 5-minute close in the forecast hours
    uv run python scripts/replay_parity.py --quick    # every 30 minutes

Writes reports/replay/parity.md and mismatches.csv; exits 1 if any value differs. Development data only (the holdout is never read).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import calendar as cal  # noqa: E402
from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import replay as rp  # noqa: E402
from quant import scanner as sc  # noqa: E402
from quant import volmodel as vm  # noqa: E402

SPECIAL = {"FOMC day": ["2025-12-10", "2026-03-18"], "CPI day": ["2026-01-13"], "jobs-report day": ["2025-12-16"],
           "daylight-saving Monday": ["2025-03-10", "2025-11-03"], "after a holiday half session": ["2026-01-20"], "high volatility": ["2025-04-07"]}
TOTAL = 24
HISTORY = 50


def pick_sessions(bars: pd.DataFrame) -> list[tuple[pd.Timestamp, str]]:
    days = sorted(bars["trading_day"].unique())
    eligible = days[HISTORY:-1]
    bad = set(bars.loc[bars["degraded"], "trading_day"])
    ok = lambda d: d in set(eligible) and d not in bad
    out = []
    seg_start = bars.groupby("segment")["trading_day"].min().sort_values()
    out += [(d, "roll day (first day of a new contract)") for d in seg_start[seg_start.isin(eligible)].tail(2)]
    half = [d for d in eligible if cal.early_close([d])[0] and ok(d)]
    for halt, kind in ((cal.HOLIDAY_HALT, "holiday session, halts 12:00"), (cal.NYSE_EARLY_HALT, "stock-market half day, halts 12:15")):
        out += [(d, f"half day ({kind})") for d in [d for d in half if cal.halt_minute([d])[0] == halt][-1:]]
    for why, ds in SPECIAL.items():
        out += [(pd.Timestamp(d), why) for d in ds if ok(pd.Timestamp(d))]
    merged: dict = {}
    for d, why in out:
        merged[d] = f"{merged[d]}; {why}" if d in merged else why  # one replay per day, all its reasons
    rng = np.random.default_rng(2026)
    pool = [d for d in eligible if ok(d) and d not in merged and not cal.early_close([d])[0]]
    merged |= {d: "ordinary (random)" for d in rng.choice(pool, TOTAL - len(merged), replace=False)}
    return sorted(merged.items())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    models = sc.load_models()
    frames = rp.batch_frames(bars, cfg)
    rows, bad = [], []
    for day, why in pick_sessions(bars):
        r = rp.replay_session(bars, day, cfg, models, frames, history_sessions=HISTORY, every=6 if args.quick else 1)
        rows.append({"session": str(day.date()), "kind": why, "snapshots": r["checks"], "with forecast": r["with_forecast"],
                     "mismatched values": len(r["mismatches"]), "seconds per snapshot": round(r["seconds_per_snapshot"], 2)})
        bad += [(str(day.date()), *m) for m in r["mismatches"]]
        print(f"{day.date()} {why:38s} {r['checks']:3d} snapshots, {len(r['mismatches'])} mismatched values")
    t = pd.DataFrame(rows)
    out = ROOT / "reports" / "replay"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(bad, columns=["session", "at", "field", "engine", "batch"]).to_csv(out / "mismatches.csv", index=False)
    L = ["# Replay parity: live-style snapshots against the research's batch computation", "",
         f"Each session is replayed one finished 1-minute bar at a time into the reference engine, which keeps only the {HISTORY} sessions before it "
         "(what a live process would load). At every 5-minute close in the forecast hours (8:35 CT to an hour before flat-by) every unrounded "
         "value behind the snapshot (all twelve forecasts with their intervals, price, ATR, VWAP, the six levels, gap, trend, relative volume and "
         "volatility) is compared with the research's frames computed on the whole history. Tolerance 1e-6. MES development data only.", "",
         f"**Result: {int(t['snapshots'].sum()):,} snapshots over {len(t)} sessions, {len(bad)} mismatched values.** "
         f"Median time per snapshot: {t['seconds per snapshot'].median():.2f} s.", "", t.set_index("session").to_markdown(), ""]
    if bad:
        L += ["## First mismatches", pd.DataFrame(bad[:30], columns=["session", "at", "field", "engine", "batch"]).to_markdown(index=False)]
    (out / "parity.md").write_text("\n".join(L))
    print("\n".join(L[4:6]))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
