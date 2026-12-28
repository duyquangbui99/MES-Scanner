"""Pre-registration v3 safeguards (audit findings A1-A7)."""

import numpy as np
import pandas as pd
import pytest

from quant import fresh as fr
from quant import prereg as pr
from quant import volmodel as vm
from tests.test_features import sessions

CT = "America/Chicago"
DAYS = [pd.Timestamp(d) for d in ("2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31")]


def mod(bars):
    loc = bars.index.tz_convert(CT)
    return (loc.hour * 60 + loc.minute).to_numpy()


def test_a1_the_first_hour_of_the_next_session_is_not_a_session():
    bars = sessions(DAYS, seed=1)
    bars = bars[bars.index < pd.Timestamp("2026-12-31 00:00", tz="UTC")]  # a complete-UTC-day download: the 31st has only 17:00-18:00 CT
    t = pr.sessions_table(bars)
    assert t.loc[DAYS[3], "reason"] == "not over yet" and not t.loc[DAYS[3], "complete"]
    assert pr.completed_sessions(bars) == DAYS[:3]


def test_a1_a_session_still_running_does_not_count_until_its_rth_is_over():
    bars = sessions(DAYS[:2], seed=2)
    cut = bars[bars.index < pd.Timestamp(f"{DAYS[1].date()} 14:00", tz=CT).tz_convert("UTC")]
    assert pr.completed_sessions(cut) == DAYS[:1]
    almost = bars[bars.index < pd.Timestamp(f"{DAYS[1].date()} 14:59", tz=CT).tz_convert("UTC")]
    assert pr.completed_sessions(almost) == DAYS[:1]
    end = bars[bars.index < pd.Timestamp(f"{DAYS[1].date()} 15:00", tz=CT).tz_convert("UTC")]
    assert pr.completed_sessions(end) == DAYS[:2]  # the 14:59 bar closes RTH at 15:00 CT


def test_a2_degraded_days_do_not_count_from_the_flag_or_from_a_frozen_list():
    bars = sessions(DAYS, seed=3)
    bars.loc[bars["trading_day"] == DAYS[1], "degraded"] = True
    assert pr.completed_sessions(bars) == [DAYS[0], DAYS[2], DAYS[3]]
    assert pr.completed_sessions(bars, degraded={"2026-12-30"}) == [DAYS[0], DAYS[1], DAYS[3]]  # an explicit list overrides the flag


def test_a6_a_mid_session_outage_does_not_count():
    bars = sessions(DAYS[:2], seed=4)
    m = mod(bars)
    gap = (bars["trading_day"] == DAYS[1]).to_numpy() & (m >= 10 * 60) & (m < 11 * 60)  # an hour missing: 85% of 390 RTH minutes
    t = pr.sessions_table(bars[~gap])
    assert t.loc[DAYS[1], "reason"] == "incomplete RTH" and t.loc[DAYS[1], "coverage"] == pytest.approx(330 / 390)
    short = (bars["trading_day"] == DAYS[1]).to_numpy() & (m >= 10 * 60) & (m < 10 * 60 + 30)  # 30 minutes missing: 92%
    assert pr.sessions_table(bars[~short]).loc[DAYS[1], "complete"]


def test_a_half_day_is_complete_once_its_halt_has_passed():
    day = pd.Timestamp("2026-11-27")  # halts 12:15 CT
    bars = sessions([pd.Timestamp("2026-11-25"), day], seed=5)
    m = mod(bars)
    bars = bars[~((bars["trading_day"] == day).to_numpy() & (m >= 735) & (m < 1020))]
    t = pr.sessions_table(bars, after=pd.Timestamp("2026-11-24"))
    assert t.loc[day, "expected"] == 735 - 510 and t.loc[day, "complete"]
    assert bars.index.max() == pd.Timestamp("2026-11-27 12:14", tz=CT)  # nothing after the halt until Sunday: still complete
    early = bars[bars.index < pd.Timestamp("2026-11-27 11:00", tz=CT).tz_convert("UTC")]
    assert not pr.sessions_table(early, after=pd.Timestamp("2026-11-24")).loc[day, "complete"]


def test_the_daily_status_and_the_evaluator_count_with_the_same_function():
    bars = sessions(DAYS, seed=6)
    assert fr.fresh_sessions(bars) == pr.completed_sessions(bars)


def log(*names):
    return [{"name": n} for n in names]


def test_a3_a4_each_look_runs_once_at_its_milestone_and_nothing_after_the_decisive_one():
    reg = "prereg:v:registered"
    assert pr.allowed(log(), "v", "interim-60", 300) == (False, "not registered")
    assert pr.allowed(log(reg), "v", "interim-60", 59)[0] is False
    assert pr.allowed(log(reg), "v", "interim-60", 60) == (True, "ok")
    assert pr.allowed(log(reg, "prereg:v:interim-60"), "v", "interim-60", 200)[0] is False          # once
    assert pr.allowed(log(reg, "prereg:v:interim-60"), "v", "interim-125", 125) == (True, "ok")
    assert pr.allowed(log(reg), "v", "result", 249)[0] is False
    assert pr.allowed(log(reg), "v", "result", 250) == (True, "ok")
    done = log(reg, "prereg:v:result")
    for kind in pr.MILESTONES:
        assert pr.allowed(done, "v", kind, 1000)[0] is False                                           # nothing after the decisive run
    with pytest.raises(ValueError):
        pr.run_name("v", "forward-2")                                                                  # no free-form labels
    s = [pd.Timestamp("2027-01-04") + pd.Timedelta(days=i) for i in range(300)]
    assert pr.window(s, "interim-60") == s[:60] and pr.window(s, "result") == s[:250]


def test_a5_the_degraded_list_snapshot_is_order_independent(tmp_path):
    a = pr.degraded_snapshot(["2027-02-01", "2027-01-05"])
    assert a == pr.degraded_snapshot(["2027-01-05", "2027-02-01"]) and a["days"] == ["2027-01-05", "2027-02-01"]


def test_changed_files_are_reported(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    reg = pr.file_hashes(tmp_path, ["a.txt"])
    assert pr.changed(reg, tmp_path) == []
    (tmp_path / "a.txt").write_text("y")
    assert pr.changed(reg, tmp_path) == ["a.txt"]
    (tmp_path / "a.txt").unlink()
    assert pr.changed(reg, tmp_path) == ["a.txt"]


def test_a7_half_day_range_features_exist_live_and_equal_the_batch_value():
    days = [d for d in pd.date_range("2025-10-27", "2025-12-05") if d.weekday() < 5 and d != pd.Timestamp("2025-11-27")]
    bars = sessions(days, seed=7)
    half = pd.Timestamp("2025-11-28")  # halts 12:15 CT
    m = mod(bars)
    bars = bars[~((bars["trading_day"] == half).to_numpy() & (m >= 735) & (m < 1020))]
    full = vm.session_ranges(bars)
    live = vm.session_ranges(bars[bars.index < pd.Timestamp("2025-11-28 10:00", tz=CT).tz_convert("UTC")])  # what a live process has at 10:00
    assert live.loc[half].notna().all()
    pd.testing.assert_series_equal(live.loc[half], full.loc[half], check_exact=True)
