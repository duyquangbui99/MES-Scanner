"""The five rules as the trader wrote them (see the request in the session; every reading choice below is stated and is the literal one).

All run on the 5-minute frame (`quant.features.build_features(..., 5)` then `quant.rules.add_columns(..., 5)`). A signal is a 5m
candle's close and fills at the next candle's open (+ slippage). The rules give no session or time stop, so the shared defaults apply:
entries 8:30-14:00 CT (config), every trade held until its stop or target or the 3 PM CT flat-by time.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from quant import rules as qr
from quant import setups as qs

TICK = 0.25
FVG_MIN_TICKS = 2
HOLD = qr.HOLD_TO_CLOSE
COLS = ["setup", "side", "decision", "trading_day", "segment", "level", "level_price", "depth_ticks", "bars_to_reclaim", "atr"]


def frame(rows: list[tuple], rule: str, **fixed) -> pd.DataFrame:
    """rows: (side, decision, trading_day, segment, level, level_price, atr, extras-dict)."""
    if not rows:
        return pd.DataFrame(columns=COLS)
    out = pd.DataFrame([r[:7] for r in rows], columns=["side", "decision", "trading_day", "segment", "level", "level_price", "atr"])
    for k in set().union(*[r[7].keys() for r in rows]):
        out[k] = [r[7].get(k, np.nan) for r in rows]
    out.insert(0, "setup", rule)
    out["depth_ticks"], out["bars_to_reclaim"], out["max_hold"] = np.nan, 1, HOLD
    for k, v in fixed.items():
        out[k] = v
    return out


def finish(s: pd.DataFrame, f: pd.DataFrame, cfg) -> pd.DataFrame:
    if s.empty:
        return s
    return qs.restrict(s, f, cfg).sort_values("decision", kind="stable").reset_index(drop=True)


# 1. Liquidity sweep reversal ----------------------------------------------------------------------------------------------------


def sweep_reversal(f: pd.DataFrame, cfg=None) -> pd.DataFrame:
    """Long: an RTH 5m candle trades at least 1 tick below the previous day's RTH low or the overnight low (the candle before it closed
    at or above the level), and a candle closes back above the level within 3 candles, the sweep candle counted as the first.
    Signal on that closing candle. Stop: 1 tick below the lowest low from the sweep candle through the signal candle. Target 2R.
    Short mirrors at the highs. Where two levels signal on the same candle, one trade (pdl, onl, pdh, onh in that order)."""
    rows = []
    for day, g in f[f["rth"]].groupby("trading_day", sort=False):
        h, l, c, pc, avail, atr, seg = (g[k].to_numpy() for k in ("h", "l", "c", "pc", "avail", "atr", "segment"))
        for name in ("pdl", "onl", "pdh", "onh"):
            known = g[name].dropna()  # the day's level once it exists (the opening range only from 9:00)
            level = known.iloc[0] if len(known) else np.nan
            if np.isnan(level):
                continue
            long = name in ("pdl", "onl")
            swept = (l <= level - TICK) & (pc >= level) if long else (h >= level + TICK) & (pc <= level)
            back = (c > level) if long else (c < level)  # closed back through the level
            beyond = ~back                               # a close AT the level is still on the wrong side
            for j in range(len(g)):
                if not back[j]:
                    continue
                for d in range(3):
                    k = j - d
                    if k < 0:
                        break
                    if swept[k] and beyond[k:j].all():
                        extreme = l[k:j + 1].min() - TICK if long else h[k:j + 1].max() + TICK
                        rows.append((+1 if long else -1, avail[j], day, seg[j], name, level, atr[j], {"stop_price": extreme, "target_r": 2.0}))
                        break
    s = frame(rows, "sweep_reversal")
    if not s.empty:
        order = {"pdl": 0, "onl": 1, "pdh": 2, "onh": 3}
        s = s.assign(_o=s["level"].map(order)).sort_values(["decision", "side", "_o"]).drop_duplicates(["decision", "side"]).drop(columns="_o")
    return finish(s, f, cfg)


# 2. EMA 34 trend pullback --------------------------------------------------------------------------------------------------------


def ema34_trend_pullback(f: pd.DataFrame, cfg=None) -> pd.DataFrame:
    """Long: the 15m EMA 34 (latest closed 15m candle) is above its value three closed 15m candles earlier, the 5m close is above session
    VWAP, and the 5m candle's low touches the 5m EMA 34 and closes above it. Stop 1.5 ATR(14) on 5m, target 2R. Short mirrors."""
    long = (f["ema_slope3"] > 0) & (f["c"] > f["vwap"]) & (f["l"] <= f["ema34"]) & (f["c"] > f["ema34"])
    short = (f["ema_slope3"] < 0) & (f["c"] < f["vwap"]) & (f["h"] >= f["ema34"]) & (f["c"] < f["ema34"])
    parts = [qr.build(f, long, +1, "ema34_trend_pullback", f["ema34"], 1.5, 2.0), qr.build(f, short, -1, "ema34_trend_pullback", f["ema34"], 1.5, 2.0)]
    s = pd.concat([p.assign(max_hold=HOLD) for p in parts if len(p)], ignore_index=True) if any(len(p) for p in parts) else pd.DataFrame()
    return finish(s, f, cfg)


# 3. VWAP mean reversion ----------------------------------------------------------------------------------------------------------


def vwap_reversion(f: pd.DataFrame, cfg=None) -> pd.DataFrame:
    """Bands are session VWAP +/- 2 volume-weighted standard deviations. Long: price reached the lower band (this candle's low, or the
    previous candle's close, at or below it) and this candle closes back inside (above it). Short mirrors at the upper band.
    Stop 1.5 ATR(14); target = the session VWAP at the signal candle's close; skipped unless the reward to VWAP, at the real entry fill,
    is at least 1.5 times the risk."""
    lo, hi = f["vwap"] - 2 * f["vwap_sd"], f["vwap"] + 2 * f["vwap_sd"]
    lo_prev, hi_prev = lo.groupby(f["segment"]).shift(), hi.groupby(f["segment"]).shift()
    ok = f["vwap_sd"] > 0
    long = ok & (f["c"] > lo) & ((f["l"] <= lo) | (f["pc"] <= lo_prev))
    short = ok & (f["c"] < hi) & ((f["h"] >= hi) | (f["pc"] >= hi_prev))
    parts = []
    for mask, side, band in ((long, +1, lo), (short, -1, hi)):
        p = qr.build(f, mask, side, "vwap_reversion", band, 1.5, np.nan)
        if len(p):
            parts.append(p.assign(target_price=f.loc[mask.fillna(False), "vwap"].to_numpy(), min_rr=1.5, max_hold=HOLD))
    return finish(pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(), f, cfg)


# 4. Fair value gap retest --------------------------------------------------------------------------------------------------------


def fvg_retest(f: pd.DataFrame, cfg=None) -> pd.DataFrame:
    """Bullish FVG: candle 3's low is above candle 1's high by at least 2 ticks; the gap is [candle 1 high, candle 3 low]. Within the next
    12 candles price retraces into the gap (a low at or below its upper edge) and a candle closes above the upper edge: signal on that
    candle (the retracing candle itself counts if it closes above). A candle closing below the gap's lower edge first voids it. One trade
    per FVG. Stop 1 tick beyond the gap's opposite edge, target 2R. Bearish mirrors. Gaps and signals stay inside one trading day."""
    rows = []
    for day, g in f.groupby("trading_day", sort=False):
        h, l, c, avail, atr, seg = (g[k].to_numpy() for k in ("h", "l", "c", "avail", "atr", "segment"))
        n = len(g)
        for i in range(2, n):
            up = l[i] - h[i - 2] >= FVG_MIN_TICKS * TICK - 1e-9
            down = l[i - 2] - h[i] >= FVG_MIN_TICKS * TICK - 1e-9
            if not (up or down):
                continue
            edge_far, edge_near = (h[i - 2], l[i]) if up else (l[i - 2], h[i])  # up: gap is [h[i-2], l[i]]; down: gap is [h[i], l[i-2]]
            touched = False
            for j in range(i + 1, min(i + 13, n)):
                if up:
                    if c[j] < edge_far:
                        break
                    touched = touched or l[j] <= edge_near
                    if touched and c[j] > edge_near:
                        rows.append((+1, avail[j], day, seg[j], "fvg", edge_near, atr[j], {"stop_price": edge_far - TICK, "target_r": 2.0}))
                        break
                else:
                    if c[j] > edge_far:
                        break
                    touched = touched or h[j] >= edge_near
                    if touched and c[j] < edge_near:
                        rows.append((-1, avail[j], day, seg[j], "fvg", edge_near, atr[j], {"stop_price": edge_far + TICK, "target_r": 2.0}))
                        break
    return finish(frame(rows, "fvg_retest"), f, cfg)


# 5. Previous-day high/low breakout and retest -------------------------------------------------------------------------------------


def pd_breakout_retest(f: pd.DataFrame, cfg=None) -> pd.DataFrame:
    """Long: an RTH 5m candle closes above the previous day's RTH high (the candle before closed at or below it); within the next 6
    candles a candle's low trades back to the level or below and that candle closes above the level: signal on it, one per breakout.
    Short mirrors at the previous day's low. Stop 1.5 ATR(14), target 2R."""
    rows = []
    for day, g in f[f["rth"]].groupby("trading_day", sort=False):
        h, l, c, pc, avail, atr, seg = (g[k].to_numpy() for k in ("h", "l", "c", "pc", "avail", "atr", "segment"))
        for name, up in (("pdh", True), ("pdl", False)):
            known = g[name].dropna()  # the day's level once it exists (the opening range only from 9:00)
            level = known.iloc[0] if len(known) else np.nan
            if np.isnan(level):
                continue
            broke = (c > level) & (pc <= level) if up else (c < level) & (pc >= level)
            for k in np.flatnonzero(broke):
                for j in range(k + 1, min(k + 7, len(g))):
                    if (l[j] <= level and c[j] > level) if up else (h[j] >= level and c[j] < level):
                        rows.append((+1 if up else -1, avail[j], day, seg[j], name, level, atr[j], {"stop_atr": 1.5, "target_r": 2.0}))
                        break
    return finish(frame(rows, "pd_breakout_retest"), f, cfg)


RULES = {"1 sweep reversal": sweep_reversal, "2 EMA 34 trend pullback": ema34_trend_pullback, "3 VWAP mean reversion": vwap_reversion,
         "4 FVG retest": fvg_retest, "5 previous-day break and retest": pd_breakout_retest}
