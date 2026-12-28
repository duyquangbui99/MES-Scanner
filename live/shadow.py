"""One session through the shadow scanner: feed -> ingestion -> a logged forecast at every 5-minute close -> outcomes.

The same loop serves the live mode and the next-morning mode (the day's downloaded bars replayed through the Replay feed, with the download
itself as the backfill source, so a minute missing from it is a minute without trades). A decision at `at` is made `wait` after `at`, once
the bar before it has had time to arrive: if the ingestor says the data is not ready, the decision is logged with the reasons and no forecast.

A session counts as done only when `run_session` has finished it (table `shadow_days`). A run that stops halfway (a crash, a power cut) leaves
the day unfinished; running it again skips the decisions already logged, logs the rest and the outcomes, and only then marks it finished.
Research only: nothing here can send an order.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from live.feeds.base import MINUTE, Bar, Feed
from live.forecasts import ForecastLog, RunInfo, decision_times
from live.ingest import Ingestor
from live.outcomes import update as update_outcomes
from live.store import Store, ns
from quant import scanner as sc

DAYS_SCHEMA = """
CREATE TABLE IF NOT EXISTS shadow_days (trading_day TEXT PRIMARY KEY, finished INTEGER, decisions TEXT, outcomes TEXT, mode TEXT);
"""


def finished_days(store: Store) -> set[str]:
    store.db.executescript(DAYS_SCHEMA)
    return {d for (d,) in store.db.execute("SELECT trading_day FROM shadow_days")}


def mark_finished(store: Store, day: pd.Timestamp, counts: dict, mode: str) -> None:
    store.db.executescript(DAYS_SCHEMA)
    store.db.execute("INSERT OR IGNORE INTO shadow_days VALUES (?, ?, ?, ?, ?)", (str(day.date()), ns(pd.Timestamp.now(tz="UTC")),
                                                                                 json.dumps(counts["decisions"]), json.dumps(counts["outcomes"]), mode))
    store.commit()


def decide(ing: Ingestor, log: ForecastLog, at: pd.Timestamp, now: pd.Timestamp, cfg, models: dict, info: RunInfo) -> str:
    ing.check(now)
    reasons = ing.ready(at, now)
    bars = ing.frame(until=at)
    parts = None if reasons else sc.snapshot_parts(bars, at, cfg, models)
    age = now - (bars.index.max() + MINUTE) if len(bars) else None
    day_start = pd.Timestamp(bars["trading_day"].iloc[-1].date() - pd.Timedelta(days=1)).replace(hour=17).tz_localize("America/Chicago")
    backfilled = ing.store.db.execute("SELECT COUNT(*) FROM bars WHERE backfilled = 1 AND contract = ? AND t >= ? AND t < ?",
                                      (str(bars["contract"].iloc[-1]), ns(day_start), ns(at))).fetchone()[0]
    return log.record(at, pd.Timestamp.now(tz="UTC"), info, models, reasons, bars, parts, age, backfilled)


async def run_session(feed: Feed, ing: Ingestor, log: ForecastLog, day: pd.Timestamp, cfg, models: dict, info: RunInfo, events: Path,
                      wait: pd.Timedelta = pd.Timedelta(seconds=5)) -> dict:
    """Feeds the session, decides at every 5-minute close, then scores whatever windows have closed. Returns counts (no accuracy)."""
    pending = list(decision_times(day, cfg))
    counts: dict[str, int] = {}

    def due(until: pd.Timestamp) -> None:
        while pending and pending[0] + wait <= until:
            at = pending.pop(0)
            r = decide(ing, log, at, at + wait, cfg, models, info)  # on everything that had arrived by at + wait
            counts[r] = counts.get(r, 0) + 1

    last_check, end = None, None
    async for x in feed.stream():
        end = x.received if isinstance(x, Bar) else x.at
        due(end - pd.Timedelta(1))  # decisions that fell before this item arrived
        ing.on_item(x)
        if last_check is None or end - last_check >= MINUTE:
            ing.check(end)
            last_check = end
    if pending:  # the feed ended before these decision times: decided on what arrived
        end = pending[-1] + wait
        due(end)
    if end is not None:
        ing.check(end)
    outcomes = update_outcomes(ing, cfg, events, end) if end is not None else {}
    out = {"decisions": counts, "outcomes": outcomes}
    mark_finished(ing.store, day, out, info.mode)
    return out
