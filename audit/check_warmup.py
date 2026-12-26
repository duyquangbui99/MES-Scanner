"""Audit 5: how much history a live scanner must load so its indicators equal the backtest's (development MES only).

    uv run python audit/check_warmup.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import research as rs  # noqa: E402
from quant import rules as qr  # noqa: E402

COLS = ["atr", "ema", "ema_slope3", "ema34", "vwap", "vwap_sd", "rel_vol", "atr_rel", "rsi2"]


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    target_days = [pd.Timestamp(d) for d in ("2025-06-11", "2024-08-20", "2022-10-13")]
    rows = []
    for day in target_days:
        seg = bars.loc[bars["trading_day"] == day, "segment"].iloc[0]
        hist = bars[(bars["segment"] == seg) & (bars["trading_day"] <= day)]  # the backtest: everything since the contract became front month
        full = rs.add_research_columns(qr.add_columns(qf.build_features(hist, cfg, 5), 5))
        ref = full[(full["trading_day"] == day) & full["rth"]]
        days = sorted(hist["trading_day"].unique())
        for k in (1, 2, 3, 5, 10, 21, 30):
            if k >= len(days):
                continue
            part = hist[hist["trading_day"] >= days[-1 - k]]
            p = rs.add_research_columns(qr.add_columns(qf.build_features(part, cfg, 5), 5))
            p = p[(p["trading_day"] == day) & p["rth"]].reindex(ref.index)
            for c in COLS:
                a, b = ref[c].astype(float), p[c].astype(float)
                both = a.notna() & b.notna()
                rows.append({"day": day.date(), "history days": k, "col": c, "missing live": float((a.notna() & b.isna()).mean()),
                             "max |diff|": float((a[both] - b[both]).abs().max()) if both.any() else np.nan})
    t = pd.DataFrame(rows).groupby(["col", "history days"]).agg({"missing live": "max", "max |diff|": "max"}).unstack("history days")
    pd.set_option("display.width", 250)
    print(t.round(4).to_string())


if __name__ == "__main__":
    main()
