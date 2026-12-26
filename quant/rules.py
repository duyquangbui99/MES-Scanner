"""Entry-rule search (rounds of five). Every rule is defined here ONCE, with its exits, before it is run: no parameter is
tuned after seeing results. A rule that does not work is not tweaked; it is replaced by a different idea in the next round.

A signal is the close of a 5-minute bar, filled on the next minute's open (quant/backtest.py). Each rule carries its own
stop (in ATRs) and target (in multiples of the stop); the maximum hold is 60 minutes for all of them.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from quant import features as qf
from quant import setups as qs

OR_START, OR_END = 8 * 60 + 30, 9 * 60  # opening range: the 5m bars that open from 8:30 to 8:55 CT


def seg(f: pd.DataFrame):
    return f["segment"]


def add_columns(f: pd.DataFrame, tf: int = 5) -> pd.DataFrame:
    """Columns the rules read, each known at its bar's close. Every rolling window stays inside one contract (segment).
    `tf` is the bar size in minutes the frame was built with."""
    f = f.copy()
    g = f.groupby("segment")
    open_mod = (f["decision_mod"] - tf) % 1440
    in_or = f["rth"] & (open_mod >= OR_START) & (open_mod < OR_END)
    f["or_high"] = f["trading_day"].map(f[in_or].groupby("trading_day")["h"].max())
    f["or_low"] = f["trading_day"].map(f[in_or].groupby("trading_day")["l"].min())
    f.loc[~qf.known_from(f, OR_END), ["or_high", "or_low"]] = np.nan  # the opening range is final only at 9:00
    f["open_mod"] = open_mod

    d = g["c"].diff()
    up, dn = d.clip(lower=0), (-d).clip(lower=0)
    ru = up.groupby(f["segment"]).transform(lambda s: s.ewm(alpha=0.5, adjust=False, min_periods=2).mean())
    rd = dn.groupby(f["segment"]).transform(lambda s: s.ewm(alpha=0.5, adjust=False, min_periods=2).mean())
    f["rsi2"] = 100 - 100 / (1 + ru / rd.replace(0, np.nan))
    f.loc[(rd == 0) & (ru > 0), "rsi2"] = 100.0

    ma = g["c"].transform(lambda s: s.rolling(20).mean())
    sd = g["c"].transform(lambda s: s.rolling(20).std())
    f["bb_low"], f["bb_high"] = ma - 2 * sd, ma + 2 * sd
    f["bb_low_prev"], f["bb_high_prev"] = f["bb_low"].groupby(f["segment"]).shift(), f["bb_high"].groupby(f["segment"]).shift()

    f["don_high"] = g["h"].transform(lambda s: s.shift().rolling(12).max())  # the 12 bars BEFORE this one
    f["don_low"] = g["l"].transform(lambda s: s.shift().rolling(12).min())
    f["vwap_dev"] = (f["c"] - f["vwap"]) / f["atr"]
    f["vwap_dev_prev"] = f["vwap_dev"].groupby(f["segment"]).shift()

    # round 2
    for span in (9, 21):
        f[f"ema{span}"] = g["c"].transform(lambda s, n=span: s.ewm(span=n, adjust=False, min_periods=n).mean())
    f["ema9_prev"], f["ema21_prev"] = f["ema9"].groupby(f["segment"]).shift(), f["ema21"].groupby(f["segment"]).shift()
    rth_bars = f[f["rth"]]
    day_open = rth_bars.groupby("trading_day")["o"].first()
    day_close = rth_bars.groupby("trading_day")["c"].last()
    day_seg = f.groupby("trading_day")["segment"].first()
    # the previous session's last RTH price, for every trading day in the frame (also one with no RTH bar yet), same contract only
    prev_close = day_close.reindex(day_seg.index).shift().where(day_seg.eq(day_seg.shift()))
    after_open = qf.known_from(f, OR_START, strictly_after=True)  # the session's first price exists once the 8:30 bar has opened
    f["gap"] = f["trading_day"].map(day_open - prev_close).where(after_open)

    # round 6: the 34-period EMA of THIS frame's closes, and candle anatomy for price-action rules
    f["ema34"] = g["c"].transform(lambda s: s.ewm(span=34, adjust=False, min_periods=34).mean())
    f["ema34_prev"] = f["ema34"].groupby(f["segment"]).shift()
    f["ema34_slope"] = f["ema34"] - f["ema34"].groupby(f["segment"]).shift(3)  # three bars ago: a slope that is not one bar's noise
    f["range"] = (f["h"] - f["l"]).replace(0, np.nan)
    f["lower_wick"] = np.minimum(f["o"], f["c"]) - f["l"]
    f["upper_wick"] = f["h"] - np.maximum(f["o"], f["c"])
    f["prev_rth_close"] = f["trading_day"].map(prev_close)

    # round 3
    close_9 = f[f["open_mod"] == OR_END - tf].groupby("trading_day")["c"].first()  # the bar that closes at 9:00 CT
    f["ret_first30"] = (f["trading_day"].map(close_9) - f["prev_rth_close"]).where(qf.known_from(f, OR_END))
    rng = f["h"] - f["l"]
    f["nr7_prev"] = (rng.groupby(f["segment"]).shift() <= rng.groupby(f["segment"]).transform(lambda s: s.rolling(7).min()).groupby(f["segment"]).shift())
    below, above = f["c"] < f["vwap"], f["c"] > f["vwap"]
    run = lambda m: m.groupby(f["trading_day"]).transform(lambda x: x.shift().rolling(6).sum()) == 6
    f["below6_before"], f["above6_before"] = run(below), run(above)
    return f


def first_of_day(mask: pd.Series, f: pd.DataFrame) -> pd.Series:
    """Only the first bar of each trading day where the condition holds."""
    return mask & (mask.groupby(f["trading_day"]).cumsum() == 1)


def build(f: pd.DataFrame, mask: pd.Series, side: int, rule: str, level: pd.Series, stop_atr: float, target_r: float) -> pd.DataFrame:
    g = f[mask.fillna(False)]
    return pd.DataFrame({
        "setup": rule, "side": side, "decision": g["avail"].to_numpy(), "trading_day": g["trading_day"].to_numpy(),
        "segment": g["segment"].to_numpy(), "level": rule, "level_price": level[g.index].to_numpy() if level is not None else np.nan,
        "depth_ticks": np.nan, "bars_to_reclaim": 1, "atr": g["atr"].to_numpy(), "stop_atr": stop_atr, "target_r": target_r,
    })


# --- round 1 ---------------------------------------------------------------------------------------------------------


def orb(f, cfg=None):
    """Opening-range breakout: the first 5m close beyond the 8:30-9:00 CT range, in its direction. Stop 1.5 ATR, target 1R."""
    late = f["open_mod"] >= OR_END
    long = first_of_day(late & (f["c"] > f["or_high"]), f)
    short = first_of_day(late & (f["c"] < f["or_low"]), f)
    return [build(f, long, +1, "orb", f["or_high"], 1.5, 1.0), build(f, short, -1, "orb", f["or_low"], 1.5, 1.0)]


def vwap_fade(f, cfg=None):
    """Fade a stretch: the first 5m close 2 ATR or more beyond session VWAP, back toward it. Stop 1.5 ATR, target 1R."""
    long = (f["vwap_dev"] <= -2) & (f["vwap_dev_prev"] > -2)
    short = (f["vwap_dev"] >= 2) & (f["vwap_dev_prev"] < 2)
    return [build(f, long, +1, "vwap_fade", f["vwap"], 1.5, 1.0), build(f, short, -1, "vwap_fade", f["vwap"], 1.5, 1.0)]


def rsi2_trend(f, cfg=None):
    """RSI(2) on 5m closes below 10 (above 90) with the 15m EMA 34 rising (falling) and price on that side of VWAP:
    buy the dip / sell the rally in a trend. Stop 2 ATR, target 0.5R (1 ATR): the classic high-win-rate, small-payoff shape."""
    long = (f["rsi2"] < 10) & (f["ema_slope"] > 0) & (f["c"] > f["vwap"])
    short = (f["rsi2"] > 90) & (f["ema_slope"] < 0) & (f["c"] < f["vwap"])
    return [build(f, long, +1, "rsi2_trend", f["c"], 2.0, 0.5), build(f, short, -1, "rsi2_trend", f["c"], 2.0, 0.5)]


def bollinger_fade(f, cfg=None):
    """The first 5m close outside the 20-bar, 2-sigma Bollinger band, faded back toward the mean. Stop 1.5 ATR, target 1R."""
    long = (f["c"] < f["bb_low"]) & (f["pc"] >= f["bb_low_prev"])
    short = (f["c"] > f["bb_high"]) & (f["pc"] <= f["bb_high_prev"])
    return [build(f, long, +1, "bollinger_fade", f["bb_low"], 1.5, 1.0), build(f, short, -1, "bollinger_fade", f["bb_high"], 1.5, 1.0)]


def donchian(f, cfg=None):
    """Break of the previous 12 bars' (one hour) high or low, in the direction of the 15m EMA 34 slope. Stop 1.5 ATR, target 1.5R."""
    long = (f["c"] > f["don_high"]) & (f["ema_slope"] > 0) & ~(f["pc"] > f["don_high"].groupby(f["segment"]).shift())
    short = (f["c"] < f["don_low"]) & (f["ema_slope"] < 0) & ~(f["pc"] < f["don_low"].groupby(f["segment"]).shift())
    return [build(f, long, +1, "donchian", f["don_high"], 1.5, 1.5), build(f, short, -1, "donchian", f["don_low"], 1.5, 1.5)]


# --- round 2 ---------------------------------------------------------------------------------------------------------


def pd_break(f, cfg=None):
    """The first 5m close beyond the previous day's RTH high (low), in that direction. Stop 1.5 ATR, target 1.5R."""
    long = first_of_day(f["rth"] & (f["c"] > f["pdh"]), f)
    short = first_of_day(f["rth"] & (f["c"] < f["pdl"]), f)
    return [build(f, long, +1, "pd_break", f["pdh"], 1.5, 1.5), build(f, short, -1, "pd_break", f["pdl"], 1.5, 1.5)]


def ema_cross(f, cfg=None):
    """5m EMA 9 crosses EMA 21, in the direction of the cross. Stop 1.5 ATR, target 1.5R."""
    long = (f["ema9"] > f["ema21"]) & (f["ema9_prev"] <= f["ema21_prev"])
    short = (f["ema9"] < f["ema21"]) & (f["ema9_prev"] >= f["ema21_prev"])
    return [build(f, long, +1, "ema_cross", f["ema21"], 1.5, 1.5), build(f, short, -1, "ema_cross", f["ema21"], 1.5, 1.5)]


def inside_bar(f, cfg=None):
    """The previous bar was inside the one before it; this bar closes beyond the inside bar's high (low). Stop 1.5 ATR, target 1.5R."""
    g = f.groupby("segment")
    inside = (g["h"].shift() < g["h"].shift(2)) & (g["l"].shift() > g["l"].shift(2))
    long = inside & (f["c"] > g["h"].shift())
    short = inside & (f["c"] < g["l"].shift())
    return [build(f, long, +1, "inside_bar", g["h"].shift(), 1.5, 1.5), build(f, short, -1, "inside_bar", g["l"].shift(), 1.5, 1.5)]


def failed_orb(f, cfg=None):
    """A close outside the opening range that is back inside within two bars: fade it toward the other side. Stop 1.5 ATR, target 1R."""
    late = f["open_mod"] >= OR_END
    broke_dn, broke_up = late & (f["c"] < f["or_low"]), late & (f["c"] > f["or_high"])
    recent = lambda m: m.groupby(f["trading_day"]).shift(1, fill_value=False) | m.groupby(f["trading_day"]).shift(2, fill_value=False)
    was_dn, was_up = recent(broke_dn), recent(broke_up)
    long = first_of_day(late & was_dn & (f["c"] > f["or_low"]) & ~broke_up, f)
    short = first_of_day(late & was_up & (f["c"] < f["or_high"]) & ~broke_dn, f)
    return [build(f, long, +1, "failed_orb", f["or_low"], 1.5, 1.0), build(f, short, -1, "failed_orb", f["or_high"], 1.5, 1.0)]


def gap_fade(f, cfg=None):
    """The session opens 0.3% or more away from the previous RTH close; at the 9:05 CT close, if price is still on the gap side
    of that close, fade the gap. One signal a day at most. Stop 1.5 ATR, target 1R."""
    at_9 = f["open_mod"] == OR_END
    pct = f["gap"] / f["prev_rth_close"]
    long = at_9 & (pct <= -0.003) & (f["c"] < f["prev_rth_close"])
    short = at_9 & (pct >= 0.003) & (f["c"] > f["prev_rth_close"])
    return [build(f, long, +1, "gap_fade", f["prev_rth_close"], 1.5, 1.0), build(f, short, -1, "gap_fade", f["prev_rth_close"], 1.5, 1.0)]


# --- round 3 ---------------------------------------------------------------------------------------------------------


def late_momentum(f, cfg=None):
    """Intraday momentum: at the 13:30 CT close, trade in the direction of the first 30 minutes' move from the previous
    RTH close (the session open to 9:00 CT). Stop 1.5 ATR, target 1.5R."""
    at = f["open_mod"] == 13 * 60 + 25
    long, short = at & (f["ret_first30"] > 0), at & (f["ret_first30"] < 0)
    return [build(f, long, +1, "late_momentum", f["c"], 1.5, 1.5), build(f, short, -1, "late_momentum", f["c"], 1.5, 1.5)]


def on_break(f, cfg=None):
    """The first RTH 5m close beyond the overnight high (low), in that direction. Stop 1.5 ATR, target 1.5R."""
    long = first_of_day(f["rth"] & (f["c"] > f["onh"]), f)
    short = first_of_day(f["rth"] & (f["c"] < f["onl"]), f)
    return [build(f, long, +1, "on_break", f["onh"], 1.5, 1.5), build(f, short, -1, "on_break", f["onl"], 1.5, 1.5)]


def nr7_break(f, cfg=None):
    """The previous bar had the narrowest range of the last 7; this bar closes beyond its high (low). Stop 1.5 ATR, target 1.5R."""
    g = f.groupby("segment")
    long, short = f["nr7_prev"] & (f["c"] > g["h"].shift()), f["nr7_prev"] & (f["c"] < g["l"].shift())
    return [build(f, long, +1, "nr7_break", g["h"].shift(), 1.5, 1.5), build(f, short, -1, "nr7_break", g["l"].shift(), 1.5, 1.5)]


def vwap_reclaim(f, cfg=None):
    """Six 5m closes below (above) session VWAP, then a close back above (below) it, in that direction. Stop 1.5 ATR, target 1.5R."""
    long, short = f["below6_before"] & (f["c"] > f["vwap"]), f["above6_before"] & (f["c"] < f["vwap"])
    return [build(f, long, +1, "vwap_reclaim", f["vwap"], 1.5, 1.5), build(f, short, -1, "vwap_reclaim", f["vwap"], 1.5, 1.5)]


def scalp_demo(f, cfg=None):
    """DEMONSTRATION, not a candidate: round 1's RSI(2) entry with a 0.5 ATR target and a 3 ATR stop, chosen to push the win
    rate up. It shows how a win rate can be manufactured; the question is what it earns."""
    long = (f["rsi2"] < 10) & (f["ema_slope"] > 0) & (f["c"] > f["vwap"])
    short = (f["rsi2"] > 90) & (f["ema_slope"] < 0) & (f["c"] < f["vwap"])
    return [build(f, long, +1, "scalp_demo", f["c"], 3.0, 1 / 6), build(f, short, -1, "scalp_demo", f["c"], 3.0, 1 / 6)]


# --- round 4: slower, on 15-minute bars --------------------------------------------------------------------------------
# One signal costs about a point however long the trade lasts, so these use bigger bars (wider stops, bigger targets) and are
# held to the 3 PM CT flat-by time instead of 60 minutes. Stops and targets are in 15-minute ATRs.

HOLD_TO_CLOSE = 390  # minutes: longer than any session, so the 3 PM CT flat-by time ends the trade


def hold(parts: list[pd.DataFrame]) -> list[pd.DataFrame]:
    for p in parts:
        p["max_hold"] = HOLD_TO_CLOSE
    return parts


def slow_orb(f, cfg=None):
    """15m: the first close beyond the 8:30-9:00 CT range, in its direction. Stop 1.5 ATR(15m), target 2R, held to 3 PM CT."""
    late = f["open_mod"] >= OR_END
    long = first_of_day(late & (f["c"] > f["or_high"]), f)
    short = first_of_day(late & (f["c"] < f["or_low"]), f)
    return hold([build(f, long, +1, "slow_orb", f["or_high"], 1.5, 2.0), build(f, short, -1, "slow_orb", f["or_low"], 1.5, 2.0)])


def gap_go(f, cfg=None):
    """15m: the session gaps 0.3% or more from the previous RTH close and the 9:15 CT close is still on the gap side of the
    open: trade WITH the gap. Stop 1.5 ATR(15m), target 2R, held to 3 PM CT."""
    at = f["open_mod"] == OR_END
    pct = f["gap"] / f["prev_rth_close"]
    day_open = f["trading_day"].map(f[f["rth"]].groupby("trading_day")["o"].first()).where(qf.known_from(f, OR_START, strictly_after=True))
    long = at & (pct >= 0.003) & (f["c"] > day_open)
    short = at & (pct <= -0.003) & (f["c"] < day_open)
    return hold([build(f, long, +1, "gap_go", day_open, 1.5, 2.0), build(f, short, -1, "gap_go", day_open, 1.5, 2.0)])


def trend_day(f, cfg=None):
    """15m: at the 10:00 CT close, price is beyond the opening range, on the same side of session VWAP and of the previous
    close: join the trend. Stop 1.5 ATR(15m), target 2R, held to 3 PM CT."""
    at = f["open_mod"] == 9 * 60 + 45
    long = at & (f["c"] > f["or_high"]) & (f["c"] > f["vwap"]) & (f["c"] > f["prev_rth_close"])
    short = at & (f["c"] < f["or_low"]) & (f["c"] < f["vwap"]) & (f["c"] < f["prev_rth_close"])
    return hold([build(f, long, +1, "trend_day", f["vwap"], 1.5, 2.0), build(f, short, -1, "trend_day", f["vwap"], 1.5, 2.0)])


def slow_pullback(f, cfg=None):
    """Setup B on 15m bars: the 15m EMA 34 slopes up and price is above VWAP; a bar touches the EMA and closes back above it
    after the bar before did. Stop 1.5 ATR(15m), target 2R, held to 3 PM CT. Shorts mirror."""
    out = qs.find_pullbacks(f, cfg)
    out["setup"] = out["level"] = "slow_pullback"
    out["stop_atr"], out["target_r"] = 1.5, 2.0
    return hold([out])


def slow_sweep(f, cfg=None):
    """Setup A on 15m bars: a bar trades a tick beyond the previous-day or overnight high/low and one closes back inside within 3 bars.
    Stop 1.5 ATR(15m), target 2R, held to 3 PM CT."""
    out = qs.find_sweeps(f, cfg)  # the levels, tick and reclaim window come from config/baseline.yaml
    out["setup"] = "slow_sweep"
    out["stop_atr"], out["target_r"] = 1.5, 2.0
    return hold([out])


# --- round 6: the 5-minute EMA 34, and price action ------------------------------------------------------------------------


def pin_up(f):
    """Bullish pin bar: a lower wick of at least 60% of the bar's range, an upper wick of at most 20%, and a range of at least half an ATR."""
    return (f["lower_wick"] >= 0.6 * f["range"]) & (f["upper_wick"] <= 0.2 * f["range"]) & (f["range"] >= 0.5 * f["atr"])


def pin_down(f):
    return (f["upper_wick"] >= 0.6 * f["range"]) & (f["lower_wick"] <= 0.2 * f["range"]) & (f["range"] >= 0.5 * f["atr"])


def ema34_pullback(f, cfg=None):
    """5m EMA 34 rising over three bars and price above it; a bar touches the EMA and closes back above it, after the bar before
    closed above its own. Shorts mirror. Stop 1.5 ATR, target 2R."""
    long = (f["ema34_slope"] > 0) & (f["l"] <= f["ema34"]) & (f["c"] > f["ema34"]) & (f["pc"] > f["ema34_prev"])
    short = (f["ema34_slope"] < 0) & (f["h"] >= f["ema34"]) & (f["c"] < f["ema34"]) & (f["pc"] < f["ema34_prev"])
    return [build(f, long, +1, "ema34_pullback", f["ema34"], 1.5, 2.0), build(f, short, -1, "ema34_pullback", f["ema34"], 1.5, 2.0)]


def ema34_cross(f, cfg=None):
    """A 5m close crosses the EMA 34 while the EMA slopes the same way. Stop 1.5 ATR, target 2R."""
    long = (f["c"] > f["ema34"]) & (f["pc"] <= f["ema34_prev"]) & (f["ema34_slope"] > 0)
    short = (f["c"] < f["ema34"]) & (f["pc"] >= f["ema34_prev"]) & (f["ema34_slope"] < 0)
    return [build(f, long, +1, "ema34_cross", f["ema34"], 1.5, 2.0), build(f, short, -1, "ema34_cross", f["ema34"], 1.5, 2.0)]


def ema34_pin(f, cfg=None):
    """EMA 34 trend plus a rejection candle: the EMA slopes up, a bullish pin bar's low reaches the EMA and it closes above it
    (mirror for shorts). Stop 1.5 ATR, target 2R."""
    long = (f["ema34_slope"] > 0) & pin_up(f) & (f["l"] <= f["ema34"]) & (f["c"] > f["ema34"])
    short = (f["ema34_slope"] < 0) & pin_down(f) & (f["h"] >= f["ema34"]) & (f["c"] < f["ema34"])
    return [build(f, long, +1, "ema34_pin", f["ema34"], 1.5, 2.0), build(f, short, -1, "ema34_pin", f["ema34"], 1.5, 2.0)]


def pin_at_levels(f, cfg=None):
    """A pin bar that rejects a key level during RTH: a bullish pin whose low reaches (within a tick of) the previous-day low,
    overnight low or session VWAP and closes above it; bearish at the highs or VWAP. Stop 1.5 ATR, target 2R."""
    tick = 0.25
    near_low = sum(((f["l"] <= f[k] + tick) & (f["c"] > f[k])).astype(int) for k in ("pdl", "onl", "vwap")) > 0
    near_high = sum(((f["h"] >= f[k] - tick) & (f["c"] < f[k])).astype(int) for k in ("pdh", "onh", "vwap")) > 0
    long, short = f["rth"] & pin_up(f) & near_low, f["rth"] & pin_down(f) & near_high
    return [build(f, long, +1, "pin_at_levels", f["c"], 1.5, 2.0), build(f, short, -1, "pin_at_levels", f["c"], 1.5, 2.0)]


def break_retest(f, cfg=None):
    """Break and retest: a 5m close beyond a key level (previous-day, overnight or opening-range high/low), then within 12 bars a
    bar that touches the level (within a tick) and closes back beyond it without any close back through the level in between.
    One signal per level a day, on the retest bar's close. Stop 1.5 ATR, target 2R."""
    tick = 0.25
    rows = []
    for day, g in f[f["rth"]].groupby("trading_day", sort=False):
        c, h, l = g["c"].to_numpy(), g["h"].to_numpy(), g["l"].to_numpy()
        for name, up in (("pdh", True), ("onh", True), ("or_high", True), ("pdl", False), ("onl", False), ("or_low", False)):
            known = g[name].dropna()  # the day's level once it exists (the opening range only from 9:00)
            level = known.iloc[0] if len(known) else np.nan
            if np.isnan(level):
                continue
            ok = (g["open_mod"].to_numpy() >= OR_END) if name.startswith("or_") else np.ones(len(g), bool)
            beyond = (c > level) if up else (c < level)
            broke = np.flatnonzero(beyond & ok)
            if not len(broke):
                continue
            k = broke[0]
            for j in range(k + 1, min(k + 13, len(g))):
                if (c[j] <= level) if up else (c[j] >= level):
                    break  # closed back through the level: the break failed
                touched = (l[j] <= level + tick) if up else (h[j] >= level - tick)
                if touched:
                    rows.append((+1 if up else -1, g["avail"].iloc[j], day, g["segment"].iloc[j], name, level, g["atr"].iloc[j]))
                    break
    if not rows:
        return []
    out = pd.DataFrame(rows, columns=["side", "decision", "trading_day", "segment", "level", "level_price", "atr"])
    out.insert(0, "setup", "break_retest")
    out["depth_ticks"], out["bars_to_reclaim"], out["stop_atr"], out["target_r"] = np.nan, 1, 1.5, 2.0
    return [out]


# --- round 5: more slow rules, and the overnight drift ------------------------------------------------------------------


def slow_on_break(f, cfg=None):
    """15m: the first RTH close beyond the overnight high (low), in that direction. Stop 1.5 ATR(15m), target 2R, held to 3 PM CT."""
    long = first_of_day(f["rth"] & (f["c"] > f["onh"]), f)
    short = first_of_day(f["rth"] & (f["c"] < f["onl"]), f)
    return hold([build(f, long, +1, "slow_on_break", f["onh"], 1.5, 2.0), build(f, short, -1, "slow_on_break", f["onl"], 1.5, 2.0)])


def slow_pd_break(f, cfg=None):
    """15m: the first RTH close beyond the previous day's RTH high (low), in that direction. Stop 1.5 ATR(15m), target 2R, held to 3 PM CT."""
    long = first_of_day(f["rth"] & (f["c"] > f["pdh"]), f)
    short = first_of_day(f["rth"] & (f["c"] < f["pdl"]), f)
    return hold([build(f, long, +1, "slow_pd_break", f["pdh"], 1.5, 2.0), build(f, short, -1, "slow_pd_break", f["pdl"], 1.5, 2.0)])


def slow_ema_cross(f, cfg=None):
    """15m: EMA 9 crosses EMA 21, in the direction of the cross. Stop 1.5 ATR(15m), target 2R, held to 3 PM CT."""
    long = (f["ema9"] > f["ema21"]) & (f["ema9_prev"] <= f["ema21_prev"])
    short = (f["ema9"] < f["ema21"]) & (f["ema9_prev"] >= f["ema21_prev"])
    return hold([build(f, long, +1, "slow_ema_cross", f["ema21"], 1.5, 2.0), build(f, short, -1, "slow_ema_cross", f["ema21"], 1.5, 2.0)])


def first_hour_momentum(f, cfg=None):
    """15m: at the 10:00 CT close, if price is at least 1 ATR(15m) from the day's open, trade in that direction.
    Stop 1.5 ATR(15m), target 2R, held to 3 PM CT."""
    at = f["open_mod"] == 9 * 60 + 45
    day_open = f["trading_day"].map(f[f["rth"]].groupby("trading_day")["o"].first()).where(qf.known_from(f, OR_START, strictly_after=True))
    move = (f["c"] - day_open) / f["atr"]
    return hold([build(f, at & (move >= 1), +1, "first_hour_momentum", day_open, 1.5, 2.0), build(f, at & (move <= -1), -1, "first_hour_momentum", day_open, 1.5, 2.0)])


def overnight_drift(bars: pd.DataFrame, cfg) -> pd.DataFrame:
    """Buy at the 3 PM CT open and sell at the next trading day's 8:30 AM CT open, in the same contract; no stop, long only.
    One trade a trading day (Friday's is held over the weekend). Costs: commission plus a tick of slippage each way.
    `risk` is the previous 20 sessions' average RTH range, used only to express results in R."""
    from quant import features as qf
    mod = qf.minute_of_day(bars.index)
    enter = bars[mod == cfg.session.flat_by_min].groupby("trading_day").head(1)
    leave = bars[mod == cfg.session.entry_from_min].groupby("trading_day").head(1)
    days = list(bars["trading_day"].drop_duplicates())
    nxt = dict(zip(days, days[1:]))
    rth = bars[(mod >= cfg.session.entry_from_min) & (mod < cfg.session.flat_by_min)]
    rng = (rth.groupby("trading_day")["h"].max() - rth.groupby("trading_day")["l"].min())
    typical = rng.rolling(20, min_periods=20).mean().shift()  # known before the trade
    rows = []
    cost = cfg.costs.commission_round_trip_points + 2 * cfg.costs.slippage_ticks * cfg.instrument.tick
    for t_in, r in enter.iterrows():
        day = r["trading_day"]
        d2 = nxt.get(day)
        if d2 is None or d2 not in set(leave["trading_day"]) or pd.isna(typical.get(day)):
            continue
        out = leave[leave["trading_day"] == d2].iloc[0]
        if out["segment"] != r["segment"]:
            continue  # a contract roll in between: the two prices are not comparable
        gross = float(out["o"] - r["o"])
        rows.append({"setup": "overnight_drift", "side": 1, "trading_day": day, "entry_time": t_in, "exit_time": leave[leave["trading_day"] == d2].index[0],
                     "entry": float(r["o"]), "exit": float(out["o"]), "risk": float(typical[day]), "reason": "timeout", "both_touched": False,
                     "gross_pts": gross, "pnl_pts": gross - cost})
    o = pd.DataFrame(rows)
    o["minutes_held"] = ((o["exit_time"] - o["entry_time"]).dt.total_seconds() // 60).astype(int)
    return o


overnight_drift.direct = True  # takes (bars, cfg) and returns finished trades, not signals

ROUNDS: dict[int, list] = {1: [orb, vwap_fade, rsi2_trend, bollinger_fade, donchian],
                           2: [pd_break, ema_cross, inside_bar, failed_orb, gap_fade],
                           3: [late_momentum, on_break, nr7_break, vwap_reclaim, scalp_demo],
                           4: [slow_orb, gap_go, trend_day, slow_pullback, slow_sweep],
                           5: [slow_on_break, slow_pd_break, slow_ema_cross, first_hour_momentum, overnight_drift],
                           6: [ema34_pullback, ema34_cross, ema34_pin, pin_at_levels, break_retest]}
FRAME_MINUTES: dict[int, int] = {1: 5, 2: 5, 3: 5, 4: 15, 5: 15, 6: 5}  # the bar size each round's rules run on


def signals(f: pd.DataFrame, cfg, rule) -> pd.DataFrame:
    """One rule's signals inside the entry window, in time order."""
    parts = [p for p in rule(f, cfg) if len(p)]
    if not parts:
        return pd.DataFrame()
    s = qs.restrict(pd.concat(parts, ignore_index=True), f, cfg)
    return s.sort_values("decision", kind="stable").reset_index(drop=True)
