"""Outcomes (D4): what actually happened after each logged forecast, by the research's own definition.

The realized range for horizon h is the volatility model's target: the high minus the low of the front contract over the h minutes from the
decision bar's open (quant/volmodel.py: build_vol_frame, `range_h` and its log `y_h`, built on quant/research.py: Grid and outcomes). The
research grid carries a minute without trades forward as a flat bar, so an outcome is computed only once real data covers its whole window:
the window has closed in the data and none of its minutes is missing. A window whose minutes stay missing for `max_wait` is marked invalid
rather than guessed, as is one the research itself has no outcome for (it would run past the halt).

SEALED. This module stores outcomes; it computes no accuracy, skill, coverage or calibration. Every live session is also one of the fresh
sessions pre-registration v3 will be judged on, so a summary of forecast accuracy on them would be an extra, unplanned look at the decisive
data (docs/live_shadow.md). Outcomes are written once and never changed.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from live.feeds.base import MINUTE
from live.ingest import Ingestor
from live.store import ns
from quant import volmodel as vm

SCHEMA = """
CREATE TABLE IF NOT EXISTS outcomes (at INTEGER NOT NULL, horizon INTEGER NOT NULL, status TEXT, detail TEXT, range_pts REAL, log_range REAL,
    quiet_minutes INTEGER, backfilled INTEGER, computed INTEGER, PRIMARY KEY (at, horizon));
"""


def update(ing: Ingestor, cfg, events: Path, now: pd.Timestamp, max_wait: pd.Timedelta = pd.Timedelta(minutes=30)) -> dict:
    """Score every logged, ready decision whose window has closed in the data. Returns counts by status (nothing about accuracy)."""
    db = ing.store.db
    db.executescript(SCHEMA)
    ready = [pd.Timestamp(x, tz="UTC") for (x,) in db.execute("SELECT at FROM decisions WHERE ready = 1 AND at IN (SELECT at FROM forecasts)")]
    done = {(pd.Timestamp(a, tz="UTC"), h) for a, h in db.execute("SELECT at, horizon FROM outcomes")}
    frame = ing.frame()
    data_end = frame.index.max() + MINUTE
    due = [(at, h) for at in ready for h in vm.HORIZONS if (at, h) not in done and at + h * MINUTE <= data_end]
    counts: dict[str, int] = {}
    if not due:
        return counts
    vf = vm.build_vol_frame(frame, cfg, events).set_index("avail")
    have = frame.index
    rows = []
    for at, h in due:
        window = pd.date_range(at, periods=h, freq="1min")
        gone = [t for t in ing.unresolved(at + h * MINUTE, now) if t >= at]
        if gone and now - (at + h * MINUTE) < max_wait:
            continue  # a missing minute may still arrive or be backfilled
        quiet = int((~window.isin(have)).sum())
        bf = db.execute("SELECT COUNT(*) FROM bars WHERE backfilled = 1 AND contract = ? AND t >= ? AND t < ?",
                        (str(frame.loc[frame.index < at, "contract"].iloc[-1]), ns(at), ns(at + h * MINUTE))).fetchone()[0]
        y = vf.at[at, f"y_{h}"] if at in vf.index else np.nan
        if gone:
            status, detail, rng, y = "invalid", f"{len(gone)} minute(s) of the window missing", None, None
        elif not np.isfinite(y):
            status, detail, rng, y = "invalid", "the research has no outcome for this window (it runs past the halt)", None, None
        else:
            status, detail, rng, y = "ok", None, float(vf.at[at, f"range_{h}"]), float(y)
        rows.append((ns(at), h, status, detail, rng, y, quiet, bf, ns(now)))
        counts[status] = counts.get(status, 0) + 1
    db.executemany("INSERT OR IGNORE INTO outcomes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    db.commit()
    return counts


def table(ing: Ingestor) -> pd.DataFrame:
    ing.store.db.executescript(SCHEMA)
    df = pd.read_sql_query("SELECT * FROM outcomes ORDER BY at, horizon", ing.store.db)
    for c in ("at", "computed"):
        df[c] = pd.to_datetime(df[c], utc=True)
    return df
