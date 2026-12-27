"""Replay parity harness: would a live scanner, fed one finished 1-minute bar at a time, report exactly what the research computed in batch?

The research computed every feature and forecast on the full history at once (the way the backtests, the event study and the volatility model
saw the data). A live scanner only ever has the bars received so far. For each replayed session the harness feeds the session's bars one at a
time to an engine, asks it for the unrounded snapshot values at every 5-minute close inside the forecast hours, and compares them with the
same values taken from the research's batch frames. Any difference means live and research disagree: look-ahead in the batch, or a parity
break (too little history, a roll, a calendar day) in the live path.

Engines implement `on_bar(row)` and `values(at)`. `RecomputeEngine` is the reference: it keeps every bar and recomputes from them. A faster
incremental engine must pass the same harness before it replaces it.
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd

from quant import calendar as cal
from quant import features as qf
from quant import research as rs
from quant import rules as qr
from quant import scanner as sc
from quant import volmodel as vm

TOL = 1e-6


class RecomputeEngine:
    """Keeps every finished bar it is given; computes each snapshot from all of them (quant/scanner.py: snapshot_values)."""

    def __init__(self, history: pd.DataFrame, cfg, models: dict):
        self.cfg, self.models = cfg, models
        self._parts, self._bars = [history], None

    def on_bar(self, bar: pd.DataFrame) -> None:
        self._parts.append(bar)
        self._bars = None

    def bars(self) -> pd.DataFrame:
        if self._bars is None:
            self._bars = pd.concat(self._parts)
            self._parts = [self._bars]
        return self._bars

    def values(self, at: pd.Timestamp):
        return sc.snapshot_values(self.bars(), at, self.cfg, self.models)


def batch_frames(bars: pd.DataFrame, cfg) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The research's own computation on the whole history: the 5-minute research frame and the volatility frame."""
    f5 = rs.add_research_columns(qr.add_columns(qf.build_features(bars, cfg, 5), 5))
    vf = vm.build_vol_frame(bars, cfg, sc.EVENTS)
    return f5.set_index("avail", drop=False), vf.set_index("avail", drop=False)


def _differ(a, b) -> bool:
    if a is None or b is None:
        return (a is None) != (b is None)
    if isinstance(a, (int, float, np.floating)) and isinstance(b, (int, float, np.floating)):
        return not np.isclose(a, b, rtol=TOL, atol=TOL)
    return a != b


def compare(engine_vals, f5: pd.DataFrame, vf: pd.DataFrame, at: pd.Timestamp, models: dict) -> list[tuple]:
    """Every field where the engine's snapshot at `at` differs from the batch research frames: (at, field, engine, batch)."""
    fc, cond, _ = engine_vals
    out = []
    want_cond = sc.condition_values(f5.loc[at]) if at in f5.index else None
    if (cond is None) != (want_cond is None):
        out.append((at, "conditions", cond is not None, want_cond is not None))
    elif cond is not None:
        out += [(at, k, cond[k], want_cond[k]) for k in want_cond if _differ(cond[k], want_cond[k])]
    want_fc = sc.forecast_values(vf.loc[[at]], models) if at in vf.index else {}
    if set(fc) != set(want_fc):
        out.append((at, "forecast models", sorted(map(str, fc)), sorted(map(str, want_fc))))
    for k in set(fc) & set(want_fc):
        for j, part in enumerate(("log range", "interval low", "interval high")):
            if _differ(fc[k][j], want_fc[k][j]):
                out.append((at, f"{k[0]}m {k[1]} {part}", fc[k][j], want_fc[k][j]))
    return out


def replay_session(bars: pd.DataFrame, day: pd.Timestamp, cfg, models: dict, frames, history_sessions: int = 50,
                   every: int = 1, engine_cls=RecomputeEngine) -> dict:
    """Replay one trading day. The engine starts with the `history_sessions` sessions before it (all it would keep live), then receives
    the day's bars one at a time; at every `every`-th 5-minute close in the forecast hours its snapshot is compared with the batch frames."""
    f5, vf = frames
    days = sorted(bars["trading_day"].unique())
    i = days.index(day)
    if i < history_sessions:
        raise ValueError("not enough history before this day")
    start = days[i - history_sessions]
    today = bars[bars["trading_day"] == day]
    engine = engine_cls(bars[(bars["trading_day"] >= start) & (bars["trading_day"] < day)], cfg, models)
    until = int(cal.entry_until_minute([day], cfg.session.entry_until_min, cfg.session.flat_by_min)[0])
    mod = qf.minute_of_day(today.index)
    checks = [t for t, m in zip(today.index, mod) if t.minute % 5 == 0 and vm.FIRST_DECISION <= m < until][::every]
    mismatches, timings, forecasts = [], [], 0
    pos = 0
    for at in checks:
        while pos < len(today) and today.index[pos] < at:  # bars that finished before `at`, one at a time
            engine.on_bar(today.iloc[pos:pos + 1])
            pos += 1
        t0 = time.perf_counter()
        vals = engine.values(at)
        timings.append(time.perf_counter() - t0)
        forecasts += bool(vals[0])
        mismatches += compare(vals, f5, vf, at, models)
    return {"day": day, "checks": len(checks), "with_forecast": forecasts, "mismatches": mismatches,
            "seconds_per_snapshot": float(np.median(timings)) if timings else float("nan")}
