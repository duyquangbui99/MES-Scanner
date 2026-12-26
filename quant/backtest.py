"""Backtest engine (PLAN.md 6.2). Works on 1-minute bars; a trade is simulated minute by minute.

Fill rules, all conservative:
  * entry: the open of the 1-minute bar after the signal, plus slippage against us, on the 0.25 tick
  * stop: a stop-market order; fills at the worse of the stop and the bar's open (a gap), plus slippage
  * target: a limit order; fills at the target only when price trades through it by `target_through_ticks`; no slippage
  * a bar that touches both stop and target is a loss (and is flagged): the order inside a minute is unknown
  * time exit: after `max_hold_minutes`, a market order at the open of the first bar at or after the deadline, plus slippage
  * a trade never outlives its trading day, so none straddles a contract roll
Each setup is simulated in isolation (`simulate_all`); `select_trades` then applies one position at a time and the
risk limits. The isolated outcomes are the labels for Phase 2.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quant import calendar as cal
from quant import features as qf
from quant.config import ROOT

NS_MIN = 60 * 10**9


def ns(x) -> np.ndarray:
    """Epoch nanoseconds, whatever resolution pandas stored the timestamps at (tz-aware ones count from the UTC epoch)."""
    return pd.DatetimeIndex(x).as_unit("ns").asi8


@dataclass
class Tape:
    """1-minute bars as flat lists: the simulation loop indexes them millions of times, and lists are far faster than numpy scalars."""
    t_np: np.ndarray
    t: list
    o: list
    h: list
    l: list
    c: list
    day: list
    mod: list  # minute of the Chicago day, for the flat-by time
    halt: list  # minute the session halts on each bar's day (quant/calendar.py): earlier on an early-close day

    @classmethod
    def from_bars(cls, bars: pd.DataFrame, minute_from: int = qf.RTH_OPEN, minute_to: int = 16 * 60) -> Tape:
        """Only the 8:30-16:00 Chicago bars: all a trade needs, and a fifth of the memory."""
        mod = qf.minute_of_day(bars.index)
        b = bars[(mod >= minute_from) & (mod < minute_to)]
        t = ns(b.index)
        return cls(t, t.tolist(), b["o"].tolist(), b["h"].tolist(), b["l"].tolist(), b["c"].tolist(), ns(b["trading_day"]).tolist(),
                   qf.minute_of_day(b.index).tolist(), cal.halt_minute(b["trading_day"]).tolist())

    def lookup(self, decision_ns: int, day_ns: int) -> int:
        """Index of the 1-minute bar opening exactly at the decision time on that trading day, else -1."""
        i = int(np.searchsorted(self.t_np, decision_ns))
        return i if i < len(self.t) and self.t[i] == decision_ns and self.day[i] == day_ns else -1


def simulate(tape: Tape, i0: int, side: int, atr: float, cfg, slip_mult: float = 1.0,
             stop_atr: float | None = None, target_r: float | None = None, max_hold: float | None = None,
             stop_price: float | None = None, target_price: float | None = None, min_rr: float | None = None) -> dict | None:
    """One trade from the entry bar `i0`. Returns the fills and outcome, or None if the stop would be on the wrong side.

    stop_atr, target_r and max_hold default to config/baseline.yaml; a rule can carry its own. A rule can instead give a `stop_price`
    (rounded outward to the tick) and/or a `target_price` (a level, e.g. VWAP); with a target price, `min_rr` skips the trade when the
    reward to that target is less than min_rr times the risk, judged at the real entry fill."""
    stop_atr = cfg.exits.stop_atr if stop_atr is None else stop_atr
    target_r = cfg.exits.target_r if target_r is None else target_r
    max_hold = cfg.exits.max_hold_minutes if max_hold is None else max_hold
    tick = cfg.instrument.tick
    slip = cfg.costs.slippage_ticks * slip_mult * tick
    through = cfg.costs.target_through_ticks * tick
    entry = tape.o[i0] + side * slip
    raw_stop = entry - side * stop_atr * atr if stop_price is None else stop_price
    stop = math.floor(raw_stop / tick + 1e-9) * tick if side > 0 else math.ceil(raw_stop / tick - 1e-9) * tick  # rounded outward
    risk = (entry - stop) * side
    if risk <= 0:
        return None
    if target_price is None:
        target = entry + side * target_r * risk
    else:
        target = target_price
        reward = (target - entry) * side
        if reward <= 0 or (min_rr is not None and reward < min_rr * risk):
            return None
    deadline = tape.t[i0] + max_hold * NS_MIN
    flat = min(cfg.session.flat_by_min, tape.halt[i0])  # never carried past the flat-by time (3 PM CT), or the halt of a short session
    day, n = tape.day[i0], len(tape.t)
    both, last, exit_i, reason, fill = False, i0, i0, "eod", None
    i = i0
    while i < n and tape.day[i] == day:
        if i > i0 and (tape.t[i] >= deadline or tape.mod[i] >= flat):
            exit_i, reason, fill = i, "timeout", tape.o[i] - side * slip
            break
        o, h, l = tape.o[i], tape.h[i], tape.l[i]
        if side > 0:
            stop_hit, target_hit = l <= stop, h >= target + through
        else:
            stop_hit, target_hit = h >= stop, l <= target - through
        if stop_hit:
            both = target_hit
            exit_i, reason = i, "stop"
            fill = (min(o, stop) - slip) if side > 0 else (max(o, stop) + slip)  # a gap through the stop fills at the open
            break
        if target_hit:
            exit_i, reason, fill = i, "target", target
            break
        last = i
        i += 1
    if fill is None:  # ran out of bars inside the day: flat at the last close
        exit_i, reason, fill = last, "eod", tape.c[last] - side * slip
    gross = (fill - entry) * side
    free = tape.t[exit_i] + (0 if reason == "timeout" else NS_MIN)  # an intrabar exit frees the next entry at the next minute
    return {
        "entry_time": tape.t[i0], "entry": entry, "stop": stop, "target": target, "risk": risk,
        "exit_time": tape.t[exit_i], "exit": fill, "reason": reason, "both_touched": both,
        "minutes_held": (tape.t[exit_i] - tape.t[i0]) // NS_MIN, "gross_pts": gross,
        "pnl_pts": gross - cfg.costs.commission_round_trip_points, "free_ns": free,
    }


def simulate_all(tape: Tape, signals: pd.DataFrame, cfg, slip_mult: float = 1.0) -> pd.DataFrame:
    """Every signal simulated on its own, ignoring other positions and the daily limits. Signals with no entry bar are dropped."""
    rows = []
    decision, days = ns(signals["decision"]), ns(signals["trading_day"])
    for k, sig in enumerate(signals.itertuples(index=False)):
        i0 = tape.lookup(int(decision[k]), int(days[k]))
        if i0 < 0:
            continue
        own = {k: getattr(sig, k) for k in ("stop_atr", "target_r", "max_hold", "stop_price", "target_price", "min_rr") if hasattr(sig, k) and not pd.isna(getattr(sig, k))}
        res = simulate(tape, i0, int(sig.side), float(sig.atr), cfg, slip_mult, **own)
        if res is not None:
            rows.append({**sig._asdict(), **res})
    out = pd.DataFrame(rows)
    if len(out):
        out["entry_time"] = pd.to_datetime(out["entry_time"], utc=True)
        out["exit_time"] = pd.to_datetime(out["exit_time"], utc=True)
    return out


def sequential(outcomes: pd.DataFrame) -> pd.DataFrame:
    """One position at a time, in entry order, and nothing else: no daily limits, no sizing (1 contract). Adds `taken`."""
    out = outcomes.sort_values("entry_time", kind="stable").reset_index(drop=True).copy()
    busy, taken = -1, []
    for row in out.itertuples(index=False):
        ok = int(row.entry_time.value) >= busy
        if ok:
            busy = row.free_ns
        taken.append(ok)
    out["taken"] = taken
    return out


def load_blackouts(cfg) -> list[tuple[int, int]]:
    """News windows (start_ns, end_ns) around each event in the events file; empty file means the filter is off."""
    p = Path(cfg.news.events_file)
    p = p if p.is_absolute() else ROOT / p
    events = ((yaml.safe_load(p.read_text()) or {}).get("events") or []) if p.exists() else []
    out = []
    for e in events:
        when = pd.Timestamp(f"{e['date']} {e['time']}").tz_localize(qf.CT).tz_convert("UTC")
        out.append((int((when - pd.Timedelta(minutes=cfg.news.before_minutes)).value), int((when + pd.Timedelta(minutes=cfg.news.after_minutes)).value)))
    return out


def select_trades(outcomes: pd.DataFrame, cfg, blackouts: list[tuple[int, int]] | None = None) -> pd.DataFrame:
    """Applies one position at a time, the news blackout, the daily limits and position sizing, in time order.

    Adds `taken` (bool), `skip` (why not), `contracts` and `pnl_usd`."""
    r = cfg.risk
    pv = cfg.instrument.point_value
    out = outcomes.sort_values("entry_time", kind="stable").reset_index(drop=True).copy()
    taken, skip, contracts = [], [], []
    busy_until = -1
    per_day: dict = {}
    for row in out.itertuples(index=False):
        entry_ns = int(row.entry_time.value)
        n_day, pnl_day = per_day.get(row.trading_day, (0, 0.0))
        size = min(r.max_contracts, math.floor(r.risk_per_trade / ((row.risk + r.sizing_cost_points) * pv)))
        why = None
        if any(a <= entry_ns <= b for a, b in (blackouts or [])):
            why = "news"
        elif entry_ns < busy_until:
            why = "busy"
        elif n_day >= r.max_trades_per_day:
            why = "max_trades"
        elif pnl_day <= -r.daily_loss_limit:
            why = "daily_loss"
        elif size < 1:
            why = "too_wide"
        if why is None:
            busy_until = row.free_ns
            per_day[row.trading_day] = (n_day + 1, pnl_day + row.pnl_pts * pv * size)
        taken.append(why is None)
        skip.append(why or "")
        contracts.append(size if why is None else 0)
    out["taken"], out["skip"], out["contracts"] = taken, skip, contracts
    out["pnl_usd"] = out["pnl_pts"] * pv * out["contracts"]
    return out


def random_entries(tape: Tape, f: pd.DataFrame, signals: pd.DataFrame, cfg, reps: int, seed: int = 7, slip_mult: float = 1.0) -> pd.DataFrame:
    """Control group: for each real signal, an entry at a random 5m close in the same half-hour of the day, same
    direction, same exits. Returns one row per repetition and setup with the mean net points."""
    pool = f[f["rth"] & f["atr"].notna() & ~f["degraded_day"]]
    pool = pool[(pool["decision_mod"] >= cfg.session.entry_from_min) & (pool["decision_mod"] < cfg.session.entry_until_min)]
    days, avail = ns(pool["trading_day"]), ns(pool["avail"])
    atr = pool["atr"].to_numpy()
    bucket = pool["decision_mod"].to_numpy() // 30
    by_bucket = {b: np.flatnonzero(bucket == b) for b in np.unique(bucket)}
    sig_bucket = (signals["decision"].dt.tz_convert(qf.CT).dt.hour * 60 + signals["decision"].dt.tz_convert(qf.CT).dt.minute).to_numpy() // 30
    rng = np.random.default_rng(seed)
    rows = []
    for rep in range(reps):
        res = {s: [] for s in signals["setup"].unique()}
        for setup, side, b in zip(signals["setup"], signals["side"], sig_bucket):
            cand = by_bucket.get(b)
            if cand is None:
                continue
            k = cand[rng.integers(len(cand))]
            i0 = tape.lookup(int(avail[k]), int(days[k]))
            if i0 < 0:
                continue
            sim = simulate(tape, i0, int(side), float(atr[k]), cfg, slip_mult)
            if sim is not None:
                res[setup].append(sim["pnl_pts"])
        rows += [{"rep": rep, "setup": s, "mean_pts": float(np.mean(v)), "n": len(v)} for s, v in res.items() if v]
        rows.append({"rep": rep, "setup": "all", "mean_pts": float(np.mean([x for v in res.values() for x in v])), "n": sum(len(v) for v in res.values())})
    return pd.DataFrame(rows)
