"""Real trading costs from TBBO data (every trade, with the best bid and ask just BEFORE it), measured where the backtests assumed them.

The backtests fill an entry at the open of the 1-minute bar after a signal plus 1 tick against us, a stop 1 tick beyond its level, and a target
only when price trades a tick through it. Here, at each event moment t (a 5-minute close) and in the event's direction d (+1 buy, -1 sell):
  * the book a market order meets at t + L is the bid/ask quoted before the first trade at or after t + L (TBBO records the book only at trades)
  * fill = ask for a buy, bid for a sell; "extra vs backtest" = how many ticks worse than the backtest's open + 1 tick, positive = backtest optimistic
  * cost vs mid = ticks paid relative to the mid-price at t (the textbook implementation shortfall)
  * drift = how far the mid moved in the event's direction during the delay L
  * stop slippage: a stop S points from the fill, triggered by the first trade at or through it; filled at the bid (for a sell stop) quoted before the
    NEXT trade, i.e. the book just after the trigger; slippage = ticks beyond the stop, positive = worse
Every lookup is bounded by the event's own window (`end`): the tapes of one contract hold many windows, days apart, and a stop or a delayed
order must never be filled from a later window.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TICK = 0.25
LATENCIES = (0, 1, 5, 30)        # seconds from the signal to the order reaching the market
STOP_POINTS = (2, 4, 8)


def tape(df: pd.DataFrame) -> pd.DataFrame:
    """Trades in time order with the book before each: ts, price, size, bid, ask. Records with no two-sided book are dropped."""
    t = pd.DataFrame({"ts": pd.DatetimeIndex(df["ts_event"]).as_unit("ns").asi8, "price": df["price"].to_numpy(), "size": df["size"].to_numpy(),
                      "bid": df["bid_px_00"].to_numpy(), "ask": df["ask_px_00"].to_numpy()})
    if "sequence" in df:
        t["seq"] = df["sequence"].to_numpy()
    t = t[(t["bid"] > 0) & (t["ask"] > t["bid"])]
    return t.sort_values(["ts"] + (["seq"] if "seq" in t else []), kind="stable").reset_index(drop=True)


def _ns(t: pd.Timestamp) -> int:
    t = pd.Timestamp(t)
    return (t if t.tzinfo else t.tz_localize("UTC")).as_unit("ns").value


def entry(tp: pd.DataFrame, t: pd.Timestamp, d: int, latency_s: float, end: pd.Timestamp | None = None) -> dict | None:
    """What a market order sent `latency_s` seconds after the signal at t pays, against the backtest's assumption and the mid at t.
    None if no trade happens between t + latency and `end` (the end of the event's window)."""
    ts = tp["ts"].to_numpy()
    i0 = int(np.searchsorted(ts, _ns(t)))
    iL = int(np.searchsorted(ts, _ns(t) + int(latency_s * 1e9)))
    last = int(np.searchsorted(ts, _ns(end))) if end is not None else len(tp)
    if i0 >= last or iL >= last:
        return None
    b0, a0, open_px = tp.at[i0, "bid"], tp.at[i0, "ask"], tp.at[i0, "price"]
    bL, aL = tp.at[iL, "bid"], tp.at[iL, "ask"]
    mid0, midL = (b0 + a0) / 2, (bL + aL) / 2
    fill = aL if d > 0 else bL
    return {"fill": fill, "index": iL, "spread_ticks": (aL - bL) / TICK, "extra_vs_backtest_ticks": d * (fill - (open_px + d * TICK)) / TICK,
            "cost_vs_mid_ticks": d * (fill - mid0) / TICK, "drift_ticks": d * (midL - mid0) / TICK}


def stop(tp: pd.DataFrame, start: int, fill: float, d: int, points: float, end: pd.Timestamp | None = None) -> float:
    """Slippage in ticks of a stop `points` away from the entry fill (rounded outward to the tick), or NaN if not hit before `end`."""
    level = fill - d * points
    level = np.floor(level / TICK) * TICK if d > 0 else np.ceil(level / TICK) * TICK
    last = int(np.searchsorted(tp["ts"].to_numpy(), _ns(end))) if end is not None else len(tp)
    px = tp["price"].to_numpy()[start:last]
    hit = np.flatnonzero(px <= level if d > 0 else px >= level)
    if not len(hit):
        return np.nan
    k = start + hit[0]
    nxt = k + 1 if k + 1 < last else k
    exit_px = tp.at[nxt, "bid"] if d > 0 else tp.at[nxt, "ask"]
    exit_px = min(exit_px, tp.at[k, "price"]) if d > 0 else max(exit_px, tp.at[k, "price"])  # never better than the triggering print
    return d * (level - exit_px) / TICK


def measure(tp: pd.DataFrame, t: pd.Timestamp, d: int, kind: str, end: pd.Timestamp) -> list[dict]:
    """All measurements for one event, inside its window ending at `end` (both directions when d = 0, as for the FOMC statement)."""
    rows = []
    for side in ((1, -1) if d == 0 else (d,)):
        for L in LATENCIES:
            e = entry(tp, t, side, L, end)
            if e is None:
                continue
            r = {"kind": kind, "at": t, "side": side, "latency_s": L, **{k: v for k, v in e.items() if k not in ("fill", "index")}}
            if L == 0:
                for s in STOP_POINTS:
                    r[f"stop_{s}_ticks"] = stop(tp, e["index"], e["fill"], side, s, end)
            rows.append(r)
    return rows
