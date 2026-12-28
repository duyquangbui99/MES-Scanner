"""Replay stored development sessions through the Replay feed and check what arrives (D1; offline, nothing connects to a real source).

    uv run python scripts/replay_feed.py                         # the parity harness's 24 sessions, clean: must return the stored bars exactly
    uv run python scripts/replay_feed.py --day 2026-03-18 --demo # one session with every fault injected, summarized

Reads only data/clean (development data up to 2026-03-24). Fresh data after the spent holdout is never replayed here.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from live.feeds import Bar, Faults, FeedEvent, Outage, ReplayFeed, Stall, frame, problems  # noqa: E402
from quant import data as qd  # noqa: E402
from scripts.replay_parity import pick_sessions  # noqa: E402

M = pd.Timedelta(minutes=1)
COLS = ["o", "h", "l", "c", "v", "contract"]


def values_equal(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    """Same times, contracts and exact values. Types may differ: the feed carries volume as a float, the store as an integer (ingestion's job)."""
    try:
        pd.testing.assert_frame_equal(a, b, check_dtype=False, check_exact=True, check_freq=False)
        return True
    except AssertionError:
        return False


async def collect(feed: ReplayFeed) -> list:
    return [x async for x in feed.stream()]


def demo_faults(day: pd.DataFrame) -> Faults:
    t = day.index
    at = lambda i: t[i] + M + pd.Timedelta(seconds=30)  # noqa: E731
    return Faults(duplicate={t[100]}, conflict={t[200]: {"c": float(day["c"].iloc[200]) + 0.25}}, drop={t[300]}, delay={t[400]: 150},
                  outages=[Outage(at(600), 5, overlap=5), Outage(at(800), 3, resend=False)], stalls=[Stall(at(1000), 4)])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--day")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    days = [pd.Timestamp(a.day)] if a.day else [d for d, _ in pick_sessions(bars)]
    bad = 0
    for d in days:
        day = bars[bars["trading_day"] == d]
        feed = ReplayFeed(day, demo_faults(day) if a.demo else None)
        items = asyncio.run(collect(feed))
        got = [x for x in items if isinstance(x, Bar)]
        refused = sum(bool(problems(b)) for b in got)
        if not a.demo:
            same = values_equal(frame(got)[COLS], day[COLS])
            bad += (not same) + refused
            print(f"{d.date()}  {len(day):5d} stored  {len(got):5d} delivered  exact: {same}  refused: {refused}")
            continue
        g = frame(got)
        ts = list(g.index)
        print(f"{d.date()}: {len(day)} stored bars, {len(got)} delivered, {refused} refused by the validator")
        copies = g.reset_index().groupby(["t", "contract"])[["o", "h", "l", "c", "v"]]
        print(f"  extra copies of a minute: {int(g.index.duplicated().sum())}, minutes whose copies differ: "
              f"{int((copies.nunique() > 1).any(axis=1).sum())}")
        print(f"  never delivered: {[str(x) for x in sorted(set(day.index) - set(ts))][:8]}")
        print(f"  arrived out of order: {sum(1 for i in range(1, len(ts)) if ts[i] < ts[i - 1])}")
        print(f"  events: {[(e.kind, str(e.at)) for e in items if isinstance(e, FeedEvent)]}")
        s = feed.status
        print(f"  status: connected={s.connected} bars={s.bars} reconnects={s.reconnects} last_bar={s.last_bar}")
    if not a.demo:
        print(f"\n{len(days)} sessions, {'all exact' if not bad else f'{bad} problems'}")
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
