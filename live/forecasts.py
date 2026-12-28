"""Forecast log (D3): one record per 5-minute decision time, with what is needed to reproduce it and, later, to score it.

`decisions` holds a row for every decision time the shadow scanner reached, including the ones it refused (the reasons are kept):
the trading day, when it was computed and how (live, or replayed the next morning), the feed source, the contract, whether the data was
ready, the data's age, how many backfilled bars the session had by then, a hash of every bar the forecast saw, the model inputs, the market
conditions, the scanner's notes, the forecast policy, and the hashes of the models and the code. `forecasts` holds every model's forecast
for each horizon (log range and 80% interval), with `shown` marking the one the policy displays. Rows are written once and never changed:
recording a decision time again does nothing. The log lives in the shadow store, apart from the pre-registration and its evaluation.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

from live.store import Store, ns
from quant import calendar as cal
from quant import volmodel as vm

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (at INTEGER PRIMARY KEY, trading_day TEXT, computed INTEGER, mode TEXT, source TEXT, contract TEXT,
    ready INTEGER, reasons TEXT, data_age_s REAL, backfilled_bars INTEGER, bars_hash TEXT, features TEXT, conditions TEXT, notes TEXT,
    policy TEXT, policy_status TEXT, models_sha TEXT, code TEXT);
CREATE TABLE IF NOT EXISTS forecasts (at INTEGER NOT NULL, horizon INTEGER NOT NULL, model TEXT NOT NULL, log_range REAL, log_lo REAL,
    log_hi REAL, shown INTEGER, PRIMARY KEY (at, horizon, model));
"""


@dataclass(frozen=True)
class RunInfo:
    """What is the same for every decision of a run."""

    mode: str            # "live" or "next-morning replay"
    source: str          # the feed
    policy: str          # the model the scanner shows (quant/scanner.py: forecast_policy)
    policy_status: str
    models_sha: str      # hash of the model files
    code: str            # git commit, "+dirty" if the working tree had changes


def decision_times(day: pd.Timestamp, cfg) -> list[pd.Timestamp]:
    """The day's 5-minute closes in the forecast hours (8:35 CT to an hour before flat-by), as the research and the scanner use them."""
    until = int(cal.entry_until_minute([day], cfg.session.entry_until_min, cfg.session.flat_by_min)[0])
    base = pd.Timestamp(day.date()).tz_localize(cal.CT)
    return [(base + pd.Timedelta(minutes=m)).tz_convert("UTC") for m in range(vm.FIRST_DECISION, until, 5)]


def model_inputs(models: dict) -> list[str]:
    return sorted({c for m, _ in models.values() for c in m.cols})


def bars_hash(bars: pd.DataFrame) -> str:
    """Hash of every bar (time, contract, prices, volume) a forecast was computed from."""
    h = pd.util.hash_pandas_object(bars[["o", "h", "l", "c", "v", "contract"]], index=True).to_numpy()
    return hashlib.sha256(h.tobytes()).hexdigest()[:16]


def _json(d: dict | None) -> str | None:
    if d is None:
        return None
    clean = lambda x: None if isinstance(x, float) and not np.isfinite(x) else x  # noqa: E731
    return json.dumps({k: clean(float(v) if isinstance(v, (np.floating, np.integer)) else v) for k, v in d.items()}, sort_keys=True)


class ForecastLog:
    def __init__(self, store: Store):
        self.store = store
        store.db.executescript(SCHEMA)

    def has(self, at: pd.Timestamp) -> bool:
        return self.store.db.execute("SELECT 1 FROM decisions WHERE at = ?", (ns(at),)).fetchone() is not None

    def record(self, at: pd.Timestamp, computed: pd.Timestamp, info: RunInfo, models: dict, reasons: list[str], bars: pd.DataFrame | None,
               parts: tuple | None, data_age: pd.Timedelta | None, backfilled: int) -> str:
        """Write one decision (and its forecasts, if it was ready): "logged", or "already logged" if this decision time exists."""
        if self.has(at):
            return "already logged"
        fc, cond, notes, row = parts if parts is not None else ({}, None, [], None)
        cut = bars[bars.index < at] if bars is not None else None
        day = pd.Timestamp(cut["trading_day"].iloc[-1]) if cut is not None and len(cut) else None
        feats = None if row is None else {c: row[c] for c in ["decision_mod", "time_bucket", "vol_bucket"] + model_inputs(models)}
        self.store.db.execute(
            "INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (ns(at), str(day.date()) if day is not None else None, ns(computed), info.mode, info.source,
             str(cut["contract"].iloc[-1]) if cut is not None and len(cut) else None, int(not reasons), "; ".join(reasons) or None,
             None if data_age is None else data_age.total_seconds(), backfilled, bars_hash(cut) if cut is not None else None, _json(feats),
             _json(cond), "; ".join(notes) or None, info.policy, info.policy_status, info.models_sha, info.code))
        self.store.db.executemany("INSERT INTO forecasts VALUES (?, ?, ?, ?, ?, ?, ?)",
                                  [(ns(at), h, name, p, lo, hi, int(name == info.policy)) for (h, name), (p, lo, hi) in sorted(fc.items())])
        self.store.commit()
        return "logged"

    def decisions(self) -> pd.DataFrame:
        df = pd.read_sql_query("SELECT * FROM decisions ORDER BY at", self.store.db)
        for c in ("at", "computed"):
            df[c] = pd.to_datetime(df[c], utc=True)
        return df

    def forecasts(self) -> pd.DataFrame:
        df = pd.read_sql_query("SELECT * FROM forecasts ORDER BY at, horizon, model", self.store.db)
        df["at"] = pd.to_datetime(df["at"], utc=True)
        return df
