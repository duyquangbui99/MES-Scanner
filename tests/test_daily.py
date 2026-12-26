import numpy as np
import pandas as pd

from quant import daily as qd2
from quant import data as qd
from tests.test_features import CT, sessions

DAYS = [d for d in pd.date_range("2026-03-02", "2026-04-17") if d.weekday() < 5]


def flat_days(on, rth, close, days=DAYS, roll_at=None):
    """Whole trading days at three constant prices: the overnight, the 8:30-15:00 session, and 15:00 on."""
    parts = []
    for i, day in enumerate(days):
        bars = sessions([day], minutes=1380)
        mod = (bars.index.tz_convert(CT).hour * 60 + bars.index.tz_convert(CT).minute).to_numpy()
        px = np.where((mod >= 510) & (mod < 900), rth[i], np.where((mod >= 900) & (mod < 1020), close[i], on[i])).astype(float)
        bars[["o", "h", "l", "c"]] = np.column_stack([px, px, px, px])
        bars["segment"] = 0 if roll_at is None or i < roll_at else 1
        parts.append(bars)
    return pd.concat(parts)


def test_daily_table_is_hand_worked(cfg):
    on, rth, close = [100, 102, 100, 105, 104, 103, 106, 108, 107, 109], [101, 103, 103, 107, 105, 104, 107, 107, 108, 110], [102, 101, 104, 106, 103, 105, 108, 106, 109, 111]
    d = qd2.daily_table(flat_days(on, rth, close, DAYS[:10]), cfg)
    r = d.loc[DAYS[2]]
    assert (r.o830, r.c15, r.on_open) == (103, 104, 100)
    assert r.rth_pts == 1
    assert np.isclose(r.gap, (103 - 101) / 103)            # 8:30 open against yesterday's 15:00 price (101)
    assert np.isclose(r.on_ret, (103 - 100) / 103)         # 8:30 open against the 5 PM open (100)
    assert r.on_pts == 107 - 104                            # today's 15:00 price to tomorrow's 8:30 open
    assert np.isclose(r.prev_rth_ret, (close[1] - rth[1]) / rth[1])
    assert np.isnan(d.loc[DAYS[9], "on_pts"])               # no next day yet


def test_a_roll_day_has_no_gap_and_no_overnight_across_contracts(cfg):
    on = rth = close = [100.0 + i for i in range(10)]
    d = qd2.daily_table(flat_days(on, rth, close, DAYS[:10], roll_at=5), cfg)
    assert np.isnan(d.loc[DAYS[5], "gap"]) and np.isnan(d.loc[DAYS[4], "on_pts"])  # the new contract's first day, and the day before it
    assert not np.isnan(d.loc[DAYS[5], "on_ret"]) and not np.isnan(d.loc[DAYS[6], "gap"])


def test_features_known_at_830_never_depend_on_later_days(cfg):
    bars = sessions(DAYS[:14], seed=9)
    full = qd2.daily_table(bars, cfg)
    cut = bars[bars["trading_day"] <= DAYS[9]]
    part = qd2.daily_table(cut, cfg)
    changed = bars.copy()
    later = changed["trading_day"] > DAYS[9]
    changed.loc[later, ["o", "h", "l", "c"]] += 500.0  # rewrite the future
    other = qd2.daily_table(changed, cfg)
    cols = qd2.RTH_FEATURES + ["rth_pts"]
    pd.testing.assert_frame_equal(full.loc[:DAYS[9], cols], part[cols], check_exact=True)
    pd.testing.assert_frame_equal(full.loc[:DAYS[9], cols], other.loc[:DAYS[9], cols], check_exact=True)


class Recorder:
    seen = []

    def fit(self, X, y):
        Recorder.seen.append(len(y))
        self.mean = float(np.mean(y))
        return self

    def predict(self, X):
        return np.full(len(X), self.mean)


def test_walk_forward_trains_only_on_outcomes_known_before_each_test_year():
    days = pd.bdate_range("2019-06-03", "2023-06-30")
    t = pd.DataFrame({"f": np.arange(len(days), dtype=float), "ret": 0.001, "pts": 1.0}, index=days)
    t["resolved"] = days + pd.Timedelta(days=3)  # an outcome that arrives three days later: the end of December spills into January
    t.attrs["features"] = ["f"]
    Recorder.seen = []
    p = qd2.walk_forward(t, Recorder, "ridge", first_test_year=2022)
    expected = [int((t["resolved"] < pd.Timestamp(f"{y}-01-01")).sum()) for y in (2022, 2023)]
    assert Recorder.seen == expected
    assert expected[0] < int((t.index < pd.Timestamp("2022-01-01")).sum())    # the unresolved last days were purged
    assert p.index.min() == pd.Timestamp("2022-01-03") and p.index.max() == days[-1]


def test_a_random_target_has_no_information_coefficient():
    from scipy.stats import spearmanr
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    rng = np.random.default_rng(1)
    days = pd.bdate_range("2019-06-03", "2025-12-31")
    t = pd.DataFrame(rng.normal(size=(len(days), 5)), index=days, columns=list("abcde"))
    t["ret"], t["pts"] = rng.normal(0, 0.01, len(days)), rng.normal(0, 40, len(days))
    t["resolved"] = days
    t.attrs["features"] = list("abcde")
    p = qd2.walk_forward(t, lambda: make_pipeline(StandardScaler(), Ridge(alpha=10)), "ridge", 2022)
    assert abs(spearmanr(p, t.loc[p.index, "ret"]).statistic) < 0.08
