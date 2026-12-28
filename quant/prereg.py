"""Pre-registration safeguards (v3): which fresh sessions count, when an evaluation may run, and whether the registered files are intact.

One implementation, used by the daily status (scripts/update_fresh_data.py), the evaluator (scripts/test_vol_model_v3.py) and the live shadow
runner, so they can never disagree about what a session is (audit findings A1, A2, A6) or how often the data may be looked at (A3, A4).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from quant import calendar as cal
from quant import features as qf

FRESH_AFTER = pd.Timestamp("2026-12-24")  # the last day of the spent holdout
COVERAGE_MIN = 0.90  # share of RTH minutes with a bar; every development day since 2019 is at or above 0.924 (since 2022: 0.995)
MILESTONES = {"interim-60": 60, "interim-125": 125, "result": 250}


def sessions_table(bars: pd.DataFrame, after: pd.Timestamp = FRESH_AFTER, degraded: set | None = None) -> pd.DataFrame:
    """Every trading day after `after` with any bar, and whether it is a COMPLETE session:
    * the data reaches past the session's RTH end (15:00 CT, or the halt of an early-close day), so the session is over in the data (A1);
    * at least COVERAGE_MIN of its RTH minutes have a bar, so a mid-session outage does not count (A6);
    * the day is not on the vendor's degraded list (A2): `degraded` if given (the list frozen for an evaluation), else the bars' flag."""
    days = sorted(d for d in bars["trading_day"].unique() if d > after)
    if not days:
        return pd.DataFrame(columns=["rth_minutes", "expected", "coverage", "over", "degraded", "complete", "reason"])
    mod = qf.minute_of_day(bars.index)
    sub = bars[(bars["trading_day"] > after).to_numpy()]
    smod = mod[(bars["trading_day"] > after).to_numpy()]
    halt = pd.Series(cal.halt_minute(days), index=days)
    end_min = np.minimum(qf.RTH_CLOSE, halt)
    in_rth = (smod >= qf.RTH_OPEN) & (smod < end_min.reindex(sub["trading_day"]).to_numpy())
    n = pd.Series(sub[in_rth].groupby("trading_day").size()).reindex(days, fill_value=0)
    expected = end_min - qf.RTH_OPEN
    data_end = bars.index.max() + pd.Timedelta(minutes=1)  # bars are stamped at their open: the last one covers the minute up to data_end
    over = pd.Series([data_end >= pd.Timestamp(f"{d.date()}", tz=cal.CT) + pd.Timedelta(minutes=int(m)) for d, m in zip(days, end_min)], index=days)
    if degraded is None:
        flagged = set(sub.loc[sub["degraded"].astype(bool), "trading_day"]) if "degraded" in sub else set()
    else:
        flagged = {pd.Timestamp(d) for d in degraded}
    t = pd.DataFrame({"rth_minutes": n, "expected": expected, "coverage": (n / expected).clip(upper=1), "over": over,
                      "degraded": [d in flagged for d in days]}, index=pd.Index(days, name="trading_day"))
    t["complete"] = t["over"] & (t["coverage"] >= COVERAGE_MIN) & ~t["degraded"]
    t["reason"] = np.select([~t["over"], t["degraded"], t["coverage"] < COVERAGE_MIN], ["not over yet", "degraded", "incomplete RTH"], "")
    return t


def completed_sessions(bars: pd.DataFrame, after: pd.Timestamp = FRESH_AFTER, degraded: set | None = None) -> list[pd.Timestamp]:
    t = sessions_table(bars, after, degraded)
    return list(t.index[t["complete"]])


# --- one decisive run, two interim looks (A3, A4) --------------------------------------------------------------------------------


def run_name(prereg: str, kind: str) -> str:
    """The single log entry name for each allowed look: interim-60, interim-125 and the decisive result. No user-chosen label (A3)."""
    if kind not in MILESTONES:
        raise ValueError(f"unknown evaluation {kind!r}: only {sorted(MILESTONES)}")
    return f"prereg:{prereg}:{kind}"


def allowed(log_rows: list[dict], prereg: str, kind: str, n_sessions: int) -> tuple[bool, str]:
    """May this evaluation run now? Each look runs at most once, needs its full count of sessions, and none runs after the decisive result."""
    names = {r["name"] for r in log_rows}
    if f"prereg:{prereg}:registered" not in names:
        return False, "not registered"
    if run_name(prereg, "result") in names:
        return False, "the decisive result is already logged: nothing more may be evaluated under this pre-registration"
    if run_name(prereg, kind) in names:
        return False, f"{kind} already ran"
    need = MILESTONES[kind]
    if n_sessions < need:
        return False, f"only {n_sessions} of the {need} complete fresh sessions {kind} needs"
    return True, "ok"


def window(sessions: list[pd.Timestamp], kind: str) -> list[pd.Timestamp]:
    """Exactly the first N complete fresh sessions for this look (A4): interims never see more than their milestone."""
    return list(sessions[: MILESTONES[kind]])


# --- registered files (and the frozen degraded-day list, A5) --------------------------------------------------------------------


def sha16(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def file_hashes(root: Path, paths: list[str]) -> dict[str, str]:
    return {p: sha16(root / p) for p in paths}


def changed(registered: dict[str, str], root: Path) -> list[str]:
    """Registered files whose content differs now (or that are missing)."""
    return [p for p, h in registered.items() if not (root / p).exists() or sha16(root / p) != h]


def degraded_snapshot(days: list[str]) -> dict:
    """The degraded-day list as used by an evaluation, stored with its result so the exclusions are fixed (A5)."""
    text = "\n".join(sorted(days))
    return {"days": sorted(days), "sha16": hashlib.sha256(text.encode()).hexdigest()[:16]}
