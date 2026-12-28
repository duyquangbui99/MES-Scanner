"""D2 rehearsal on real data: replay the raw bars of every contract (spreads included) through the Replay feed and the ingestor, with
faults injected and a backfill from the same raw files, and require the rebuilt session to equal the research's clean bars exactly.

    uv run python scripts/ingest_rehearsal.py

Uses the replay parity harness's 24 development sessions (roll days, both kinds of half day, FOMC, CPI, jobs, daylight-saving Mondays).
Reads development data only: raw rows after 2026-03-24 are filtered out on read, so neither the spent holdout nor fresh data is loaded.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from live.feeds import Faults, Outage, ReplayFeed, Stall  # noqa: E402
from live.ingest import COLUMNS, FrameBackfill, Ingestor  # noqa: E402
from live.store import Store  # noqa: E402
from quant import data as qd  # noqa: E402
from scripts.replay_parity import pick_sessions  # noqa: E402

DEV_END = pd.Timestamp("2026-03-24 16:00", tz="America/Chicago")  # the halt of the last development session (from 17:00 it is 25 March's)
M = pd.Timedelta(minutes=1)


def load_raw_dev() -> pd.DataFrame:
    parts = [pq.read_table(f, filters=[("t", "<", DEV_END.tz_convert("UTC"))]).to_pandas() for f in sorted((ROOT / "data" / "raw").glob("MES_*.parquet"))]
    raw = pd.concat(parts).sort_index(kind="stable")
    assert qd.trading_day(raw.index).max() <= pd.Timestamp("2026-03-24"), "development data only"
    return raw


def faults(day: pd.DataFrame) -> Faults:
    t = day.index.unique()
    at = lambda i: t[i] + M + pd.Timedelta(seconds=30)  # noqa: E731
    return Faults(duplicate={t[100], t[700]}, conflict={t[200]: {"v": 999999.0}}, drop={t[300], t[900], t[901]},
                  delay={t[400]: 150, t[950]: 30}, outages=[Outage(at(600), 5, overlap=5), Outage(at(800), 3, resend=False)],
                  stalls=[Stall(at(1000), 4)])


async def run(ing: Ingestor, feed: ReplayFeed) -> None:
    last = None
    async for x in feed.stream():
        ing.on_item(x)
        if last is None or feed.now.floor("min") > last:
            last = feed.now.floor("min")
            ing.check(feed.now)


def main() -> int:
    clean = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    raw = load_raw_dev()
    raw_day = pd.Series(qd.trading_day(raw.index), index=raw.index)
    degraded = set(json.loads((ROOT / "data" / "degraded_days.json").read_text())["days"])
    days = sorted(clean["trading_day"].unique())
    bad = 0
    for day, label in pick_sessions(clean):
        prev = days[days.index(day) - 1]
        hist = clean[(clean["trading_day"] <= prev) & (clean["trading_day"] >= days[days.index(day) - 60])]
        seed = raw[(raw_day == prev).to_numpy()]
        live = raw[(raw_day == day).to_numpy()]
        want = clean[clean["trading_day"] == day][COLUMNS]
        for mode in ("clean", "faults"):
            t0 = time.perf_counter()
            ing = Ingestor(Store(), hist, seed, backfill=FrameBackfill(live), degraded=degraded)
            asyncio.run(run(ing, ReplayFeed(live, faults(live) if mode == "faults" else None)))
            got = ing.frame()
            got = got[got["trading_day"] == day]
            try:
                pd.testing.assert_frame_equal(got, want, check_exact=True, check_freq=False)
                same = True
            except AssertionError as e:
                same, bad = False, bad + 1
                print(e)
            h = ing.store.holes()
            c = ing.store.counts()
            print(f"{day.date()} {mode:6s} exact: {same}  bars {len(got)}  spreads {ing.spreads}  rejected {c['rejects']}  conflicts {c['conflicts']}  "
                  f"holes {dict(h['status'].value_counts())}  backfilled {c['backfilled']}  open {c['holes_open']}  "
                  f"{time.perf_counter() - t0:.1f}s  [{label}]")
    print(f"\n{'all exact' if not bad else f'{bad} sessions differ'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
