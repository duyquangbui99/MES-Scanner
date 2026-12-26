"""The eight market events of the research engine: deterministic detectors, NO entries, stops or targets.

Each takes the 5-minute feature frame (build_features(..., 5) -> rules.add_columns(..., 5) -> research.add_research_columns) and returns
one row per occurrence: the direction the event IMPLIES (+1 up, -1 down), the decision time (the close of the 5m candle that completes it)
and the ATR there. The research engine then asks what price did next; whether the implied direction is right is a question for the
data, not an assumption (every test is two-sided). All detection uses only candles closed by the decision time. Decisions are limited to
8:30-14:00 CT, on days that are not degraded, with ATR known.

Parameters are fixed here, before any result was seen. Events 1-5 are the five rules the trader specified, stripped of their exits.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from quant import rules as qr
from quant import setups as qs
from quant import user_rules as ur

COLS = ["side", "decision", "trading_day", "segment", "atr"]
GAP_PCT = 0.003          # opening gap: 0.3% of the previous RTH close
THRUST_RANGE_ATR = 2.0   # range at least twice the ATR of the bars before it
THRUST_REL_VOLUME = 2.0  # volume at least twice the same-time-of-day average of the previous 20 sessions
THRUST_CLOSE = 0.2       # closes in the top (bottom) 20% of its range


def sweep_reversal(f, cfg):
    return ur.sweep_reversal(f, cfg)


def ema34_pullback(f, cfg):
    return ur.ema34_trend_pullback(f, cfg)


def vwap_band_rejection(f, cfg):
    return ur.vwap_reversion(f, cfg)


def fvg_retest(f, cfg):
    return ur.fvg_retest(f, cfg)


def prior_day_break_retest(f, cfg):
    return ur.pd_breakout_retest(f, cfg)


def opening_range_breakout(f, cfg):
    """The first 5m close beyond the 8:30-9:00 CT range, in its direction, once per side per day."""
    return qr.signals(f, cfg, qr.orb)


def opening_gap(f, cfg):
    """The session opens 0.3% or more away from the previous RTH close (same contract). One event a day, at the 9:05 CT close, in the
    direction of the gap."""
    at = f["open_mod"] == 9 * 60
    pct = f["gap"] / f["prev_rth_close"]
    parts = [qr.build(f, at & (pct >= GAP_PCT), +1, "opening_gap", f["o"], 1.0, 1.0), qr.build(f, at & (pct <= -GAP_PCT), -1, "opening_gap", f["o"], 1.0, 1.0)]
    parts = [p for p in parts if len(p)]
    return qs.restrict(pd.concat(parts, ignore_index=True), f, cfg) if parts else pd.DataFrame(columns=COLS)


def thrust_bar(f, cfg):
    """A 5m bar whose range is at least 2 ATR (the ATR of the bars BEFORE it), on at least 2x the usual volume for that time of day,
    closing in the top (bottom) 20% of its range: direction of the close."""
    atr_before = f.groupby("segment")["atr"].shift()
    big = (f["range"] >= THRUST_RANGE_ATR * atr_before) & (f["rel_vol"] >= THRUST_REL_VOLUME)
    up = big & (f["c"] >= f["l"] + (1 - THRUST_CLOSE) * f["range"])
    down = big & (f["c"] <= f["l"] + THRUST_CLOSE * f["range"])
    parts = [qr.build(f, up, +1, "thrust_bar", f["c"], 1.0, 1.0), qr.build(f, down, -1, "thrust_bar", f["c"], 1.0, 1.0)]
    parts = [p for p in parts if len(p)]
    return qs.restrict(pd.concat(parts, ignore_index=True), f, cfg) if parts else pd.DataFrame(columns=COLS)


EVENTS = {
    "sweep_reversal": sweep_reversal,
    "ema34_pullback": ema34_pullback,
    "vwap_band_rejection": vwap_band_rejection,
    "fvg_retest": fvg_retest,
    "prior_day_break_retest": prior_day_break_retest,
    "opening_range_breakout": opening_range_breakout,
    "opening_gap": opening_gap,
    "thrust_bar": thrust_bar,
}


def detect(f: pd.DataFrame, cfg) -> pd.DataFrame:
    """Every occurrence of every event: event, side, decision, trading_day, segment, atr (one row each, in time order)."""
    parts = []
    for name, fn in EVENTS.items():
        s = fn(f, cfg)
        if len(s):
            parts.append(s[COLS].assign(event=name).reset_index(drop=True))
    out = pd.concat(parts, ignore_index=True)
    out["side"] = out["side"].astype(int)
    return out.sort_values(["decision", "event"], kind="stable").reset_index(drop=True)
