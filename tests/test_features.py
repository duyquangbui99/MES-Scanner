import numpy as np
import pandas as pd

from quant import data as qd
from quant import features as qf

CT = "America/Chicago"
DAYS = [d for d in pd.date_range("2026-03-02", "2026-03-13") if d.weekday() < 5]  # spans the daylight-saving change


def sessions(days=DAYS, seed=3, roll_at=None, minutes=1380):
    """Random-walk 1-minute bars for whole CME trading days (17:00 CT the evening before to 16:00 CT)."""
    rng = np.random.default_rng(seed)
    parts, price = [], 6000.0
    for i, day in enumerate(days):
        start = (day - pd.Timedelta(days=1)).replace(hour=17).tz_localize(CT)
        idx = pd.date_range(start, periods=minutes, freq="1min").tz_convert("UTC")
        if roll_at is not None and i == roll_at:
            price += 55.0  # the new contract trades at a different price
        c = price + np.cumsum(rng.normal(0, 0.6, minutes)).round(2)
        o = np.concatenate([[price], c[:-1]])
        price = c[-1]
        parts.append(pd.DataFrame({"o": o, "h": np.maximum(o, c) + 0.25, "l": np.minimum(o, c) - 0.25, "c": c,
                                   "v": rng.integers(1, 50, minutes).astype(float), "contract": "MESH6",
                                   "segment": 0 if roll_at is None or i < roll_at else 1, "trading_day": day, "degraded": False}, index=idx))
    out = pd.concat(parts)
    out.index.name = "t"
    return out


def test_wilder_atr_of_a_constant_range_and_its_warmup(cfg):
    idx = pd.date_range("2026-03-03 09:00", periods=40, freq="5min", tz=CT).tz_convert("UTC")
    f = pd.DataFrame({"h": 101.0, "l": 99.0, "c": 100.0, "segment": 0}, index=idx)  # true range 2.0 every bar
    atr = qf.wilder_atr(f, 14)
    assert atr.iloc[:13].isna().all() and atr.iloc[13:].eq(2.0).all()


def test_wilder_atr_restarts_at_a_roll(cfg):
    idx = pd.date_range("2026-03-03 09:00", periods=40, freq="5min", tz=CT).tz_convert("UTC")
    f = pd.DataFrame({"h": 101.0, "l": 99.0, "c": 100.0, "segment": [0] * 20 + [1] * 20}, index=idx)
    f.loc[f.index[20:], ["h", "l", "c"]] += 60.0  # the new contract is 60 points higher: not a 60-point bar
    atr = qf.wilder_atr(f, 14)
    assert atr.iloc[19] == 2.0 and np.isnan(atr.iloc[20]) and atr.iloc[33] == 2.0


def test_day_levels_use_the_previous_rth_session_and_blank_after_a_roll():
    bars = sessions(DAYS[:4], roll_at=3)
    mod = qf.minute_of_day(bars.index)
    bars.loc[(bars.trading_day == DAYS[1]) & (mod == 10 * 60), "h"] = 7000.0  # the second day's RTH high
    bars.loc[(bars.trading_day == DAYS[2]) & (mod == 3 * 60), "h"] = 6900.0   # 3 AM, overnight
    lv = qf.day_levels(bars)
    assert lv.loc[DAYS[2], "pdh"] == 7000.0 and lv.loc[DAYS[2], "onh"] >= 6900.0
    assert np.isnan(lv.loc[DAYS[0], "pdh"])      # no previous day at all
    assert np.isnan(lv.loc[DAYS[3], "pdh"]) and np.isnan(lv.loc[DAYS[3], "pdl"])  # first day of the new contract
    assert lv.loc[DAYS[3], "onh"] > 0            # its overnight range is its own, so it is kept


def test_overnight_range_covers_5pm_to_830am_and_not_the_session_itself():
    bars = sessions(DAYS[:2])
    mod = qf.minute_of_day(bars.index)
    on, rth = (mod < 510) | (mod >= 1020), (mod >= 510) & (mod < 900)
    day = bars[bars.trading_day == DAYS[1]]
    d_on = on[(bars.trading_day == DAYS[1]).to_numpy()]
    lv = qf.day_levels(bars)
    assert lv.loc[DAYS[1], "onh"] == day[d_on]["h"].max() and lv.loc[DAYS[1], "onl"] == day[d_on]["l"].min()


def test_session_vwap_is_cumulative_since_the_5pm_open(cfg):
    idx = pd.date_range("2026-03-02 17:00", periods=10, freq="1min", tz=CT).tz_convert("UTC")
    px = np.arange(10) + 100.0
    bars = pd.DataFrame({"o": px, "h": px + 1, "l": px - 1, "c": px, "v": np.arange(1, 11) * 1.0, "contract": "MESH6", "segment": 0,
                         "trading_day": pd.Timestamp("2026-03-03"), "degraded": False}, index=idx)
    f = qd.resample(bars, 5)
    vwap = qf.session_vwap(bars, f)
    tp, v = px, np.arange(1, 11)  # (h + l + c) / 3 == c here
    assert np.isclose(vwap[0], (tp[:5] * v[:5]).sum() / v[:5].sum()) and np.isclose(vwap[1], (tp * v).sum() / v.sum())


def test_features_never_use_the_future(cfg):
    """Cutting the data at 11:00 CT must leave every earlier row exactly as it was."""
    bars = sessions(DAYS[:6], roll_at=4)
    cut = pd.Timestamp(f"{DAYS[5].date()} 11:00", tz=CT).tz_convert("UTC")
    full = qf.build_features(bars, cfg)
    part = qf.build_features(bars[bars.index < cut], cfg)
    cols = ["o", "h", "l", "c", "pc", "atr", "vwap", "vwap_sd", "ema", "ema_slope", "ema_slope3", "ema_prev", "pdh", "pdl", "onh", "onl", "rth", "decision_mod"]
    seen = full[full["avail"] <= cut]
    assert len(seen) == len(part) > 400
    pd.testing.assert_frame_equal(seen[cols], part[cols], check_exact=True)
    assert full["ema"].notna().sum() > 0 and full["atr"].notna().sum() > 0


def test_the_15m_ema_is_only_used_after_that_bar_has_closed(cfg):
    bars = sessions(DAYS[:6])
    f = qf.build_features(bars, cfg)
    htf = qd.resample(bars, 15)
    ema = htf["c"].groupby(htf["segment"]).transform(lambda s: s.ewm(span=34, adjust=False).mean())
    row = f[f["avail"] == pd.Timestamp(f"{DAYS[5].date()} 10:35", tz=CT).tz_convert("UTC")]
    last_closed = htf[htf["avail"] <= row["avail"].iloc[0]].index[-1]  # the 10:15 bar, which closed at 10:30; not the 10:30 one
    assert last_closed == pd.Timestamp(f"{DAYS[5].date()} 10:15", tz=CT).tz_convert("UTC")
    assert np.isclose(row["ema"].iloc[0], ema.loc[last_closed])
