import json

import pandas as pd
import pytest

from quant import data as qd

CT = "America/Chicago"
# Mon 2 Mar .. Fri 13 Mar 2026: the span holds the daylight-saving change (Sun 8 Mar)
DAYS = [d for d in pd.date_range("2026-03-02", "2026-03-13") if d.weekday() < 5]


def session(symbol: str, day: pd.Timestamp, price: float, vol: float = 10, minutes: int = 120, skip: set[int] | None = None) -> pd.DataFrame:
    """`minutes` 1-minute bars of one trading day, starting 5 PM Chicago the evening before."""
    start = (day - pd.Timedelta(days=1)).replace(hour=17).tz_localize(CT)
    idx = pd.date_range(start, periods=minutes, freq="1min").tz_convert("UTC")
    df = pd.DataFrame({"instrument_id": 1, "symbol": symbol, "o": price, "h": price + 0.25, "l": price - 0.25, "c": price, "v": vol}, index=idx)
    df.index.name = "t"
    return df.drop(df.index[sorted(skip or [])])


def raw(volumes: dict[tuple[str, int], float], basis=lambda i: 10 + i, days=DAYS) -> pd.DataFrame:
    """MESH6 trades 6000+i, MESM6 trades MESH6 + basis(i); volumes maps (symbol, day index) to a per-bar volume."""
    parts = []
    for i, day in enumerate(days):
        for sym, price in (("MESH6", 6000 + i), ("MESM6", 6000 + i + basis(i))):
            if (sym, i) in volumes:
                parts.append(session(sym, day, price, volumes[(sym, i)]))
    return pd.concat(parts).sort_index(kind="stable")


# --- contracts and trading day ---------------------------------------------------------------------------------------


def test_contract_codes_order_by_expiry_across_the_decade_digit():
    codes = ["MESZ9", "MESH0", "MESM0", "MESU0", "MESZ0", "MESH1", "MESZ8", "MESH8"]
    assert sorted(codes, key=qd.expiry_key) == ["MESZ9", "MESH0", "MESM0", "MESU0", "MESZ0", "MESH1", "MESH8", "MESZ8"]
    assert qd.expiry_key("MNQM6") < qd.expiry_key("MNQU6")


def test_the_decade_of_a_contract_digit_comes_from_where_the_data_starts():
    es = ["ESZ9", "ESH0", "ESZ0", "ESH1", "ESM9"]  # data starting in 2010: 0 is 2010 and 9 is 2019
    assert sorted(es, key=lambda c: qd.expiry_key(c, 2010)) == ["ESH0", "ESZ0", "ESH1", "ESM9", "ESZ9"]
    assert qd.expiry_key("ESZ0", 2010) < qd.expiry_key("ESH1", 2010) < qd.expiry_key("ESM9", 2010)
    assert qd.expiry_key("MESZ0") > qd.expiry_key("MESZ9")  # the MES data starts in 2019: 0 is 2020


def test_calendar_spreads_are_not_outrights():
    s = pd.Series(["MESZ6", "MESH6-MESM6", "MESM7", "MNQZ6", "MESH6-MESH7"])
    assert qd.is_outright(s, "MES").tolist() == [True, False, True, False, False]


@pytest.mark.parametrize("utc, day", [
    ("2026-01-11 23:00", "2026-01-12"),  # Sunday 17:00 CST opens Monday's trading day
    ("2026-01-12 21:59", "2026-01-12"),  # 15:59 CST, the same day
    ("2026-01-12 22:00", "2026-01-12"),  # 16:00 CST, the maintenance break: still that day
    ("2026-01-12 23:00", "2026-01-13"),  # 17:00 CST opens the next one
    ("2026-07-12 22:00", "2026-07-13"),  # Sunday 17:00 CDT: an hour earlier in UTC
    ("2026-07-13 21:59", "2026-07-13"),
    ("2026-03-08 22:00", "2026-03-09"),  # first open after the spring change (17:00 CDT)
    ("2026-11-01 23:00", "2026-11-02"),  # first open after the fall change (17:00 CST)
])
def test_trading_day_follows_the_chicago_clock_through_daylight_saving(utc, day):
    got = qd.trading_day(pd.DatetimeIndex([pd.Timestamp(utc, tz="UTC")]))
    assert got[0] == pd.Timestamp(day)


# --- rollover --------------------------------------------------------------------------------------------------------


def test_front_month_comes_from_the_previous_days_volume_and_never_goes_back():
    # B overtakes A on day 2 (index), A overtakes again on day 3; days are 0..4
    vols = {("MESH6", 0): 100, ("MESH6", 1): 100, ("MESH6", 2): 100, ("MESH6", 3): 500, ("MESH6", 4): 500,
            ("MESM6", 0): 10, ("MESM6", 1): 10, ("MESM6", 2): 300, ("MESM6", 3): 10, ("MESM6", 4): 10}
    df = raw(vols, days=DAYS[:5])
    df["trading_day"] = qd.trading_day(df.index)
    chosen, skipped = qd.front_months(df)
    assert not skipped
    # day 0 has no previous day; days 1 and 2 follow A (volume on 0 and 1); day 3 follows B (volume on day 2); day 4 stays on B
    assert chosen.tolist() == ["MESH6", "MESH6", "MESM6", "MESM6"]
    assert chosen.index[0] == DAYS[1]


def test_roll_gap_is_the_price_difference_at_the_last_minute_both_contracts_traded():
    vols = {(s, i): (100 if (s == "MESH6") == (i < 3) else 10) for s in ("MESH6", "MESM6") for i in range(5)}
    bars, rolls, info = qd.continuous(raw(vols, days=DAYS[:5]), "MES")
    assert len(rolls) == 1
    r = rolls.iloc[0]
    # volume swings to MESM6 on day 3, so it is the contract from day 4 (the choice always lags a day)
    assert (r.old, r.new, r.roll_day) == ("MESH6", "MESM6", DAYS[4])
    assert r.gap == 10 + 3  # the basis on day 3, the last day both traded before the roll; day 4's would be 14
    assert r.last_common == (DAYS[3] - pd.Timedelta(days=1)).replace(hour=17).tz_localize(CT).tz_convert("UTC") + pd.Timedelta(minutes=119)


def test_continuous_keeps_raw_prices_and_a_segment_per_contract():
    vols = {(s, i): (100 if (s == "MESH6") == (i < 3) else 10) for s in ("MESH6", "MESM6") for i in range(5)}
    bars, rolls, info = qd.continuous(raw(vols, days=DAYS[:5]), "MES", roll="volume")
    assert bars["segment"].tolist() == sorted(bars["segment"].tolist())  # in time order
    for seg, contract in ((0, "MESH6"), (1, "MESM6")):
        part = bars[bars["segment"] == seg]
        assert set(part["contract"]) == {contract}
    assert bars[bars["trading_day"] == DAYS[3]]["c"].iloc[0] == 6003  # still MESH6, raw
    assert bars[bars["trading_day"] == DAYS[4]]["c"].iloc[0] == 6000 + 4 + 10 + 4  # the new contract's own price, not adjusted
    assert DAYS[0] not in set(bars["trading_day"])  # the first day has no previous volume to choose from
    assert "symbol" not in bars and info["other_contract_bars_dropped"] > 0


def test_spreads_are_dropped_and_counted():
    vols = {(s, i): 100 for s in ("MESH6",) for i in range(3)}
    df = raw(vols, days=DAYS[:3])
    spread = session("MESH6-MESM6", DAYS[1], -12.0, 5)
    bars, _, info = qd.continuous(pd.concat([df, spread]).sort_index(kind="stable"), "MES")
    assert info["spread_bars_dropped"] == len(spread)
    assert not qd.bad_prices(bars).any()


# --- resampling ------------------------------------------------------------------------------------------------------


def one_segment(n: int = 30, start="2026-01-12 23:00") -> pd.DataFrame:
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=n, freq="1min", name="t")
    c = pd.Series(range(n), index=idx, dtype=float) + 100
    return pd.DataFrame({"o": c, "h": c + 1, "l": c - 1, "c": c + 0.5, "v": 1.0, "contract": "MESH6", "segment": 0,
                         "trading_day": qd.trading_day(idx)})


def test_resample_builds_ohlcv_and_marks_when_each_bar_closes():
    bars = one_segment(30)
    five = qd.resample(bars, 5)
    first = five.iloc[0]
    assert (first.o, first.h, first.l, first.c, first.v, first.n) == (100, 105, 99, 104.5, 5, 5)
    assert five.index[0] == pd.Timestamp("2026-01-12 23:00", tz="UTC")
    assert five["avail"].iloc[0] == pd.Timestamp("2026-01-12 23:05", tz="UTC")
    assert len(five) == 6


def test_resample_buckets_line_up_with_the_chicago_clock_in_both_seasons():
    for start in ("2026-01-12 23:00", "2026-07-13 22:00"):  # 5 PM Chicago in winter and in summer
        hourly = qd.resample(one_segment(90, start), 60)
        assert hourly.index[0].tz_convert(CT).minute == 0 and hourly.index[0].tz_convert(CT).hour == 17


def test_resample_never_joins_bars_across_a_roll():
    bars = one_segment(10)
    bars.loc[bars.index[5:], ["segment", "contract"]] = [1, "MESM6"]
    out = qd.resample(bars, 10)  # one bucket by the clock, two by segment
    assert out["segment"].tolist() == [0, 1] and out["n"].tolist() == [5, 5]


def test_resample_rejects_timeframes_that_would_not_line_up():
    with pytest.raises(ValueError):
        qd.resample(one_segment(10), 7)


# --- quality ---------------------------------------------------------------------------------------------------------


def clean_bars(skip: set[int] | None = None) -> pd.DataFrame:
    parts = [session("MESH6", d, 6000, 10, 120, skip if i == 1 else None) for i, d in enumerate(DAYS)]
    bars, _, _ = qd.continuous(pd.concat(parts).sort_index(kind="stable"), "MES", roll="volume")
    return qd.flag_degraded(bars, [])


def test_quality_finds_a_hole_inside_a_day_and_ignores_the_break_between_days():
    bars = clean_bars(skip=set(range(40, 60)))  # 20 minutes missing in the second day
    q = qd.quality(bars)
    assert q["gaps_over_limit"] == 1
    assert q["largest_gaps"][0]["minutes_missing"] == 20
    assert q["duplicate_times"] == 0 and q["bad_prices"] == 0


def test_the_old_3_15_pm_halt_is_counted_apart_from_real_gaps():
    # 15:14 CT is minute 1214 of the session after 17:00, so the day below needs a long session; build it directly
    idx = pd.date_range("2026-03-03 07:00", "2026-03-03 15:14", freq="1min", tz=CT).append(pd.date_range("2026-03-03 15:30", "2026-03-03 15:59", freq="1min", tz=CT))
    idx = idx.tz_convert("UTC").rename("t")
    frame = pd.DataFrame({"o": 1.0, "h": 1.0, "l": 1.0, "c": 1.0, "v": 1.0, "contract": "MESH6", "segment": 0, "trading_day": qd.trading_day(idx), "degraded": False}, index=idx)
    q = qd.quality(frame)
    assert q["scheduled_halt_gaps"] == 1 and q["gaps_over_limit"] == 0
    other = frame.drop(frame.index[100:130])  # 30 minutes missing in the morning is not a halt
    assert qd.quality(other)["gaps_over_limit"] == 1


def test_quality_accepts_a_few_quiet_minutes_and_a_clean_daylight_saving_week():
    q = qd.quality(clean_bars(skip={10, 11, 12}))  # 3 missing minutes: no trades, not an error
    assert q["gaps_over_limit"] == 0
    assert q["days_opening_after_17_15_ct"] == []  # every day opens at 5 PM Chicago, before and after 8 Mar
    assert q["days"] == len(DAYS) - 1


def test_degraded_days_are_flagged_by_utc_date_and_nothing_is_dropped():
    bars = clean_bars()
    flagged = qd.flag_degraded(bars, ["2026-03-04"])
    assert flagged["degraded"].sum() == (bars.index.strftime("%Y-%m-%d") == "2026-03-04").sum() > 0
    assert len(flagged) == len(bars)


# --- holdout and files -----------------------------------------------------------------------------------------------


def test_holdout_is_the_last_months_by_trading_day():
    idx = pd.date_range("2026-01-01", "2026-12-24", freq="D", tz="UTC", name="t")
    bars = pd.DataFrame({"c": 1.0, "trading_day": idx.tz_localize(None)}, index=idx)
    dev, hold, cutoff = qd.split_holdout(bars, months=6)
    assert cutoff == pd.Timestamp("2026-06-24")
    assert dev["trading_day"].max() == cutoff and hold["trading_day"].min() == pd.Timestamp("2026-06-25")
    assert len(dev) + len(hold) == len(bars)


def test_build_clean_writes_dev_and_holdout_apart_and_the_holdout_needs_a_deliberate_call(tmp_path):
    weeks = list(pd.date_range("2026-01-05", periods=14, freq="7D"))  # Mondays, 5 Jan .. 6 Apr
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    vols = {(s, i): (100 if (s == "MESH6") == (i < 3) else 10) for s in ("MESH6", "MESM6") for i in range(len(weeks))}
    df = pd.concat([raw(vols, days=weeks), session("MESH6-MESM6", weeks[2], -10.0)]).sort_index(kind="stable")
    df.to_parquet(raw_dir / "MES_2026.parquet")
    report = qd.build_clean(raw_dir, tmp_path, "MES", holdout_months=1, degraded_days=["2026-03-04"])
    assert report["spread_bars_dropped"] > 0 and report["rolls"]["count"] == 1
    assert report["holdout"]["last_development_day"] == "2026-03-06"
    assert json.loads((tmp_path / "clean" / "MES_report.json").read_text())["root"] == "MES"

    dev, rolls = qd.load_clean(tmp_path / "clean", "MES")
    assert len(rolls) == 1 and dev["trading_day"].max() == pd.Timestamp("2026-03-02")
    with pytest.raises(PermissionError):
        qd.load_holdout(tmp_path / "holdout", "MES", final_evaluation=False)
    hold = qd.load_holdout(tmp_path / "holdout", "MES", final_evaluation=True)
    assert hold["trading_day"].min() == pd.Timestamp("2026-03-09") and hold["trading_day"].max() == pd.Timestamp("2026-04-06")


# --- the calendar roll rule (audit finding 5) -------------------------------------------------------------------------------------


def test_roll_day_is_the_thursday_eight_days_before_the_third_friday():
    assert [qd.roll_day(c).date().isoformat() for c in ("MESM9", "MESZ9", "MESH6", "MESM6")] == ["2019-06-13", "2019-12-12", "2026-03-12", "2026-06-11"]
    assert qd.roll_day("ESU0", 2010).date().isoformat() == "2010-09-09" and qd.roll_day("ESU0", 2010).day_name() == "Thursday"


def test_calendar_roll_switches_the_session_after_the_roll_date_whatever_the_volume():
    vols = {(s, i): (100 if s == "MESH6" else 10) for s in ("MESH6", "MESM6") for i in range(len(DAYS))}  # volume never moves
    bars, rolls, info = qd.continuous(raw(vols), "MES", roll="calendar")      # MESH6's roll date: Thursday 12 March 2026
    by_day = bars.groupby("trading_day")["contract"].first()
    assert by_day[pd.Timestamp("2026-03-12")] == "MESH6" and by_day[pd.Timestamp("2026-03-13")] == "MESM6"
    assert len(rolls) == 1 and rolls.iloc[0].roll_day == pd.Timestamp("2026-03-13") and info["roll_rule"] == "calendar"
    assert DAYS[0] in set(bars["trading_day"])                               # no previous-day volume needed: the first day is kept
    assert not info["days_off_the_rule"]
