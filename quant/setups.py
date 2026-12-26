"""The two baseline setups (config/baseline.yaml): A, liquidity sweep reversal and B, trend pullback.

A signal is the CLOSE of a 5-minute bar. It fills on the next 1-minute bar's open, which is the signal's `decision` time.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from quant import calendar as cal

LOW_LEVELS = ("pdl", "onl")  # swept from above: long setups
SIGNAL_COLUMNS = ["setup", "side", "decision", "trading_day", "segment", "level", "level_price", "depth_ticks", "bars_to_reclaim", "atr"]


def find_sweeps(f: pd.DataFrame, cfg) -> pd.DataFrame:
    """Long: an RTH 5m bar trades >= sweep_ticks below a low (the bar before it closed at or above it), and a 5m bar
    closes back above within `reclaim_within_bars` bars, the sweep bar counted as the first. The signal is the first
    such reclaiming close. Short is the mirror image at a high."""
    s = cfg.setups.sweep
    tick = cfg.instrument.tick
    reach = s.sweep_ticks * tick
    rows = []
    for day, g in f[f["rth"]].groupby("trading_day", sort=False):
        o, h, l, c, pc = (g[k].to_numpy() for k in ("o", "h", "l", "c", "pc"))
        for name in s.levels:
            known = g[name].dropna()  # the day's level once it exists (the opening range only from 9:00)
            level = known.iloc[0] if len(known) else np.nan
            if np.isnan(level):
                continue
            long = name in LOW_LEVELS
            swept = (l <= level - reach) & (pc >= level) if long else (h >= level + reach) & (pc <= level)
            back = (c > level) if long else (c < level)
            wrong_side = ~back  # closes still beyond the level
            for j in range(len(g)):
                if not back[j]:
                    continue
                for d in range(s.reclaim_within_bars):
                    k = j - d
                    if k < 0:
                        break
                    if swept[k] and wrong_side[k:j].all():
                        depth = (level - l[k:j + 1].min()) if long else (h[k:j + 1].max() - level)
                        rows.append((+1 if long else -1, g["avail"].iloc[j], day, g["segment"].iloc[j], name, level, depth / tick, d + 1, g["atr"].iloc[j]))
                        break
    out = pd.DataFrame(rows, columns=["side", "decision", "trading_day", "segment", "level", "level_price", "depth_ticks", "bars_to_reclaim", "atr"])
    out.insert(0, "setup", "sweep")
    return out


def find_pullbacks(f: pd.DataFrame, cfg) -> pd.DataFrame:
    """Long: the 15m EMA is rising, price is above session VWAP, and a 5m bar touches the EMA and closes back above it
    after the previous 5m bar closed above it (a pullback from above, not a bar sitting on the EMA). Short is the mirror."""
    ema, slope, vwap = f["ema"], f["ema_slope"], f["vwap"]
    up = (slope > 0) & (f["c"] > vwap) & (f["l"] <= ema) & (f["c"] > ema) & (f["pc"] > f["ema_prev"])
    down = (slope < 0) & (f["c"] < vwap) & (f["h"] >= ema) & (f["c"] < ema) & (f["pc"] < f["ema_prev"])
    parts = []
    for mask, side in ((up, +1), (down, -1)):
        g = f[mask]
        parts.append(pd.DataFrame({
            "setup": "pullback", "side": side, "decision": g["avail"].to_numpy(), "trading_day": g["trading_day"].to_numpy(),
            "segment": g["segment"].to_numpy(), "level": "ema", "level_price": g["ema"].to_numpy(),
            "depth_ticks": np.nan, "bars_to_reclaim": 1, "atr": g["atr"].to_numpy(),
        }))
    return pd.concat(parts, ignore_index=True)


def restrict(s: pd.DataFrame, f: pd.DataFrame, cfg) -> pd.DataFrame:
    """Keeps signals whose entry falls in the entry window, whose ATR is known and whose day is not degraded. On an early-close day the
    window ends earlier, keeping its usual distance from the (earlier) flat-by time (quant/calendar.py)."""
    if s.empty:
        return s
    # the decision bar's close is where the entry fills: it must fall inside the entry window
    avail = pd.DatetimeIndex(s["decision"])
    lt = avail.tz_convert("America/Chicago")
    mod = (lt.hour * 60 + lt.minute).to_numpy()
    until = cal.entry_until_minute(s["trading_day"], cfg.session.entry_until_min, cfg.session.flat_by_min)
    ok = (mod >= cfg.session.entry_from_min) & (mod < until) & s["atr"].notna().to_numpy()
    degraded = s["trading_day"].isin(f.loc[f["degraded_day"], "trading_day"].unique()).to_numpy()
    s = s[ok & ~degraded].copy()
    s["decision"] = pd.to_datetime(s["decision"], utc=True)
    return s


def find_signals(f: pd.DataFrame, cfg) -> pd.DataFrame:
    """Both setups, restricted to the entry window and to usable rows (ATR known, day not degraded), in time order."""
    parts = []
    if cfg.setups.sweep.enabled:
        parts.append(find_sweeps(f, cfg))
    if cfg.setups.pullback.enabled:
        parts.append(find_pullbacks(f, cfg))
    s = pd.concat(parts, ignore_index=True)
    if s.empty:
        return pd.DataFrame(columns=SIGNAL_COLUMNS)
    s = restrict(s, f, cfg)
    return s.sort_values(["decision", "setup"], kind="stable").reset_index(drop=True)[SIGNAL_COLUMNS]
