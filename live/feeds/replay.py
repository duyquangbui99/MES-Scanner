"""Replay feed: stored 1-minute bars played back the way a live source delivers them, with faults injected on purpose.

Each bar arrives when it finishes (open time + 1 minute + `latency`) on a virtual clock, so a session replays in milliseconds and every
timestamp is what a live process would have seen (`speed` > 0 sleeps instead: 60 plays a minute per second). `Faults` scripts what goes wrong:
* `duplicate`: the same bar sent twice; `conflict`: a second copy with different values;
* `drop`: a bar that never arrives; `delay`: a bar that arrives late (later bars overtake it, so it arrives out of order);
* `outages`: the connection drops; bars finishing while it is down are lost, or resent on reconnect (`resend`, a feed that replays from its
  last timestamp), and the last `overlap` minutes before the drop can be sent again (a source that repeats recent bars on every message);
* `stalls`: the feed stays connected but goes silent, then everything from the stall arrives at once (a stale feed that catches up).
Faults are keyed by bar open time (UTC) and hit every contract in that minute. With no faults the feed returns the stored bars exactly.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

import pandas as pd

from live.feeds.base import MINUTE, Bar, Feed, FeedEvent, Item


@dataclass(frozen=True)
class Outage:
    start: pd.Timestamp    # when the connection drops
    minutes: float         # how long it stays down
    resend: bool = True    # bars finishing while down arrive on reconnect (False: they are lost)
    overlap: int = 0       # minutes of bars before the drop sent again on reconnect


@dataclass(frozen=True)
class Stall:
    start: pd.Timestamp
    minutes: float


@dataclass
class Faults:
    duplicate: set = field(default_factory=set)
    conflict: dict = field(default_factory=dict)   # open time -> {"c": 6001.25, ...} for the second copy
    drop: set = field(default_factory=set)
    delay: dict = field(default_factory=dict)      # open time -> seconds late
    outages: list[Outage] = field(default_factory=list)
    stalls: list[Stall] = field(default_factory=list)


def schedule(bars: pd.DataFrame, faults: Faults, latency: pd.Timedelta) -> list[tuple[pd.Timestamp, dict | str]]:
    """(arrival time, bar fields or event kind) in arrival order. Bars need o h l c v and `contract` (or the raw files' `symbol`)."""
    if bars.empty:
        return []
    col = "contract" if "contract" in bars else "symbol"
    pend = []
    for t, o, h, l, c, v, k in zip(bars.index, *(bars[x].to_numpy() for x in "ohlcv"), bars[col].to_numpy()):
        if t in faults.drop:
            continue
        due = t + MINUTE + latency + pd.Timedelta(seconds=faults.delay.get(t, 0))
        b = {"t": t, "contract": str(k), "o": float(o), "h": float(h), "l": float(l), "c": float(c), "v": float(v)}
        pend.append((due, b))
        if t in faults.duplicate:
            pend.append((due, b))
        if t in faults.conflict:
            pend.append((due, {**b, **faults.conflict[t]}))
    for s in faults.stalls:
        end = s.start + pd.Timedelta(minutes=s.minutes)
        pend = [(end if s.start <= d < end else d, b) for d, b in pend]
    events = [(bars.index.min(), "connected")]
    for o in faults.outages:
        up = o.start + pd.Timedelta(minutes=o.minutes)
        before = [b for d, b in pend if d < o.start]
        inside = [b for d, b in pend if o.start <= d < up]
        pend = [(d, b) for d, b in pend if not o.start <= d < up]
        if o.resend:
            pend += [(up, b) for b in inside]
        if o.overlap and before:
            last = max(b["t"] for b in before)
            seen: dict = {}
            for b in before:
                if b["t"] > last - o.overlap * MINUTE:
                    seen.setdefault((b["t"], b["contract"]), b)  # the first copy, as the source last sent it
            pend += [(up, b) for b in seen.values()]
        events += [(o.start, "disconnected"), (up, "connected")]
    order = [(d, 0, d, i, e) for i, (d, e) in enumerate(events)] + [(d, 1, b["t"], i, b) for i, (d, b) in enumerate(pend)]
    return [(x[0], x[4]) for x in sorted(order, key=lambda x: x[:4])]  # events first at equal times, then bars by open time


class ReplayFeed(Feed):
    source = "replay"

    def __init__(self, bars: pd.DataFrame, faults: Faults | None = None, latency: pd.Timedelta = pd.Timedelta(0), speed: float | None = None):
        super().__init__()
        self.plan = schedule(bars.sort_index(kind="stable"), faults or Faults(), latency)
        self.speed = speed
        self.now: pd.Timestamp | None = None  # the virtual clock: arrival time of the latest item

    async def _items(self) -> AsyncIterator[Item]:
        for at, x in self.plan:
            if self.speed and self.now is not None:
                await asyncio.sleep((at - self.now).total_seconds() / self.speed)
            else:
                await asyncio.sleep(0)
            self.now = at
            yield FeedEvent(x, at, self.source) if isinstance(x, str) else Bar(**x, source=self.source, received=at)
