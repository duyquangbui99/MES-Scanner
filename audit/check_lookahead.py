"""Audit 1: look-ahead and live parity on real data (development MES only; the holdout is never read).
The check itself lives in quant/lookahead.py and also runs in the test suite (tests/test_truncation.py).

    uv run python audit/check_lookahead.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import lookahead as la  # noqa: E402

DAYS = ["2025-06-11", "2024-03-14", "2021-11-23"]  # an ordinary day, the day after a roll date, a pre-holiday day
CUTS = ["17:30-prev", "07:00", "08:40", "09:10", "11:00", "14:30"]


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    bars_all = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    features, signals = {}, {}
    for day in map(pd.Timestamp, DAYS):
        bars = bars_all[(bars_all["trading_day"] > day - pd.Timedelta(days=70)) & (bars_all["trading_day"] <= day + pd.Timedelta(days=1))]
        f, s = la.check(bars, cfg, day, CUTS)
        for k, v in f.items():
            features.setdefault(k, []).extend((day.date(), *x) for x in v)
        for k, v in s.items():
            signals.setdefault(k, []).extend((day.date(), *x) for x in v)
    print("== feature columns that change when later data is removed (visible rows only) ==")
    print("none" if not features else "\n".join(f"{fr:3s} {col:16s} {hits}" for (fr, col), hits in sorted(features.items())))
    print("\n== signal detectors whose past signals change when later data is removed ==")
    print("none" if not signals else "\n".join(f"{k}: {v}" for k, v in signals.items()))
    print(f"\n{len(la.detectors())} detectors x {len(DAYS)} days x {len(CUTS)} cuts checked")


if __name__ == "__main__":
    main()
