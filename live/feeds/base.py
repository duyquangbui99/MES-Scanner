"""The contract every live source meets (Replay now; a real-time feed later).

A feed yields FINISHED 1-minute bars, stamped at their open like the history, with the contract each belongs to and the source, plus
connection events. It delivers every outright contract it receives, not only the front month, because the volume roll rule (MES: the
previous session's volume leader) needs them all. It does no cleaning, deduplication or gap filling: that is the ingestion step's job, so
every source is held to the same rules and a fault looks the same whichever source produced it. Research only: nothing here sends orders.
"""

from __future__ import annotations

import abc
import math
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass

import pandas as pd

MINUTE = pd.Timedelta(minutes=1)
COLUMNS = ["o", "h", "l", "c", "v", "contract", "source", "received"]


@dataclass(frozen=True)
class Bar:
    t: pd.Timestamp         # open time, UTC, on the minute
    contract: str           # e.g. MESH7
    o: float
    h: float
    l: float
    c: float
    v: float
    source: str
    received: pd.Timestamp  # when the source had it (UTC)


@dataclass(frozen=True)
class FeedEvent:
    kind: str               # "connected" or "disconnected"
    at: pd.Timestamp
    source: str
    detail: str = ""


Item = Bar | FeedEvent


def problems(bar: Bar, root: str = "MES") -> list[str]:
    """Why a bar cannot be used as delivered (empty if it can). A bar still forming when received is refused: finished bars only."""
    out = []
    aware = bar.t.tzinfo is not None and bar.received.tzinfo is not None
    if not aware or str(bar.t.tz) != "UTC":
        out.append("time not UTC")
    elif bar.t != bar.t.floor("min"):
        out.append("time not on the minute")
    if aware and bar.received < bar.t + MINUTE:
        out.append("bar not finished when received")
    if not re.fullmatch(rf"{root}[HMUZ]\d", bar.contract):
        out.append(f"not an outright {root} contract")
    if not all(math.isfinite(x) and x > 0 for x in (bar.o, bar.h, bar.l, bar.c)):
        out.append("price missing or not positive")
    elif not bar.l <= min(bar.o, bar.c) <= max(bar.o, bar.c) <= bar.h:
        out.append("high and low do not contain open and close")
    if not (math.isfinite(bar.v) and bar.v >= 0 and bar.v == int(bar.v)):
        out.append("volume missing, negative or fractional")
    return out


@dataclass
class FeedStatus:
    """What the runner and the dashboard know about a feed's health."""

    source: str
    connected: bool = False
    last_message: pd.Timestamp | None = None  # when the latest bar or event arrived
    last_bar: pd.Timestamp | None = None      # open time of the newest bar seen
    bars: int = 0
    connections: int = 0

    @property
    def reconnects(self) -> int:
        return max(self.connections - 1, 0)

    def note(self, item: Item) -> None:
        if isinstance(item, FeedEvent):
            self.last_message = item.at
            self.connected = item.kind == "connected"
            self.connections += self.connected
            return
        self.last_message = item.received
        self.bars += 1
        if self.last_bar is None or item.t > self.last_bar:
            self.last_bar = item.t

    def lag(self, now: pd.Timestamp) -> pd.Timedelta | None:
        """How far the newest bar's close is behind `now` (None before the first bar)."""
        return None if self.last_bar is None else now - (self.last_bar + MINUTE)


class Feed(abc.ABC):
    """A source of bars and connection events. `stream()` keeps `status` current as items pass through."""

    source = "feed"

    def __init__(self) -> None:
        self.status = FeedStatus(self.source)

    async def stream(self) -> AsyncIterator[Item]:
        async for item in self._items():
            self.status.note(item)
            yield item

    @abc.abstractmethod
    def _items(self) -> AsyncIterator[Item]: ...


def frame(bars: list[Bar]) -> pd.DataFrame:
    """Bars as delivered (in arrival order, repeats kept), in the history's layout: index t (UTC open time), o h l c v, contract."""
    df = pd.DataFrame([{k: getattr(b, k) for k in COLUMNS} for b in bars], columns=COLUMNS,
                      index=pd.DatetimeIndex([b.t for b in bars], name="t"))
    return df.astype({k: "float64" for k in "ohlcv"})
