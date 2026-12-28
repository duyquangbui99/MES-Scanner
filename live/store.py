"""Live bar store (SQLite): every bar the shadow scanner received, once per contract and minute, and everything that went wrong.

It is the shadow scanner's own file, apart from the research data: the runner chooses where it lives, and nothing here reads or writes the
downloaded history, the models or the experiment log. Times are stored as UTC nanoseconds.

Tables
* bars: one row per (contract, minute), the FIRST copy received, with its source, arrival time and whether a backfill supplied it;
* conflicts: later copies of a stored minute with different values (kept for review, never used);
* rejects: bars the validator refused, with the reasons;
* events: feed connections, gaps, backfills, stale and fresh;
* holes: minutes of the front contract that did not arrive in time, and how each was resolved.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

from live.feeds.base import Bar

SCHEMA = """
CREATE TABLE IF NOT EXISTS bars (t INTEGER NOT NULL, contract TEXT NOT NULL, o REAL, h REAL, l REAL, c REAL, v INTEGER,
                                 source TEXT, received INTEGER, backfilled INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (contract, t));
CREATE TABLE IF NOT EXISTS conflicts (t INTEGER, contract TEXT, kept TEXT, other TEXT, source TEXT, received INTEGER);
CREATE TABLE IF NOT EXISTS rejects (t INTEGER, contract TEXT, reasons TEXT, bar TEXT, source TEXT, received INTEGER);
CREATE TABLE IF NOT EXISTS events (at INTEGER, kind TEXT, source TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS holes (t INTEGER NOT NULL, contract TEXT NOT NULL, status TEXT, detail TEXT, at INTEGER, PRIMARY KEY (contract, t));
"""
PRICE = ("o", "h", "l", "c", "v")
TYPES = {"o": "float64", "h": "float64", "l": "float64", "c": "float64", "v": "uint64", "backfilled": bool}
RESOLVED = ("filled", "quiet", "assumed quiet", "arrived")  # hole statuses that need nothing more


def ns(t: pd.Timestamp) -> int:
    return int(pd.Timestamp(t).value)


def ts(x: int) -> pd.Timestamp:
    return pd.Timestamp(x, tz="UTC")


class Store:
    def __init__(self, path: str | Path = ":memory:"):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.executescript(SCHEMA)
        self.version = 0  # bumps on every stored bar, so readers can cache

    # --- bars ---------------------------------------------------------------------------------------------------------------

    def add(self, bar: Bar, backfilled: bool = False) -> str:
        """Store a bar unless its minute is already stored: "stored", "duplicate" (same values) or "conflict" (kept the first, logged)."""
        row = self.db.execute("SELECT o, h, l, c, v FROM bars WHERE contract = ? AND t = ?", (bar.contract, ns(bar.t))).fetchone()
        new = (bar.o, bar.h, bar.l, bar.c, int(bar.v))
        if row is None:
            self.db.execute("INSERT INTO bars VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (ns(bar.t), bar.contract, *new, bar.source, ns(bar.received), int(backfilled)))
            self.version += 1
            return "stored"
        if tuple(row) == new:
            return "duplicate"
        self.db.execute("INSERT INTO conflicts VALUES (?, ?, ?, ?, ?, ?)", (ns(bar.t), bar.contract, json.dumps(dict(zip(PRICE, row))),
                                                                            json.dumps(dict(zip(PRICE, new))), bar.source, ns(bar.received)))
        return "conflict"

    def reject(self, bar: Bar, reasons: list[str]) -> None:
        payload = {k: getattr(bar, k) for k in PRICE}
        self.db.execute("INSERT INTO rejects VALUES (?, ?, ?, ?, ?, ?)", (ns(bar.t) if bar.t.tzinfo else None, bar.contract, "; ".join(reasons),
                                                                          json.dumps(payload), bar.source, ns(bar.received) if bar.received.tzinfo else None))

    def bars(self, since: pd.Timestamp | None = None) -> pd.DataFrame:
        """Stored bars of every contract from `since`, in the raw files' layout: index t (UTC), symbol, o h l c v, plus source and backfilled."""
        q = "SELECT t, contract, o, h, l, c, v, source, backfilled FROM bars" + (" WHERE t >= ?" if since is not None else "") + " ORDER BY t, contract"
        df = pd.read_sql_query(q, self.db, params=(ns(since),) if since is not None else ())
        df.index = pd.DatetimeIndex(pd.to_datetime(df.pop("t"), utc=True), name="t")
        return df.rename(columns={"contract": "symbol"}).astype(TYPES)

    def bars_after(self, rowid: int) -> tuple[pd.DataFrame, int]:
        """Bars stored after `rowid` (insertion order), in the layout of `bars`, and the last rowid: lets a reader keep up incrementally."""
        df = pd.read_sql_query("SELECT rowid, t, contract, o, h, l, c, v, source, backfilled FROM bars WHERE rowid > ? ORDER BY rowid", self.db,
                               params=(rowid,))
        last = int(df["rowid"].max()) if len(df) else rowid
        df.index = pd.DatetimeIndex(pd.to_datetime(df.pop("t"), utc=True), name="t")
        return df.drop(columns="rowid").rename(columns={"contract": "symbol"}).astype(TYPES), last

    def has(self, contract: str, t: pd.Timestamp) -> bool:
        return self.db.execute("SELECT 1 FROM bars WHERE contract = ? AND t = ?", (contract, ns(t))).fetchone() is not None

    # --- events and holes -----------------------------------------------------------------------------------------------------

    def event(self, at: pd.Timestamp, kind: str, source: str = "ingest", detail: str = "") -> None:
        self.db.execute("INSERT INTO events VALUES (?, ?, ?, ?)", (ns(at), kind, source, detail))

    def events(self) -> pd.DataFrame:
        df = pd.read_sql_query("SELECT at, kind, source, detail FROM events ORDER BY rowid", self.db)
        df["at"] = pd.to_datetime(df["at"], utc=True)
        return df

    def set_hole(self, contract: str, t: pd.Timestamp, status: str, at: pd.Timestamp, detail: str = "") -> None:
        self.db.execute("INSERT OR REPLACE INTO holes VALUES (?, ?, ?, ?, ?)", (ns(t), contract, status, detail, ns(at)))

    def holes(self, contract: str | None = None) -> pd.DataFrame:
        q = "SELECT t, contract, status, detail, at FROM holes" + (" WHERE contract = ?" if contract else "") + " ORDER BY t"
        df = pd.read_sql_query(q, self.db, params=(contract,) if contract else ())
        for c in ("t", "at"):
            df[c] = pd.to_datetime(df[c], utc=True)
        return df

    def counts(self) -> dict:
        one = lambda q: self.db.execute(q).fetchone()[0]  # noqa: E731
        return {"bars": one("SELECT COUNT(*) FROM bars"), "backfilled": one("SELECT COUNT(*) FROM bars WHERE backfilled = 1"),
                "conflicts": one("SELECT COUNT(*) FROM conflicts"), "rejects": one("SELECT COUNT(*) FROM rejects"),
                "holes_open": one(f"SELECT COUNT(*) FROM holes WHERE status NOT IN {RESOLVED}")}

    def commit(self) -> None:
        self.db.commit()
