"""D2: ingestion (offline, through the Replay feed): duplicates, missing bars, backfill, reconnects, stale feeds, the roll, parity."""

import asyncio

import numpy as np
import pandas as pd
import pytest

from live.feeds import Bar, Faults, FeedEvent, Outage, ReplayFeed, Stall
from live.ingest import FrameBackfill, Ingestor, session_minutes
from live.store import Store
from quant import data as qd
from tests.test_features import sessions

CT = "America/Chicago"
M = pd.Timedelta(minutes=1)
DAYS = [pd.Timestamp(d) for d in ("2026-03-03", "2026-03-04", "2026-03-05", "2026-03-06", "2026-03-09")]
COLS = ["o", "h", "l", "c", "v", "contract", "segment", "trading_day", "degraded"]


def market(back_volume_from=None):
    """Raw bars of two contracts (every minute of every day), the research's continuous front-month bars, and the raw layout."""
    front = sessions(DAYS, seed=21)
    back = sessions(DAYS, seed=22)
    back[["o", "h", "l", "c"]] += 40.0
    back["contract"] = "MESM6"
    back["v"] = 1.0
    if back_volume_from is not None:
        back.loc[back["trading_day"] >= back_volume_from, "v"] = 500.0  # MESM6 becomes the volume leader
    raw = pd.concat([front, back]).sort_index(kind="stable")
    raw = raw.rename(columns={"contract": "symbol"})[["symbol", "o", "h", "l", "c", "v"]].astype({"v": "uint64"})
    bars, _, _ = qd.continuous(raw, "MES", "volume")
    return raw, qd.flag_degraded(bars, [])


def setup(raw, bars, live_from=DAYS[3], backfill=None, **kw):
    hist = bars[bars["trading_day"] < live_from]
    seed = raw[qd.trading_day(raw.index) == hist["trading_day"].max()]
    live = raw[qd.trading_day(raw.index) >= live_from]
    return Ingestor(Store(), hist, seed, backfill=backfill, **kw), live


def drive(ing, feed, check=False, probe=None):
    """Feeds every item to the ingestor; with `check`, runs the hole check every 10 virtual minutes (the runner: every minute)."""
    async def go():
        last = None
        async for x in feed.stream():
            ing.on_item(x)
            if check and (last is None or feed.now.floor("10min") > last):
                last = feed.now.floor("10min")
                ing.check(feed.now)
            if probe:
                probe(ing, feed, x)
    asyncio.run(go())


def same(a, b):
    pd.testing.assert_frame_equal(a[COLS], b[COLS], check_dtype=False, check_exact=True, check_freq=False)


def t(day, hhmm):
    return pd.Timestamp(f"{day.date()} {hhmm}", tz=CT).tz_convert("UTC")


# --- parity -----------------------------------------------------------------------------------------------------------------


def test_a_clean_feed_rebuilds_the_research_bars_exactly():
    raw, bars = market()
    ing, live = setup(raw, bars)
    feed = ReplayFeed(live)
    drive(ing, feed, check=True)
    same(ing.frame(), bars)
    assert ing.frame().dtypes.to_dict() == bars[COLS].dtypes.to_dict()
    assert ing.store.counts()["bars"] == len(live) and ing.store.counts()["holes_open"] == 0
    assert ing.ready(t(DAYS[4], "10:00"), feed.now) == []


def test_the_roll_follows_the_research_rule_and_starts_a_new_segment():
    raw, bars = market(back_volume_from=DAYS[3])
    assert bars.loc[bars["trading_day"] == DAYS[4], "contract"].unique().tolist() == ["MESM6"]  # the research rolls on the day after
    ing, live = setup(raw, bars)
    drive(ing, ReplayFeed(live))
    f = ing.frame()
    same(f, bars)
    assert f.loc[f["trading_day"] == DAYS[3], "contract"].iloc[0] == "MESH6" and f["segment"].iloc[-1] == f["segment"].iloc[0] + 1


def test_frame_until_never_includes_a_bar_opening_at_or_after_the_cut():
    raw, bars = market()
    ing, live = setup(raw, bars)
    drive(ing, ReplayFeed(live))
    cut = t(DAYS[4], "10:05")
    assert ing.frame(until=cut).index.max() == cut - M


# --- duplicates, conflicts, order -------------------------------------------------------------------------------------------


def test_duplicates_are_stored_once_and_a_conflicting_copy_keeps_the_first():
    raw, bars = market()
    ing, live = setup(raw, bars)
    a, b = t(DAYS[3], "09:00"), t(DAYS[3], "09:30")
    outcomes = []
    feed = ReplayFeed(live, Faults(duplicate={a}, conflict={b: {"c": 1.0, "l": 1.0}}))
    drive(ing, feed, probe=lambda i, f, x: outcomes.append(x) if isinstance(x, Bar) else None)
    same(ing.frame(), bars)
    assert ing.store.counts()["conflicts"] == 2  # both contracts trade that minute
    kept = ing.frame().loc[b]
    assert kept["c"] == bars.loc[b, "c"]


def test_late_and_out_of_order_bars_fill_their_minute():
    raw, bars = market()
    ing, live = setup(raw, bars)
    late = t(DAYS[3], "10:00")
    drive(ing, ReplayFeed(live, Faults(delay={late: 600})), check=True)
    same(ing.frame(), bars)
    h = ing.store.holes()
    assert set(h.loc[h["t"] == late, "status"]) == {"arrived"}  # flagged as unverified at 10:01:30, then it came


def test_invalid_bars_are_refused_and_kept_for_review():
    raw, bars = market()
    ing, _ = setup(raw, bars)
    good = Bar(t(DAYS[3], "10:00"), "MESH6", 6000.0, 6001.0, 5999.0, 6000.5, 3.0, "x", t(DAYS[3], "10:01"))
    assert ing.on_item(good) == "stored"
    assert ing.on_item(Bar(**{**good.__dict__, "contract": "MESH6-MESM6"})) == "spread"
    assert ing.on_item(Bar(**{**good.__dict__, "contract": "ESH6"})) == "rejected"
    assert ing.on_item(Bar(**{**good.__dict__, "t": t(DAYS[3], "10:01")})) == "rejected"  # still forming when received
    assert ing.on_item(Bar(**{**good.__dict__, "t": t(DAYS[2], "10:00"), "received": t(DAYS[2], "10:01")})) == "history"
    assert ing.store.counts()["rejects"] == 2 and ing.store.counts()["bars"] == 1 and ing.spreads == 1


# --- missing bars -----------------------------------------------------------------------------------------------------------


def test_missing_bars_are_backfilled_and_the_frame_stays_exact():
    raw, bars = market()
    gone = {t(DAYS[3], "10:00"), t(DAYS[3], "10:01"), t(DAYS[4], "02:00")}
    bf = FrameBackfill(raw)
    ing, live = setup(raw, bars, backfill=bf)
    drive(ing, ReplayFeed(live, Faults(drop=gone)), check=True)
    same(ing.frame(), bars)
    h = ing.store.holes()
    assert set(h["t"]) == gone and set(h["status"]) == {"filled"} and len(bf.calls) == 2  # one request per run of minutes
    assert ing.store.counts()["backfilled"] == 2 * len(gone)  # both contracts' bars of those minutes


def test_a_minute_with_no_trades_is_quiet_not_a_gap():
    raw, bars = market()
    quiet = t(DAYS[3], "10:00")
    raw = raw[raw.index != quiet]
    bars = bars[bars.index != quiet]
    ing, live = setup(raw, bars, backfill=FrameBackfill(raw))
    feed = ReplayFeed(live)
    drive(ing, feed, check=True)
    same(ing.frame(), bars)
    assert ing.store.holes()["status"].tolist() == ["quiet"] and ing.ready(t(DAYS[4], "10:00"), feed.now) == []


def test_without_a_backfill_short_overnight_holes_are_assumed_quiet_and_rth_holes_block():
    raw, bars = market()
    night = {t(DAYS[3], "02:00"), t(DAYS[3], "02:01")}
    long_night = {t(DAYS[3], "03:00") + i * M for i in range(6)}
    rth = {t(DAYS[3], "10:00")}
    ing, live = setup(raw, bars)
    feed = ReplayFeed(live[live.index < t(DAYS[3], "11:00")], Faults(drop=night | long_night | rth))
    drive(ing, feed, check=True)
    st = ing.store.holes().set_index("t")["status"]
    assert set(st[list(night)]) == {"assumed quiet"} and set(st[list(long_night)]) == {"unverified"} and st[list(rth)].tolist() == ["unverified"]
    why = ing.ready(t(DAYS[3], "10:55"), feed.now)
    assert why and "7 minute(s) missing" in why[0]
    assert ing.ready(t(DAYS[3], "02:55"), feed.now) == []  # before the unverified holes, the history is complete
    for x in [r for r in live.itertuples() if r.Index in long_night | rth]:  # the lost bars turn up after all
        ing.on_item(Bar(x.Index, x.symbol, x.o, x.h, x.l, x.c, float(x.v), "replay", feed.now))
    assert ing.ready(t(DAYS[3], "10:55"), feed.now) == []
    assert set(ing.store.holes().set_index("t")["status"][list(rth)]) == {"arrived"}


def test_a_failing_backfill_is_retried_then_marked_failed():
    raw, bars = market()
    gone = t(DAYS[3], "10:00")
    ing, live = setup(raw, bars, backfill=FrameBackfill(raw, fail=2))
    drive(ing, ReplayFeed(live, Faults(drop={gone})), check=True)
    assert ing.store.holes()["status"].tolist() == ["filled"]  # third try worked
    same(ing.frame(), bars)
    ing2, _ = setup(raw, bars, backfill=FrameBackfill(raw, fail=99))
    feed = ReplayFeed(live, Faults(drop={gone}))
    drive(ing2, feed, check=True)
    assert ing2.store.holes()["status"].tolist() == ["failed"] and len(ing2.backfill.calls) == 3
    assert "1 minute(s) missing" in ing2.ready(t(DAYS[4], "10:00"), feed.now)[0]
    assert (ing2.store.events()["kind"] == "backfill failed").sum() == 3


def test_a_forecast_is_not_ready_until_the_bar_before_it_has_arrived():
    raw, bars = market()
    ing, live = setup(raw, bars)
    at = t(DAYS[3], "10:05")
    drive(ing, ReplayFeed(live[live.index < at - M]))  # the 10:04 bar has not come yet
    assert "1 minute(s) missing" in ing.ready(at, at + pd.Timedelta(seconds=1))[0]
    for x in live[live.index == at - M].itertuples():
        ing.on_item(Bar(x.Index, x.symbol, x.o, x.h, x.l, x.c, float(x.v), "replay", at + pd.Timedelta(seconds=1)))
    assert ing.ready(at, at + pd.Timedelta(seconds=2)) == []


# --- reconnects and stale feeds ---------------------------------------------------------------------------------------------


def test_a_reconnect_with_resend_and_overlap_leaves_no_gap_and_no_double_count():
    raw, bars = market()
    down = t(DAYS[3], "10:00") + pd.Timedelta(seconds=30)
    ing, live = setup(raw, bars, backfill=FrameBackfill(raw))
    drive(ing, ReplayFeed(live, Faults(outages=[Outage(down, 6, overlap=5)])), check=True)
    same(ing.frame(), bars)
    ev = ing.store.events()
    assert ev["kind"].tolist().count("connected") == 2 and "disconnected" in set(ev["kind"])
    assert ing.store.counts()["conflicts"] == 0


def test_a_lost_outage_is_backfilled():
    raw, bars = market()
    down = t(DAYS[3], "10:00") + pd.Timedelta(seconds=30)
    ing, live = setup(raw, bars, backfill=FrameBackfill(raw))
    drive(ing, ReplayFeed(live, Faults(outages=[Outage(down, 6, resend=False)])), check=True)
    same(ing.frame(), bars)
    assert set(ing.store.holes()["status"]) == {"filled"}


def test_stale_inside_rth_only_and_back_to_fresh():
    raw, bars = market()
    ing, live = setup(raw, bars)

    def feed_until(lo, hi):
        for x in live[(live.index >= lo) & (live.index < hi)].itertuples():
            ing.on_item(Bar(x.Index, x.symbol, x.o, x.h, x.l, x.c, float(x.v), "replay", x.Index + M))

    ing.on_item(FeedEvent("connected", live.index[0], "replay"))
    night, rth = t(DAYS[3], "02:00"), t(DAYS[3], "10:00")
    feed_until(live.index[0], night)
    ing.check(night + 4 * M)                  # 4 silent minutes overnight: normal
    feed_until(night, rth)
    ing.check(rth + 2 * M)                    # 2 minutes: not yet
    ing.check(rth + 4 * M)                    # 4 minutes in RTH: stale
    ing.check(rth + 5 * M)                    # still stale: no second event
    feed_until(rth, rth + 5 * M)
    ing.check(rth + 5 * M + pd.Timedelta(seconds=10))
    ev = ing.store.events()
    got = ev.loc[ev["kind"].isin(["stale", "fresh"]), ["kind", "at"]]
    assert got["kind"].tolist() == ["stale", "fresh"] and got["at"].tolist() == [rth + 4 * M, rth + 5 * M + pd.Timedelta(seconds=10)]
    assert "since" in ev.loc[ev["kind"] == "stale", "detail"].iloc[0]


def test_stale_reasons():
    raw, bars = market()
    ing, live = setup(raw, bars)
    upto = t(DAYS[3], "10:00")
    drive(ing, ReplayFeed(live[live.index < upto]))
    assert ing.stale(upto + pd.Timedelta(seconds=30)) is None
    assert "since" in ing.stale(upto + 3 * M)
    ing.on_item(FeedEvent("disconnected", upto + 3 * M, "replay"))
    assert ing.stale(upto + 3 * M) == "feed disconnected"
    assert ing.stale(t(DAYS[3], "03:00")) is None  # overnight


# --- the store ------------------------------------------------------------------------------------------------------------


def test_the_store_survives_a_restart(tmp_path):
    raw, bars = market()
    hist = bars[bars["trading_day"] < DAYS[3]]
    seed = raw[qd.trading_day(raw.index) == DAYS[2]]
    live = raw[qd.trading_day(raw.index) == DAYS[3]]
    path = tmp_path / "shadow.sqlite"
    ing = Ingestor(Store(path), hist, seed)
    drive(ing, ReplayFeed(live[live.index < t(DAYS[3], "10:00")]))
    ing.store.commit()
    again = Ingestor(Store(path), hist, seed)
    drive(again, ReplayFeed(live[live.index >= t(DAYS[3], "10:00") - 5 * M]))  # resumes with a 5-minute overlap
    same(again.frame(), bars[bars["trading_day"] <= DAYS[3]])


def test_session_minutes_follow_the_exchange_halt():
    assert len(session_minutes(pd.Timestamp("2026-03-04"))) == 1380
    half = session_minutes(pd.Timestamp("2026-11-27"))  # stock-market half day, halts 12:15 CT
    assert half[-1] == pd.Timestamp("2026-11-27 12:14", tz=CT)
