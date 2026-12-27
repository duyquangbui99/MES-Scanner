"""Fresh MES data after the spent holdout: which days are on disk, which are missing, and how many sessions pre-registration v2 has so far.

Fresh 1-minute bars are stored one UTC day per file in data/raw (`MES_<day>_<next day>.parquet`), the same naming and folder the frozen
evaluation reads (scripts/test_vol_model.py loads every MES_*.parquet there). Files must never overlap: two files covering the same day would
duplicate bars. Nothing here computes an outcome or a forecast; it only counts.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

FRESH_AFTER = pd.Timestamp("2026-12-24")  # the last day of the spent holdout
MILESTONES = (60, 125, 250)  # interim, interim, decisive (preregistration/vol_model_v2.md)
NAME = re.compile(r"^(?P<root>[A-Z]+)_(?P<lo>\d{4}-\d{2}-\d{2})_(?P<hi>\d{4}-\d{2}-\d{2})\.parquet$")


def file_spans(raw_dir: Path, root: str) -> list[tuple[pd.Timestamp, pd.Timestamp, str]]:
    """(first day, end day exclusive, file name) for every raw file of `root`."""
    out = []
    for p in sorted(Path(raw_dir).glob(f"{root}_*.parquet")):
        m = NAME.match(p.name)
        if m and m["root"] == root:
            out.append((pd.Timestamp(m["lo"]), pd.Timestamp(m["hi"]), p.name))
    return out


def overlaps(raw_dir: Path, root: str) -> list[tuple[str, str]]:
    """Pairs of files whose day ranges overlap (each one duplicates bars of the other)."""
    spans = sorted(file_spans(raw_dir, root))
    return [(a[2], b[2]) for i, a in enumerate(spans) for b in spans[i + 1:] if b[0] < a[1] and a[0] < b[1]]


def covered(raw_dir: Path, root: str) -> set[pd.Timestamp]:
    return {d for lo, hi, _ in file_spans(raw_dir, root) for d in pd.date_range(lo, hi - pd.Timedelta(days=1))}


def missing_days(raw_dir: Path, root: str, until: pd.Timestamp, after: pd.Timestamp = FRESH_AFTER) -> list[pd.Timestamp]:
    """UTC days after `after` and before `until` (exclusive) that no file covers yet."""
    have = covered(raw_dir, root)
    return [d for d in pd.date_range(after + pd.Timedelta(days=1), until - pd.Timedelta(days=1)) if d not in have]


def day_file(root: str, day: pd.Timestamp) -> str:
    return f"{root}_{day.date().isoformat()}_{(day + pd.Timedelta(days=1)).date().isoformat()}.parquet"


def fresh_sessions(bars: pd.DataFrame, after: pd.Timestamp = FRESH_AFTER) -> list[pd.Timestamp]:
    """Trading days after `after` with an 8:30-15:00 CT session in the bars and not marked degraded: the sessions pre-registration v2 counts."""
    from quant import features as qf

    mod = qf.minute_of_day(bars.index)
    rth = bars[(mod >= qf.RTH_OPEN) & (mod < qf.RTH_CLOSE) & (bars["trading_day"] > after).to_numpy()]
    if "degraded" in rth:
        bad = set(rth.loc[rth["degraded"], "trading_day"])
        rth = rth[~rth["trading_day"].isin(bad)]
    return sorted(rth["trading_day"].unique())


def expected_sessions(first: pd.Timestamp, last: pd.Timestamp) -> list[pd.Timestamp]:
    """Trading days the exchange calendar says exist between two dates (inclusive)."""
    import pandas_market_calendars as mcal

    s = mcal.get_calendar("CME_Equity").schedule(start_date=first, end_date=last)
    return list(pd.DatetimeIndex(s.index).normalize())


def milestone_status(n: int) -> dict:
    nxt = next((m for m in MILESTONES if n < m), None)
    return {"fresh_sessions": n, "reached": [m for m in MILESTONES if n >= m], "next_milestone": nxt, "sessions_to_next": None if nxt is None else nxt - n}
