from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quant import volmodel as vm
from tests.test_features import sessions

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ROOT / "config" / "news_events.yaml"


def days(n=40, start="2026-01-05"):
    return [d for d in pd.date_range(start, periods=n * 2) if d.weekday() < 5][:n]


@pytest.fixture(scope="module")
def synth():
    d = days()
    return sessions(d, seed=5), d


def test_every_feature_is_known_at_forecast_time(synth, cfg):
    """Cutting the data at 11:00 CT must leave every feature of every earlier forecast row unchanged (the targets look ahead by design)."""
    bars, d = synth
    cut = pd.Timestamp(f"{d[35].date()} 11:00", tz="America/Chicago").tz_convert("UTC")
    full = vm.build_vol_frame(bars, cfg, EVENTS)
    part = vm.build_vol_frame(bars[bars.index < cut], cfg, EVENTS)
    cols = sorted(set(vm.BASE_FEATURES + [f"x_slot_{h}" for h in vm.HORIZONS]))
    a = full[full["avail"] <= cut - pd.Timedelta(minutes=60)].set_index("avail")[cols]
    b = part[part["avail"] <= cut - pd.Timedelta(minutes=60)].set_index("avail")[cols]
    assert len(a) == len(b) > 500
    pd.testing.assert_frame_equal(a, b.loc[a.index], check_exact=False, atol=1e-9)


def test_the_slot_history_uses_only_earlier_sessions(synth, cfg):
    bars, d = synth
    fr = vm.build_vol_frame(bars, cfg, EVENTS)
    slot = fr[fr["decision_mod"] == 600].set_index("trading_day")
    k = slot.index[15]
    earlier = slot.loc[slot.index < k, "range_30"].tail(20)
    assert np.isclose(slot.loc[k, "x_slot_30"], np.log(earlier.mean()))


def test_session_ranges_skip_a_half_day():
    d = [pd.Timestamp(x) for x in ("2026-11-24", "2026-11-25", "2026-11-27", "2026-11-30")]
    bars = sessions(d, seed=2)
    mod = (bars.index.tz_convert("America/Chicago").hour * 60 + bars.index.tz_convert("America/Chicago").minute).to_numpy()
    bars = bars[~((bars["trading_day"] == d[2]).to_numpy() & (mod >= 735) & (mod < 1020))]  # nothing after the 12:15 halt
    r = vm.session_ranges(bars)
    mod = (bars.index.tz_convert("America/Chicago").hour * 60 + bars.index.tz_convert("America/Chicago").minute).to_numpy()
    rth = bars[(mod >= 510) & (mod < 900)]
    full_range = lambda day: rth[rth["trading_day"] == day]["h"].max() - rth[rth["trading_day"] == day]["l"].min()
    assert np.isclose(r.loc[d[3], "day_prev"], full_range(d[1]))  # the Monday after looks back past the half day
    assert np.isclose(r.loc[d[2], "day_prev"], full_range(d[1]))


def test_macro_calendar_flags_come_from_the_published_dates():
    m = vm.macro_days(EVENTS)
    assert pd.Timestamp("2024-09-18") in m["fomc"] and pd.Timestamp("2025-11-20") in m["nfp"] and pd.Timestamp("2025-10-24") in m["cpi"]


def test_walk_forward_trains_only_on_earlier_years_and_scores_every_model_on_the_same_rows(monkeypatch):
    seen = []

    class Spy(vm.Linear):
        def fit(self, X, y, Xv=None, yv=None):
            seen.append((X["year"].max(), Xv["year"].max()))
            return super().fit(X, y)

    rng = np.random.default_rng(0)
    n = 6000
    dates = pd.to_datetime("2020-01-01") + pd.to_timedelta(rng.integers(0, 4 * 365, n), unit="D")
    fr = pd.DataFrame({"trading_day": dates, "avail": dates, "decision_mod": 600, "time_bucket": 3, "vol_bucket": 1, "year": dates.year})
    for c in set(vm.HAR(30) + vm.features_for(30)):
        fr[c] = rng.normal(size=n)
    fr["y_30"] = fr["log_atr"] + rng.normal(0, 0.1, n)
    fr["range_30"] = np.exp(fr["y_30"])
    monkeypatch.setattr(vm, "model_set", lambda h: {"spy": Spy(["log_atr"])})
    res = vm.walk_forward(fr, 30, [2022, 2023])
    assert seen == [(2021, 2021), (2022, 2022)]                     # the calibration slice is the end of the training years, never the test year
    assert set(res["year"]) == {2022, 2023}
    s = vm.scores(res, 30, "spy")
    assert 0.7 < s["coverage_80"] < 0.9 and s["calibration_slope"] == pytest.approx(1, abs=0.05)
