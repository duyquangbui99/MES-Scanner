"""Ingestion: turns a feed's bars into the history the scanner computes on, and says whether that history can be trusted right now.

* **Validate** every bar (live/feeds/base.py: problems); refused bars are kept in the store's rejects, never used.
* **Once per minute and contract**: a repeat is ignored, a copy with different values keeps the first and is logged as a conflict, and a bar
  that arrives late or out of order simply fills its minute (the frame is always rebuilt in time order).
* **Contract roll** exactly as the research (quant/data.py: front_months): each day trades the contract with the latest expiry among the
  history's last contract and every previous session's volume leader, which is why every contract's bars are stored.
* **Holes**: a minute of the front contract whose bar has not arrived `grace` after it finished. With a backfill source, each run of
  missing minutes is fetched once: what comes back is stored (marked backfilled), and what does not is a quiet minute (no trades). Without
  one, a run inside RTH or of `quiet_run` minutes or more is an unverified gap; a shorter overnight run is assumed quiet, as the research's
  data checks do (quant/data.py: quality).
* **Stale**: inside RTH, a disconnected feed or no front-month bar for more than `stale_after`. Overnight silence is normal and not stale.
* `frame()` is the history plus the stored live days in the research's layout (o h l c v contract segment trading_day degraded), ready for
  quant/scanner.py; `ready(at, now)` lists what stops a forecast at `at` from being trusted (empty: it can be).
Research only: nothing here sends orders.
"""

from __future__ import annotations

from typing import Protocol

import numpy as np
import pandas as pd

from live.feeds.base import MINUTE, Bar, FeedEvent, Item, problems
from live.store import RESOLVED, Store
from quant import calendar as cal
from quant import data as qd
from quant import features as qf
from quant import fresh as fr

COLUMNS = ["o", "h", "l", "c", "v", "contract", "segment", "trading_day", "degraded"]


class Backfill(Protocol):
    """Finished bars of every contract with open time in [start, end), in the raw files' layout (index t, symbol, o h l c v).
    Must raise if the source does not yet have the whole range: a minute it returns nothing for is taken as a minute with no trades."""

    source: str

    def fetch(self, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame: ...


class FrameBackfill:
    """Backfill from bars already in memory (tests and replay rehearsals). `fail` makes the next n requests raise."""

    source = "backfill"

    def __init__(self, raw: pd.DataFrame, fail: int = 0):
        self.raw, self.fail, self.calls = raw, fail, []

    def fetch(self, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
        self.calls.append((start, end))
        if self.fail:
            self.fail -= 1
            raise ConnectionError("backfill source unavailable")
        return self.raw[(self.raw.index >= start) & (self.raw.index < end)]


def session_minutes(day: pd.Timestamp) -> pd.DatetimeIndex:
    """Every minute of a trading day's session (5 PM CT the evening before to the halt), as UTC open times."""
    start = pd.Timestamp(day.date() - pd.Timedelta(days=1)).replace(hour=17).tz_localize(cal.CT)
    end = pd.Timestamp(day.date()).tz_localize(cal.CT) + pd.Timedelta(minutes=int(cal.halt_minute([day])[0]))
    return pd.date_range(start, end, freq="1min", inclusive="left").tz_convert("UTC")


def in_rth(t: pd.DatetimeIndex, day: pd.Timestamp) -> np.ndarray:
    mod = qf.minute_of_day(t)
    return (mod >= qf.RTH_OPEN) & (mod < min(qf.RTH_CLOSE, int(cal.halt_minute([day])[0])))


def runs(minutes: list[pd.Timestamp]) -> list[list[pd.Timestamp]]:
    """Consecutive minutes grouped: [[10:01, 10:02], [10:07]]."""
    out: list[list[pd.Timestamp]] = []
    for t in sorted(minutes):
        if out and t - out[-1][-1] == MINUTE:
            out[-1].append(t)
        else:
            out.append([t])
    return out


class Ingestor:
    def __init__(self, store: Store, history: pd.DataFrame, seed_raw: pd.DataFrame, backfill: Backfill | None = None, root: str = "MES",
                 stale_after: pd.Timedelta = pd.Timedelta(minutes=2), grace: pd.Timedelta = pd.Timedelta(seconds=30), quiet_run: int = 5,
                 max_tries: int = 3, degraded: set[str] | None = None):
        """`history`: clean front-month bars (research layout) up to its last trading day; live days are the ones after it.
        `seed_raw`: every contract's bars (raw layout) for at least that last day, for the volume roll."""
        self.store, self.backfill, self.root = store, backfill, root
        self.stale_after, self.grace, self.quiet_run, self.max_tries = stale_after, grace, quiet_run, max_tries
        self.degraded = set(degraded or ())
        self.history = history.assign(degraded=history["degraded"] if "degraded" in history else False)[COLUMNS]
        self.last_day = history["trading_day"].max()
        self.start_contract, self.start_segment = str(history["contract"].iloc[-1]), int(history["segment"].iloc[-1])
        seed = seed_raw[qd.is_outright(seed_raw["symbol"], root)]
        seed = seed.assign(trading_day=qd.trading_day(seed.index))
        seed = seed[seed["trading_day"] <= self.last_day]
        if self.last_day not in set(seed["trading_day"]):
            raise ValueError(f"seed_raw must hold every contract's bars for {self.last_day.date()}, the history's last day (volume roll)")
        self.seed_volume = seed.groupby(["trading_day", "symbol"], sort=True)["v"].sum()
        self.connected = False
        self.spreads = 0
        self.stale_reason: str | None = None
        self.tries: dict[pd.Timestamp, int] = {}
        self._cache: tuple[int, pd.DataFrame, dict] | None = None
        self._raw, self._rowid = None, 0
        self._sessions: dict[pd.Timestamp, list[pd.Timestamp]] = {}

    # --- intake ---------------------------------------------------------------------------------------------------------------

    def on_item(self, item: Item) -> str:
        """Takes one feed item. Returns what happened: connected / disconnected / spread / rejected / history / stored / duplicate / conflict."""
        if isinstance(item, FeedEvent):
            self.store.event(item.at, item.kind, item.source, item.detail)
            self.connected = item.kind == "connected"
            return item.kind
        return self._take(item, backfilled=False)

    def _take(self, bar: Bar, backfilled: bool) -> str:
        if "-" in bar.contract:  # calendar spreads come with a parent-symbol feed: not used, not a fault
            self.spreads += 1
            return "spread"
        bad = problems(bar, self.root)
        if bad:
            self.store.reject(bar, bad)
            return "rejected"
        if qd.trading_day(pd.DatetimeIndex([bar.t]))[0] <= self.last_day:
            return "history"  # the history already holds this day
        out = self.store.add(bar, backfilled)
        if out == "stored" and not backfilled:
            hole = self.store.db.execute("SELECT status FROM holes WHERE contract = ? AND t = ?", (bar.contract, bar.t.value)).fetchone()
            if hole and hole[0] not in ("filled", "quiet"):
                self.store.set_hole(bar.contract, bar.t, "arrived", bar.received, f"was {hole[0]}")
        return out

    # --- the research layout ----------------------------------------------------------------------------------------------------

    def fronts(self, days: list[pd.Timestamp], live: pd.DataFrame) -> dict[pd.Timestamp, str]:
        """Front contract of each live day: the latest expiry among the history's last contract and the volume leader of every session
        from the history's last day up to the day before (quant/data.py: front_months, which replaces only with a later expiry)."""
        vol = pd.concat([self.seed_volume, live.groupby(["trading_day", "symbol"], sort=True)["v"].sum()])
        leaders = {d: vol.loc[d].idxmax() for d in vol.index.get_level_values(0).unique() if d >= self.last_day}
        key = lambda s: qd.expiry_key(s)  # noqa: E731
        out = {}
        for d in sorted(days):
            out[d] = max([self.start_contract] + [c for p, c in leaders.items() if p < d], key=key)
        return out

    def _live(self) -> tuple[pd.DataFrame, dict]:
        if self._cache and self._cache[0] == self.store.version:
            return self._cache[1], self._cache[2]
        new, self._rowid = self.store.bars_after(self._rowid)
        new = new.assign(trading_day=qd.trading_day(new.index))
        new = new[new["trading_day"] > self.last_day]
        live = new if self._raw is None else pd.concat([self._raw, new]).sort_index(kind="stable")
        self._raw = live
        days = sorted(set(live["trading_day"]))
        front = self.fronts(days, live)
        self._cache = (self.store.version, live, front)
        return live, front

    def frame(self, until: pd.Timestamp | None = None) -> pd.DataFrame:
        """History plus every stored live bar of each day's front contract, in the research's layout; bars opening before `until` only."""
        live, front = self._live()
        fb = live[live["symbol"].to_numpy() == live["trading_day"].map(front).to_numpy()]
        seg, prev, segment = self.start_segment, self.start_contract, {}
        for d in sorted(front):
            seg += front[d] != prev
            prev, segment[d] = front[d], seg
        fb = fb.assign(contract=fb["symbol"].astype(self.history["contract"].dtype), segment=fb["trading_day"].map(segment).astype("int32"),
                       degraded=pd.Index(fb.index.strftime("%Y-%m-%d")).isin(self.degraded))
        fb = fb[COLUMNS].astype(self.history.dtypes.to_dict())
        fb.index = fb.index.as_unit(self.history.index.unit)
        out = pd.concat([self.history, fb])
        return out if until is None else out[out.index < until]

    # --- holes, backfill, staleness --------------------------------------------------------------------------------------------

    def days(self, now: pd.Timestamp) -> list[pd.Timestamp]:
        """Live trading days up to now: the exchange calendar's sessions and any day with stored bars."""
        today = qd.trading_day(pd.DatetimeIndex([now]))[0]
        if today not in self._sessions:
            self._sessions[today] = fr.expected_sessions(self.last_day + pd.Timedelta(days=1), today) if today > self.last_day else []
        live, _ = self._live()
        return sorted(set(self._sessions[today]) | {d for d in set(live["trading_day"]) if d <= today})

    def absent(self, now: pd.Timestamp, until: pd.Timestamp) -> dict[pd.Timestamp, tuple[str, list[pd.Timestamp]]]:
        """Per live day up to `now`: (front contract, its session minutes opening before `until` that are not stored)."""
        live, _ = self._live()
        days = self.days(now)
        front = self.fronts(days, live)
        out = {}
        for d in days:
            want = session_minutes(d)
            have = live.index[(live["trading_day"] == d).to_numpy() & (live["symbol"] == front[d]).to_numpy()]
            gone = want[want < until].difference(have)
            if len(gone):
                out[d] = (front[d], list(gone))
        return out

    def check(self, now: pd.Timestamp) -> None:
        """Find new holes and resolve them (backfill, or classify), then update the stale state. Call it every minute or so."""
        known = self.store.holes()
        status = {(c, t): s for c, t, s in zip(known["contract"], known["t"], known["status"])}
        for d, (contract, gone) in self.absent(now, until=now - self.grace - MINUTE + pd.Timedelta(1)).items():  # finished `grace` ago
            todo = [t for t in gone if status.get((contract, t)) not in RESOLVED + ("unverified", "failed")]
            for run in runs(todo):
                self._resolve(d, contract, run, now)
        self._stale(now)
        self.store.commit()

    def _resolve(self, day: pd.Timestamp, contract: str, run: list[pd.Timestamp], now: pd.Timestamp) -> None:
        span = f"{run[0]} +{len(run)} min"
        if self.backfill is None:
            rth = bool(in_rth(pd.DatetimeIndex(run), day).any())
            status = "unverified" if rth or len(run) >= self.quiet_run else "assumed quiet"
            for t in run:
                self.store.set_hole(contract, t, status, now, "inside RTH" if rth else f"{len(run)} overnight minutes")
            self.store.event(now, "gap", "ingest", f"{contract} {span}: {status}")
            return
        try:
            got = self.backfill.fetch(run[0], run[-1] + MINUTE)
        except Exception as e:  # noqa: BLE001  any failure of the source leaves the hole open and is retried
            n = self.tries[run[0]] = self.tries.get(run[0], 0) + 1
            status = "failed" if n >= self.max_tries else "retrying"
            for t in run:
                self.store.set_hole(contract, t, status, now, f"try {n}: {e}")
            self.store.event(now, "backfill failed", self.backfill.source, f"{contract} {span}, try {n}: {e}")
            return
        got = got[qd.is_outright(got["symbol"], self.root)]
        for t, s, o, h, l, c, v in zip(got.index, got["symbol"], *(got[x].to_numpy() for x in "ohlcv")):
            self._take(Bar(t, str(s), float(o), float(h), float(l), float(c), float(v), self.backfill.source, now), backfilled=True)
        filled = 0
        for t in run:
            ok = self.store.has(contract, t)
            filled += ok
            self.store.set_hole(contract, t, "filled" if ok else "quiet", now)
        self.store.event(now, "backfill", self.backfill.source, f"{contract} {span}: {filled} filled, {len(run) - filled} quiet")

    def stale(self, now: pd.Timestamp) -> str | None:
        """Why the feed counts as stale now (None: it does not). Only inside RTH of a session: overnight silence is normal."""
        day = qd.trading_day(pd.DatetimeIndex([now]))[0]
        if day <= self.last_day or day not in self.days(now) or not in_rth(pd.DatetimeIndex([now.floor("min")]), day)[0]:
            return None
        if not self.connected:
            return "feed disconnected"
        live, front = self._live()
        mine = live.index[(live["trading_day"] == day).to_numpy() & (live["symbol"] == front.get(day)).to_numpy()]
        last = mine.max() + MINUTE if len(mine) else None
        if last is None or now - last > self.stale_after:
            return f"no {front.get(day, 'front-month')} bar since {last}" if last is not None else "no bar yet this session"
        return None

    def _stale(self, now: pd.Timestamp) -> None:
        why = self.stale(now)
        if (why is None) != (self.stale_reason is None):
            self.store.event(now, "stale" if why else "fresh", "ingest", why or f"was: {self.stale_reason}")
        self.stale_reason = why

    def unresolved(self, until: pd.Timestamp, now: pd.Timestamp) -> list[pd.Timestamp]:
        """Front-month minutes opening before `until` that are neither stored nor resolved (filled, quiet, assumed quiet, arrived late)."""
        known = self.store.holes()
        ok = {(c, t) for c, t, s in zip(known["contract"], known["t"], known["status"]) if s in RESOLVED}
        return sorted(t for _, (c, ts_) in self.absent(now, until=until).items() for t in ts_ if (c, t) not in ok)

    def ready(self, at: pd.Timestamp, now: pd.Timestamp) -> list[str]:
        """What stops a forecast at decision time `at` (computed at `now`) from being trusted; empty if nothing does. Every front-month
        minute before `at` must be stored or resolved, and the feed must not be stale."""
        out = []
        why = self.stale(now)
        if why:
            out.append(f"stale: {why}")
        gone = self.unresolved(at, now)
        if gone:
            out.append(f"{len(gone)} minute(s) missing before {at} (first {gone[0]})")
        return out
