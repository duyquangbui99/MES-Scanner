"""D1: the feed contract and the Replay feed's injected faults (offline; nothing here connects to a real source)."""

import asyncio
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from live.feeds import Bar, Faults, FeedEvent, Outage, ReplayFeed, Stall, frame, problems
from tests.test_features import sessions

M = pd.Timedelta(minutes=1)
DAY = pd.Timestamp("2026-03-04")


def bars(n=30):
    return sessions([DAY], seed=11).iloc[:n]


def run(feed, probe=None):
    """Every item the feed yields; `probe(feed, item)` runs after each one (to read the status as a consumer would)."""
    async def go():
        out = []
        async for x in feed.stream():
            out.append(x)
            if probe:
                probe(feed, x)
        return out
    return asyncio.run(go())


def only_bars(items):
    return [x for x in items if isinstance(x, Bar)]


def times(items):
    return [b.t for b in only_bars(items)]


def test_a_clean_replay_returns_the_stored_bars_exactly_each_when_it_finishes():
    src = bars()
    feed = ReplayFeed(src)
    items = run(feed)
    assert isinstance(items[0], FeedEvent) and items[0].kind == "connected"
    got = frame(only_bars(items))
    pd.testing.assert_frame_equal(got[["o", "h", "l", "c", "v", "contract"]], src[["o", "h", "l", "c", "v", "contract"]], check_freq=False)
    assert (got["received"] == got.index + M).all() and (got["source"] == "replay").all()
    assert all(problems(b) == [] for b in only_bars(items))
    s = feed.status
    assert s.connected and s.bars == len(src) and s.reconnects == 0 and s.last_bar == src.index[-1]
    assert s.lag(feed.now) == pd.Timedelta(0)


def test_latency_delays_every_bar():
    items = run(ReplayFeed(bars(5), latency=pd.Timedelta(seconds=2)))
    assert all(b.received == b.t + M + pd.Timedelta(seconds=2) for b in only_bars(items))


def test_duplicate_and_conflicting_copies():
    src = bars()
    t1, t2 = src.index[5], src.index[9]
    items = only_bars(run(ReplayFeed(src, Faults(duplicate={t1}, conflict={t2: {"c": 9999.0, "h": 9999.0}}))))
    assert len(items) == len(src) + 2
    a, b = [x for x in items if x.t == t1]
    assert a == b
    first, second = [x for x in items if x.t == t2]
    assert first.c == src.loc[t2, "c"] and second.c == 9999.0 and second.o == first.o


def test_a_dropped_bar_never_arrives_and_a_late_one_arrives_out_of_order():
    src = bars()
    gone, late = src.index[4], src.index[10]
    items = only_bars(run(ReplayFeed(src, Faults(drop={gone}, delay={late: 150}))))
    ts = [b.t for b in items]
    assert gone not in ts and len(ts) == len(src) - 1
    i = ts.index(late)
    assert ts[i - 1] == src.index[12] and ts[i + 1] == src.index[13]  # arrives 2.5 minutes late: after the bars of 10:11 and 10:12
    assert items[i].received == late + M + pd.Timedelta(seconds=150)


def test_an_outage_with_resend_delivers_everything_once_after_reconnect():
    src = bars()
    down = src.index[10] + M + pd.Timedelta(seconds=30)  # after bar 10 arrives
    feed = ReplayFeed(src, Faults(outages=[Outage(down, 5)]))
    seen = []
    items = run(feed, lambda f, x: seen.append((x, f.status.connected)))
    kinds = [(x.kind, x.at) for x in items if isinstance(x, FeedEvent)]
    assert kinds[1:] == [("disconnected", down), ("connected", down + 5 * M)]
    assert sorted(times(items)) == list(src.index) and len(times(items)) == len(src)
    assert not any(isinstance(x, Bar) and x.received < down + 5 * M and x.t + M > down for x in items)  # nothing while down
    resent = [b for b in only_bars(items) if b.received == down + 5 * M]
    assert [b.t for b in resent] == list(src.index[11:16])
    assert feed.status.reconnects == 1 and feed.status.connected


def test_an_outage_without_resend_loses_the_bars_and_overlap_repeats_recent_ones():
    src = bars()
    down = src.index[10] + M + pd.Timedelta(seconds=30)
    lost = times(run(ReplayFeed(src, Faults(outages=[Outage(down, 5, resend=False)]))))
    assert set(src.index) - set(lost) == set(src.index[11:16])
    over = only_bars(run(ReplayFeed(src, Faults(outages=[Outage(down, 5, resend=False, overlap=3)]))))
    again = [b.t for b in over if b.received == down + 5 * M]
    assert again == list(src.index[8:11])  # the last 3 minutes before the drop, sent again
    assert len(over) == len(src) - 5 + 3


def test_a_stall_stays_connected_goes_silent_then_catches_up():
    src = bars()
    start = src.index[10] + M + pd.Timedelta(seconds=30)
    feed = ReplayFeed(src, Faults(stalls=[Stall(start, 4)]))
    lags = []
    items = run(feed, lambda f, x: lags.append((x, f.status.connected, f.status.lag(start + 4 * M - pd.Timedelta(seconds=1)))))
    arrivals = [b.received for b in only_bars(items)]
    assert not any(start <= a < start + 4 * M for a in arrivals)
    burst = [b.t for b in only_bars(items) if b.received == start + 4 * M]
    assert burst == list(src.index[11:15]) and len(only_bars(items)) == len(src)
    before = [lag for x, conn, lag in lags if isinstance(x, Bar) and x.t == src.index[10]][0]
    assert before > pd.Timedelta(minutes=4) and all(conn for _, conn, _ in lags)  # just before the burst: connected, yet 4.5 minutes behind


def test_a_parent_symbol_replay_delivers_every_contract_and_faults_hit_the_minute():
    src = bars(10)
    back = src.assign(contract="MESM6", v=1.0, o=src.o + 50, h=src.h + 50, l=src.l + 50, c=src.c + 50)
    raw = pd.concat([src, back]).sort_index(kind="stable").rename(columns={"contract": "symbol"})
    items = only_bars(run(ReplayFeed(raw, Faults(drop={src.index[3]}))))
    assert {b.contract for b in items} == {"MESH6", "MESM6"} and len(items) == 18
    assert src.index[3] not in [b.t for b in items]


def test_the_virtual_clock_and_real_time_pacing():
    feed = ReplayFeed(bars(4), speed=6000)  # a minute every 0.01 s
    t0 = time.perf_counter()
    run(feed)
    assert time.perf_counter() - t0 >= 0.025 and feed.now == bars(4).index[-1] + M


def good(**kw):
    t = pd.Timestamp("2026-03-04 15:30", tz="UTC")
    base = dict(t=t, contract="MESH6", o=6000.0, h=6001.0, l=5999.0, c=6000.5, v=10.0, source="x", received=t + M)
    return Bar(**{**base, **kw})


@pytest.mark.parametrize("kw, why", [
    ({}, None),
    ({"received": pd.Timestamp("2026-03-04 15:30:59", tz="UTC")}, "bar not finished when received"),
    ({"t": pd.Timestamp("2026-03-04 15:30:20", tz="UTC"), "received": pd.Timestamp("2026-03-04 15:32", tz="UTC")}, "time not on the minute"),
    ({"t": pd.Timestamp("2026-03-04 09:30", tz="America/Chicago"), "received": pd.Timestamp("2026-03-04 15:32", tz="UTC")}, "time not UTC"),
    ({"t": pd.Timestamp("2026-03-04 15:30"), "received": pd.Timestamp("2026-03-04 15:32")}, "time not UTC"),
    ({"contract": "MESH6-MESM6"}, "not an outright MES contract"),
    ({"contract": "ESH6"}, "not an outright MES contract"),
    ({"h": 5999.5}, "high and low do not contain open and close"),
    ({"c": float("nan")}, "price missing or not positive"),
    ({"o": 0.0}, "price missing or not positive"),
    ({"v": -1.0}, "volume missing, negative or fractional"),
    ({"v": 2.5}, "volume missing, negative or fractional"),
])
def test_the_validator_names_every_problem(kw, why):
    got = problems(good(**kw))
    assert got == ([] if why is None else [why])


# --- research only, kept apart from the pre-registration -----------------------------------------------------------------------

LIVE = Path(__file__).resolve().parents[1] / "live"


def live_source():
    return {p: p.read_text() for p in LIVE.rglob("*.py")}


def test_the_live_code_has_no_order_path_and_no_trade_instructions():
    brokers = re.compile(r"^\s*(from|import)\s+(ib_insync|ibapi|ib_async|alpaca|tradovate|ccxt|rithmic|tda|schwab|oanda|ninjatrader)\b", re.M)
    orders = re.compile(r"\b(place_order|submit_order|send_order|create_order|order_send)\b")
    words = re.compile(r"\b(BUY|SELL)\b")
    for p, text in live_source().items():
        assert not brokers.search(text) and not orders.search(text) and not words.search(text), p


def test_the_live_code_never_touches_the_pre_registered_data_models_or_log():
    banned = re.compile(r"data/raw|\"raw\"|data/holdout|experiments|log_experiment|models/vol_v2|load_holdout")
    for p, text in live_source().items():
        assert not banned.search(text), p
