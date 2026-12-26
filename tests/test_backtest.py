"""Hand-worked trades. Costs from config/baseline.yaml: tick 0.25, 1 tick slippage, target must be passed by 1 tick,
commission 0.5 pt, stop 1.5 ATR, target 2R, 60-minute hold."""

import pandas as pd
import pytest

from quant import backtest as bt
from quant import data as qd

CT = "America/Chicago"
START = pd.Timestamp("2026-03-03 09:00", tz=CT)


def tape(rows, skip=()):
    """rows: one (o, h, l, c) per minute from 09:00 CT. `skip` drops those minutes (no trades, so no bar)."""
    idx = pd.date_range(START, periods=len(rows), freq="1min").tz_convert("UTC")
    df = pd.DataFrame(rows, columns=["o", "h", "l", "c"], index=idx)
    df = df.drop(df.index[list(skip)])
    df["trading_day"] = qd.trading_day(df.index)
    return bt.Tape.from_bars(df)


def flat(n, lo=100.5, hi=101.5):
    return [(101.0, hi, lo, 101.0)] * n


ENTRY = (100.0, 100.5, 99.75, 100.25)  # opens 100 -> long entry 100.25 with a tick of slippage


def run(rows, side=1, atr=2.0, cfg=None, **kw):
    return bt.simulate(tape(rows, kw.pop("skip", ())), 0, side, atr, cfg, **kw)


def test_long_target_fills_at_the_target_only_when_passed_by_a_tick(cfg):
    # entry 100.25, stop 97.25 (3.0 = 1.5 x 2.0), risk 3.0, target 106.25 -> must trade to 106.50
    r = run([ENTRY] + flat(5) + [(101, 106.5, 101, 106)], cfg=cfg)
    assert (r["entry"], r["stop"], r["target"], r["risk"]) == (100.25, 97.25, 106.25, 3.0)
    assert r["reason"] == "target" and r["exit"] == 106.25 and r["minutes_held"] == 6
    assert r["gross_pts"] == 6.0 and r["pnl_pts"] == 5.5  # 0.5 point commission
    touched = run([ENTRY] + flat(5) + [(101, 106.25, 101, 106)] + flat(70), cfg=cfg)
    assert touched["reason"] == "timeout"  # trading AT the target is not enough


def test_long_stop_fills_a_tick_worse_than_the_stop(cfg):
    r = run([ENTRY] + flat(2) + [(100, 100.5, 97.25, 98)], cfg=cfg)
    assert r["reason"] == "stop" and r["exit"] == 97.0 and r["gross_pts"] == -3.25 and r["pnl_pts"] == -3.75


def test_a_gap_through_the_stop_fills_at_the_open_not_the_stop(cfg):
    r = run([ENTRY] + flat(2) + [(96.0, 96.5, 95.5, 96)], cfg=cfg)
    assert r["exit"] == 95.75 and r["gross_pts"] == -4.5  # open 96.0 minus a tick, worse than the stop's 97.0


def test_a_bar_touching_both_stop_and_target_is_a_loss_and_flagged(cfg):
    r = run([ENTRY] + flat(2) + [(101, 106.5, 97.0, 100)], cfg=cfg)
    assert r["reason"] == "stop" and r["both_touched"] and r["exit"] == 97.0


def test_the_entry_bar_itself_can_stop_the_trade_out(cfg):
    r = run([(100.0, 100.5, 97.0, 98.0)] + flat(5), cfg=cfg)
    assert r["reason"] == "stop" and r["minutes_held"] == 0
    assert r["free_ns"] == r["exit_time"] + bt.NS_MIN  # the next entry can fill one minute later


def test_time_exit_is_a_market_order_at_the_first_bar_at_or_after_60_minutes(cfg):
    r = run([ENTRY] + flat(80), cfg=cfg)
    assert r["reason"] == "timeout" and r["minutes_held"] == 60 and r["exit"] == 100.75 and r["gross_pts"] == 0.5
    assert r["free_ns"] == r["exit_time"]  # filled at the open, so the minute is free at once
    late = run([ENTRY] + flat(80), cfg=cfg, skip=[60])  # no bar at +60: the next one is used
    assert late["minutes_held"] == 61


def test_stop_is_rounded_outward_to_the_tick(cfg):
    r = run([ENTRY] + flat(5), atr=2.1, cfg=cfg)  # raw stop 100.25 - 3.15 = 97.10 -> 97.00
    assert (r["stop"], r["risk"], r["target"]) == (97.0, 3.25, 106.75)
    s = run([(100, 100.5, 99.5, 100)] + flat(5), side=-1, atr=2.1, cfg=cfg)  # short: entry 99.75, raw stop 102.90 -> 103.00
    assert (s["entry"], s["stop"], s["risk"], s["target"]) == (99.75, 103.0, 3.25, 93.25)


def test_short_trades_mirror_the_long_ones(cfg):
    win = run([(100, 100.5, 99.5, 100)] + flat(3) + [(99, 99, 93.5, 94)], side=-1, cfg=cfg)
    assert (win["entry"], win["target"], win["reason"], win["exit"], win["gross_pts"]) == (99.75, 93.75, "target", 93.75, 6.0)
    loss = run([(100, 100.5, 99.5, 100)] + flat(3) + [(100, 102.75, 100, 102)], side=-1, cfg=cfg)
    assert loss["reason"] == "stop" and loss["exit"] == 103.0 and loss["gross_pts"] == -3.25


def test_a_trade_that_runs_out_of_bars_is_closed_flat_at_the_last_close(cfg):
    r = run([ENTRY] + flat(5), cfg=cfg)
    assert r["reason"] == "eod" and r["exit"] == 101.0 - 0.25


def test_doubled_slippage_moves_entry_and_stop_exits(cfg):
    r = run([ENTRY] + flat(2) + [(100, 100.5, 96.0, 97)], cfg=cfg, slip_mult=2.0)
    assert r["entry"] == 100.5 and r["stop"] == 97.5  # stop re-derived from the worse fill
    assert r["exit"] == 97.0  # stop 97.5 minus 2 ticks


def test_the_decision_must_land_on_an_existing_bar_of_the_same_trading_day(cfg):
    t = tape([ENTRY] + flat(5), skip=[3])
    first = int(START.tz_convert("UTC").value)
    day = int(qd.trading_day(pd.DatetimeIndex([START.tz_convert("UTC")]))[0].value)
    assert t.lookup(first, day) == 0
    assert t.lookup(first + 3 * bt.NS_MIN, day) == -1  # minute 3 had no trades
    assert t.lookup(first, day + 1) == -1


# --- selection: one position at a time and the risk limits -----------------------------------------------------------


def outcomes(rows):
    """rows: (minute offset from 09:00 CT, hold minutes, risk, net points). Same trading day."""
    out = []
    for off, hold, risk, pnl in rows:
        t = START + pd.Timedelta(minutes=off)
        out.append({"entry_time": t.tz_convert("UTC"), "trading_day": pd.Timestamp("2026-03-03"), "risk": risk, "pnl_pts": pnl,
                    "free_ns": int((t + pd.Timedelta(minutes=hold)).tz_convert("UTC").value)})
    return pd.DataFrame(out)


def test_sizing_follows_the_risk_formula_and_wide_stops_are_skipped(cfg):
    sel = bt.select_trades(outcomes([(0, 1, 3.0, 1.0), (10, 1, 15.0, 1.0), (20, 1, 10.0, 1.0), (30, 1, 14.0, 1.0)]), cfg)
    assert sel["contracts"].tolist() == [2, 0, 1, 1]  # floor(75/((risk+1)*5)), capped at 2; a 15-point stop gives 0
    assert sel["skip"].tolist() == ["", "too_wide", "", ""]  # a skipped trade does not count toward the daily three
    assert sel["pnl_usd"].tolist() == [10.0, 0.0, 5.0, 5.0]


def test_one_position_at_a_time(cfg):
    sel = bt.select_trades(outcomes([(0, 30, 10.0, 1.0), (10, 5, 10.0, 1.0), (30, 5, 10.0, 1.0)]), cfg)
    assert sel["skip"].tolist() == ["", "busy", ""]  # the third enters exactly when the first is free


def test_three_trades_a_day(cfg):
    sel = bt.select_trades(outcomes([(i * 10, 1, 10.0, 1.0) for i in range(4)]), cfg)
    assert sel["skip"].tolist() == ["", "", "", "max_trades"]


def test_daily_loss_limit_stops_the_day_after_it_is_reached(cfg):
    # risk 10 -> 1 contract; -25 pts = -$125 each: the second trade reaches -$250 (limit -$225)
    sel = bt.select_trades(outcomes([(0, 1, 10.0, -25.0), (10, 1, 10.0, -25.0), (20, 1, 10.0, 1.0)]), cfg)
    assert sel["skip"].tolist() == ["", "", "daily_loss"]


def test_news_blackout_blocks_entries_inside_the_window(cfg):
    o = outcomes([(0, 1, 10.0, 1.0), (60, 1, 10.0, 1.0)])
    start = int((START + pd.Timedelta(minutes=50)).tz_convert("UTC").value)
    sel = bt.select_trades(o, cfg, [(start, start + 20 * bt.NS_MIN)])
    assert sel["skip"].tolist() == ["", "news"]


def with_events(cfg, tmp_path, body):
    import copy
    f = tmp_path / "events.yaml"
    f.write_text(body)
    c = copy.deepcopy(cfg)
    c.news.events_file = str(f)
    return c


def test_an_empty_events_file_means_no_blackouts(cfg, tmp_path):
    assert bt.load_blackouts(with_events(cfg, tmp_path, "events: []\n")) == []


def test_blackout_runs_from_15_minutes_before_to_30_after_in_chicago_time_in_both_seasons(cfg, tmp_path):
    c = with_events(cfg, tmp_path, "events:\n  - {date: 2026-01-28, time: '13:00', name: winter}\n  - {date: 2026-07-29, time: '13:00', name: summer}\n")
    (w0, w1), (s0, s1) = bt.load_blackouts(c)
    ts = lambda x: pd.Timestamp(x, tz="UTC").value
    assert (w0, w1) == (ts("2026-01-28 18:45"), ts("2026-01-28 19:30"))  # 13:00 CST is 19:00 UTC
    assert (s0, s1) == (ts("2026-07-29 17:45"), ts("2026-07-29 18:30"))  # 13:00 CDT is 18:00 UTC


def test_the_real_calendar_is_loaded_and_only_midday_events_can_reach_the_entry_window(cfg):
    blackouts = bt.load_blackouts(cfg)
    assert len(blackouts) > 250
    in_window = [b for b in blackouts if any(
        cfg.session.entry_from_min <= (pd.Timestamp(t, tz="UTC").tz_convert(CT).hour * 60 + pd.Timestamp(t, tz="UTC").tz_convert(CT).minute) < cfg.session.entry_until_min
        for t in (b[0], b[1]))]
    assert 0 < len(in_window) < len(blackouts)  # the FOMC decisions (13:00 CT); CPI and jobs (07:30 CT) end before the session opens


# --- explicit stop price, target price and the minimum reward/risk ---------------------------------------------------------------


def test_a_stop_price_sets_the_risk_and_the_2r_target_follows_it(cfg):
    r = run([ENTRY] + flat(3), cfg=cfg, stop_price=99.0)  # entry 100.25: risk 1.25, target 102.75
    assert (r["stop"], r["risk"], r["target"]) == (99.0, 1.25, 102.75)
    wrong_side = run([ENTRY] + flat(3), cfg=cfg, stop_price=101.0)
    assert wrong_side is None  # a stop above a long entry is not a trade


def test_a_target_price_is_used_as_given_and_min_rr_skips_a_poor_reward(cfg):
    ok = run([ENTRY] + flat(3) + [(101, 104.0, 101, 103)], cfg=cfg, target_price=103.75, min_rr=1.5)  # risk 3.0, reward 3.5 >= 4.5? no: 1.17R
    assert ok is None                                                    # 3.5 / 3.0 = 1.17R is under 1.5R: skipped
    good = run([ENTRY] + flat(3) + [(101, 108.0, 101, 107)], cfg=cfg, target_price=105.25, min_rr=1.5)  # reward 5.0 = 1.67R
    assert good["target"] == 105.25 and good["reason"] == "target" and good["exit"] == 105.25
    assert run([ENTRY] + flat(3), cfg=cfg, target_price=100.0) is None  # a target below a long entry is never a trade


def test_sequential_takes_one_position_at_a_time_and_nothing_else(cfg):
    sel = bt.sequential(outcomes([(0, 30, 10.0, 1.0), (10, 5, 10.0, 1.0), (30, 5, 10.0, 1.0), (40, 1, 10.0, 1.0), (50, 1, 10.0, 1.0), (60, 1, 10.0, 1.0)]))
    assert sel["taken"].tolist() == [True, False, True, True, True, True]  # the second overlaps the first; there is no cap of three a day here
