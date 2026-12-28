import pandas as pd

from quant import fresh as fr
from tests.test_features import sessions


def touch(d, *names):
    for n in names:
        (d / n).write_bytes(b"")


def test_coverage_missing_days_and_day_files(tmp_path):
    touch(tmp_path, "MES_2026-01-01_2026-12-25.parquet", "MES_2026-12-25_2026-12-26.parquet", "MNQ_2026-12-26_2026-12-27.parquet")
    missing = fr.missing_days(tmp_path, "MES", until=pd.Timestamp("2026-12-30"))
    assert [d.date().isoformat() for d in missing] == ["2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29"]  # MNQ's file does not count
    assert fr.day_file("MES", pd.Timestamp("2026-12-28")) == "MES_2026-12-28_2026-12-29.parquet"
    assert fr.missing_days(tmp_path, "MES", until=pd.Timestamp("2026-12-26")) == []                             # nothing before today is missing


def test_overlapping_files_are_reported(tmp_path):
    touch(tmp_path, "MES_2026-01-01_2026-12-25.parquet", "MES_2026-12-28_2026-12-29.parquet")
    assert fr.overlaps(tmp_path, "MES") == []
    touch(tmp_path, "MES_2026-12-01_2027-01-01.parquet")                                                         # a year file re-downloaded by mistake
    assert len(fr.overlaps(tmp_path, "MES")) == 2


def test_fresh_sessions_count_only_days_after_the_holdout_with_a_real_session():
    days = [pd.Timestamp(d) for d in ("2026-12-23", "2026-12-24", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31")]
    bars = sessions(days, seed=1)
    bars.loc[bars["trading_day"] == pd.Timestamp("2026-12-29"), "degraded"] = True
    got = fr.fresh_sessions(bars)
    # the 24th is holdout, the 29th degraded; the 31st's session (synthetic bars end at 16:00 CT) is over too
    assert got == [pd.Timestamp("2026-12-28"), pd.Timestamp("2026-12-30"), pd.Timestamp("2026-12-31")]


def test_milestones():
    assert fr.milestone_status(0) == {"fresh_sessions": 0, "reached": [], "next_milestone": 60, "sessions_to_next": 60}
    assert fr.milestone_status(130)["reached"] == [60, 125] and fr.milestone_status(250)["next_milestone"] is None


def test_the_exchange_calendar_lists_early_january_2027():
    days = fr.expected_sessions(pd.Timestamp("2026-12-28"), pd.Timestamp("2027-01-08"))
    assert pd.Timestamp("2027-01-01") not in days and pd.Timestamp("2026-12-31") in days and len(days) == 9
