"""Permanent look-ahead and live-parity tests (audit findings 2 and 3).

Cutting the data at any moment must not change any feature or signal visible before that moment. Runs every time on synthetic data, and on
one real development day when the cleaned MES data is present (it never reads the holdout).
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quant import data as qd
from quant import lookahead as la
from tests.test_features import sessions

CUTS = ["17:30-prev", "07:00", "08:40", "09:10", "11:00", "14:30"]
ROOT = Path(__file__).resolve().parents[1]


def synthetic_days(n=30):
    return [d for d in pd.date_range("2026-01-05", periods=60) if d.weekday() < 5][:n]


@pytest.fixture(scope="module")
def synthetic_bars():
    days = synthetic_days()
    bars = sessions(days, seed=21, roll_at=20)  # a roll inside the sample
    return bars, days


def test_no_feature_or_signal_changes_when_later_data_is_removed(synthetic_bars, cfg):
    bars, days = synthetic_bars
    features, signals = la.check(bars, cfg, days[26], CUTS)
    assert features == {}, f"look-ahead or parity break in feature columns: {features}"
    assert signals == {}, f"past signals change when later data is removed: {signals}"


def test_day_level_values_are_hidden_until_they_exist(synthetic_bars, cfg):
    bars, days = synthetic_bars
    f5, _ = la.frames(bars, cfg)
    day = f5[f5["trading_day"] == days[26]]
    mod = day["decision_mod"]
    session = (mod - 17 * 60) % 1440
    before_830, before_900 = session < (8 * 60 + 30 - 17 * 60) % 1440, session < (9 * 60 - 17 * 60) % 1440
    assert day.loc[before_830, ["onh", "onl", "gap"]].isna().all().all()
    assert day.loc[before_900, ["or_high", "or_low", "ret_first30"]].isna().all().all()
    assert day.loc[~before_900, ["onh", "onl", "or_high", "or_low", "gap", "ret_first30"]].notna().all().all()
    assert day["prev_rth_close"].notna().all()  # yesterday's close is known all night (finding 3)


def test_previous_day_levels_skip_a_half_session(cfg):
    """2026-11-27 (the day after Thanksgiving) halts at 12:15 CT: the next day's levels come from the last FULL session before it."""
    days = [pd.Timestamp(d) for d in ("2026-11-24", "2026-11-25", "2026-11-27", "2026-11-30")]
    bars = sessions(days, seed=3)
    mod = (bars.index.tz_convert("America/Chicago").hour * 60 + bars.index.tz_convert("America/Chicago").minute).to_numpy()
    half = (bars["trading_day"] == days[2]).to_numpy() & (mod >= 735) & (mod < 1020)
    bars = bars[~half]  # no trading after the 12:15 halt
    bars.loc[(bars["trading_day"] == days[2]).to_numpy() & (mod[~half] == 600), "h"] = 99999.0  # a high only the half session has
    lv = __import__("quant.features", fromlist=["x"]).day_levels(bars)
    rth = lambda d: bars[(bars["trading_day"] == d).to_numpy() & (mod[~half] >= 510) & (mod[~half] < 900)]
    assert lv.loc[days[3], "pdh"] == rth(days[1])["h"].max() and lv.loc[days[3], "pdh"] < 99999.0


@pytest.mark.skipif(not (ROOT / "data" / "clean" / "MES_1m.parquet").exists(), reason="cleaned MES data not present")
def test_real_mes_day_is_clean(cfg):
    bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]  # development data only
    day = pd.Timestamp("2025-06-11")
    sample = bars[(bars["trading_day"] > day - pd.Timedelta(days=45)) & (bars["trading_day"] <= day + pd.Timedelta(days=1))]
    features, signals = la.check(sample, cfg, day, ["17:30-prev", "08:40", "11:00"])
    assert features == {} and signals == {}
