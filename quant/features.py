"""Indicators and levels on the 5-minute grid. One code path for the backtest and, later, the live scanner.

Every column on a 5m row is known at that bar's close (`avail`). Higher-timeframe values come from the latest 15m bar
that had CLOSED by then. Nothing is computed across a contract roll: each calculation restarts per `segment`.
Row t of the result is the 5m bar that OPENS at t, so a decision made at its close fills on the 1-minute bar opening at `avail`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from quant import calendar as cal
from quant import data as qd

CT = qd.CT
RTH_OPEN = 8 * 60 + 30  # minute of the Chicago day
RTH_CLOSE = 15 * 60
EVENING_OPEN = 17 * 60


def minute_of_day(index: pd.DatetimeIndex) -> np.ndarray:
    local = index.tz_convert(CT)
    return (local.hour * 60 + local.minute).to_numpy()


def session_minute(mod) -> np.ndarray:
    """Minutes since the 5 PM CT session open, so times inside one trading day sort correctly (17:00 is 0, 8:30 is 930)."""
    return (np.asarray(mod) - EVENING_OPEN) % 1440


def known_from(f: pd.DataFrame, minute: int, strictly_after: bool = False) -> pd.Series:
    """True on rows whose decision time (the bar's close) is at or after `minute` CT of their trading day: a value that only exists from
    `minute` may be shown on those rows and no earlier, so a full-history frame equals what a live scanner sees at that moment."""
    s, at = session_minute(f["decision_mod"]), session_minute(minute)
    return pd.Series((s > at) if strictly_after else (s >= at), index=f.index)


def wilder_atr(f: pd.DataFrame, period: int) -> pd.Series:
    """Wilder's ATR per segment. The first bar of a segment has no previous close, so its true range is high - low."""
    prev = f["c"].groupby(f["segment"]).shift()
    tr = pd.concat([f["h"] - f["l"], (f["h"] - prev).abs(), (f["l"] - prev).abs()], axis=1).max(axis=1)
    return tr.groupby(f["segment"]).transform(lambda s: s.ewm(alpha=1 / period, adjust=False, min_periods=period).mean())


def session_vwap_bands(bars1: pd.DataFrame, f: pd.DataFrame, tf: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """Session VWAP and its volume-weighted standard deviation (the VWAP bands' unit), both since the 5 PM Chicago open, as of the
    last 1-minute bar inside each bar of the frame. Variance = volume-weighted mean of typical price squared minus VWAP squared."""
    tp = (bars1["h"] + bars1["l"] + bars1["c"]) / 3
    day, v = bars1["trading_day"], bars1["v"]
    cum_v = v.groupby(day).cumsum()
    vwap = (tp * v).groupby(day).cumsum() / cum_v
    sd = np.sqrt(((tp * tp * v).groupby(day).cumsum() / cum_v - vwap * vwap).clip(lower=0))
    key = [bars1["segment"].to_numpy(), bars1.index.floor(f"{tf}min")]
    at = pd.MultiIndex.from_arrays([f["segment"].to_numpy(), f.index])
    return vwap.groupby(key).last().reindex(at).to_numpy(), sd.groupby(key).last().reindex(at).to_numpy()


def session_vwap(bars1: pd.DataFrame, f: pd.DataFrame, tf: int = 5) -> np.ndarray:
    """Volume-weighted typical price since the 5 PM Chicago open, as of the last 1-minute bar inside each bar of the frame."""
    return session_vwap_bands(bars1, f, tf)[0]


def ema_trend(bars1: pd.DataFrame, f: pd.DataFrame, minutes: int, span: int, warmup: int) -> pd.DataFrame:
    """EMA of the `minutes` bars' close and its one-bar change, as of the latest such bar closed by each 5m bar's close."""
    htf = qd.resample(bars1, minutes)
    ema = htf["c"].groupby(htf["segment"]).transform(lambda s: s.ewm(span=span, adjust=False).mean())
    seen = htf.groupby("segment").cumcount() + 1
    htf = htf.assign(ema=ema.where(seen >= warmup))
    htf["slope"] = htf["ema"] - htf["ema"].groupby(htf["segment"]).shift()
    htf["slope3"] = htf["ema"] - htf["ema"].groupby(htf["segment"]).shift(3)  # against the value three closed candles ago
    right = htf[["avail", "segment", "ema", "slope", "slope3"]].reset_index(drop=True).sort_values("avail")
    left = f[["avail", "segment"]].reset_index(drop=True)
    merged = pd.merge_asof(left, right, on="avail", by="segment", direction="backward")
    return merged[["ema", "slope", "slope3"]].set_axis(f.index)


def day_levels(bars1: pd.DataFrame) -> pd.DataFrame:
    """Per trading day: previous-day RTH high/low (8:30-15:00 CT) and the overnight high/low (5 PM to 8:30 AM CT).

    "Previous day" is the last FULL session before it: an early-close holiday session (quant/calendar.py) is skipped. The levels are blank
    when that session belongs to another contract (a different price). The overnight range is complete only at 8:30; build_features hides it
    on earlier rows."""
    mod = minute_of_day(bars1.index)
    rth = (mod >= RTH_OPEN) & (mod < RTH_CLOSE)
    overnight = (mod < RTH_OPEN) | (mod >= EVENING_OPEN)
    days = pd.DataFrame(index=pd.Index(sorted(bars1["trading_day"].unique()), name="trading_day"))
    days["segment"] = bars1.groupby("trading_day")["segment"].first()
    days[["rth_h", "rth_l"]] = bars1[rth].groupby("trading_day").agg(rth_h=("h", "max"), rth_l=("l", "min"))
    days[["onh", "onl"]] = bars1[overnight].groupby("trading_day").agg(onh=("h", "max"), onl=("l", "min"))
    full = days[~cal.early_close(days.index) & days["rth_h"].notna()]
    prev = full.index.searchsorted(days.index, side="left") - 1  # the last full session strictly before each day
    ok = prev >= 0
    pick = np.where(ok, prev, 0)
    same_contract = ok & (full["segment"].to_numpy()[pick] == days["segment"].to_numpy())
    days["pdh"] = np.where(same_contract, full["rth_h"].to_numpy()[pick], np.nan)
    days["pdl"] = np.where(same_contract, full["rth_l"].to_numpy()[pick], np.nan)
    return days[["pdh", "pdl", "onh", "onl"]]


def build_features(bars1: pd.DataFrame, cfg, tf: int = 5) -> pd.DataFrame:
    """`tf`-minute bars (5 by default) with ATR, session VWAP, the 15m EMA and its slope, and the day's levels."""
    f = qd.resample(bars1, tf)
    f["pc"] = f["c"].groupby(f["segment"]).shift()
    f["atr"] = wilder_atr(f, cfg.exits.atr_period)
    f["vwap"], f["vwap_sd"] = session_vwap_bands(bars1, f, tf)
    p = cfg.setups.pullback
    trend = ema_trend(bars1, f, p.ema_minutes, p.ema_span, p.warmup_bars)
    f["ema"], f["ema_slope"], f["ema_slope3"] = trend["ema"], trend["slope"], trend["slope3"]
    f["ema_prev"] = f["ema"].groupby(f["segment"]).shift()

    mod = minute_of_day(f.index)
    f["rth"] = (mod >= RTH_OPEN) & (mod < RTH_CLOSE)
    f["decision_mod"] = (mod + tf) % 1440  # minute of day at the bar's close, where the entry fills
    levels = day_levels(bars1)
    for col in levels:
        f[col] = f["trading_day"].map(levels[col])
    f.loc[~known_from(f, RTH_OPEN), ["onh", "onl"]] = np.nan  # the overnight range is final only at 8:30

    rth_1m = (minute_of_day(bars1.index) >= RTH_OPEN) & (minute_of_day(bars1.index) < RTH_CLOSE)
    bad = bars1.loc[rth_1m & bars1["degraded"], "trading_day"].unique() if "degraded" in bars1 else []
    f["degraded_day"] = f["trading_day"].isin(bad)
    return f
