import numpy as np
import pandas as pd

from quant import setups as qs

CT = "America/Chicago"


def frame(bars, start="2026-03-03 09:00", **cols):
    """5-minute bars (o, h, l, c) from `start` CT, one trading day, with the columns the setup finders read."""
    idx = pd.date_range(start, periods=len(bars), freq="5min", tz=CT).tz_convert("UTC")
    f = pd.DataFrame(bars, columns=["o", "h", "l", "c"], index=idx)
    f["pc"] = f["c"].shift()
    f["avail"] = f.index + pd.Timedelta(minutes=5)
    f["atr"], f["segment"], f["trading_day"] = 2.0, 0, pd.Timestamp("2026-03-03")
    f["rth"], f["degraded_day"] = True, False
    f["decision_mod"] = [(t.hour * 60 + t.minute + 5) % 1440 for t in idx.tz_convert(CT)]
    for k in ("pdh", "pdl", "onh", "onl", "ema", "ema_slope", "ema_prev", "vwap"):
        f[k] = cols.get(k, np.nan)
    return f


def signals(f, cfg):
    return qs.find_signals(f, cfg)


def at(s, hhmm):
    return s[s["decision"] == pd.Timestamp(f"2026-03-03 {hhmm}", tz=CT).tz_convert("UTC")]


# --- A. liquidity sweep reversal -------------------------------------------------------------------------------------


def test_sweep_long_when_a_bar_trades_a_tick_below_and_closes_back_above(cfg):
    f = frame([(101, 102, 100.5, 101), (101, 101.5, 99.75, 100.5), (100.5, 101, 100.25, 100.75)], pdl=100.0)
    s = signals(f, cfg)
    assert len(s) == 1
    r = s.iloc[0]
    assert (r.setup, r.side, r.level, r.level_price, r.depth_ticks, r.bars_to_reclaim) == ("sweep", 1, "pdl", 100.0, 1.0, 1)
    assert r.decision == pd.Timestamp("2026-03-03 09:10", tz=CT).tz_convert("UTC")  # the sweep bar's close: it opened 09:05


def test_a_poke_of_less_than_a_tick_is_not_a_sweep(cfg):
    f = frame([(101, 102, 100.5, 101), (101, 101.5, 100.0, 100.5)], pdl=100.0)  # low exactly at the level
    assert signals(f, cfg).empty


def test_reclaim_within_three_bars_counts_the_sweep_bar_as_the_first(cfg):
    base = [(101, 102, 100.5, 101), (100.5, 100.6, 99.5, 99.8)]  # sweep bar closes below
    ok = frame(base + [(99.8, 100.2, 99.7, 99.9), (99.9, 100.8, 99.9, 100.4)], pdl=100.0)  # reclaims on the 3rd bar
    s = signals(ok, cfg)
    assert len(s) == 1 and s.iloc[0].bars_to_reclaim == 3
    late = frame(base + [(99.8, 100.2, 99.7, 99.9), (99.9, 100.0, 99.6, 99.7), (99.7, 100.6, 99.7, 100.5)], pdl=100.0)  # 4th bar
    assert signals(late, cfg).empty


def test_a_bar_already_below_the_level_does_not_start_a_new_sweep(cfg):
    f = frame([(101, 102, 100.5, 101), (100.5, 100.6, 99.5, 99.8), (99.8, 99.9, 99.0, 99.2), (99.2, 99.4, 98.5, 98.8),
               (98.8, 99.0, 98.0, 98.2), (98.2, 100.5, 98.2, 100.4)], pdl=100.0)  # closes back above only on the 5th bar after the sweep
    assert signals(f, cfg).empty


def test_sweep_short_mirrors_the_long(cfg):
    f = frame([(109, 109.5, 108.5, 109), (109, 110.25, 108.8, 109.5), (109.5, 109.8, 109, 109.2)], pdh=110.0)
    s = signals(f, cfg)
    assert len(s) == 1 and (s.iloc[0].side, s.iloc[0].level) == (-1, "pdh")
    assert signals(frame([(109, 109.5, 108.5, 109), (109, 110.0, 108.8, 109.5)], pdh=110.0), cfg).empty


def test_each_level_signals_separately_and_a_missing_level_is_ignored(cfg):
    f = frame([(101, 102, 100.5, 101), (101, 101.5, 99.75, 100.5)], pdl=100.0, onl=100.0, pdh=np.nan, onh=np.nan)
    assert sorted(signals(f, cfg)["level"]) == ["onl", "pdl"]


# --- B. trend pullback -----------------------------------------------------------------------------------------------


def pullback(bar, prev_close, **kw):
    f = frame([(prev_close, prev_close + 0.5, prev_close - 0.5, prev_close), bar], ema=kw.pop("ema", 100.0), ema_prev=kw.pop("ema_prev", 100.0),
              ema_slope=kw.pop("slope", 0.5), vwap=kw.pop("vwap", 99.0))
    return signals(f, cfg=kw.pop("cfg"))


def test_pullback_long_needs_rising_ema_price_above_vwap_a_touch_and_a_close_back_above(cfg):
    s = pullback((101, 101, 99.9, 100.5), 101, cfg=cfg)
    assert len(s) == 1 and (s.iloc[0].setup, s.iloc[0].side) == ("pullback", 1)
    assert pullback((101, 101, 100.1, 100.5), 101, cfg=cfg).empty               # never touched the EMA
    assert pullback((101, 101, 99.9, 99.95), 101, cfg=cfg).empty                # closed below it
    assert pullback((101, 101, 99.9, 100.5), 101, slope=-0.1, cfg=cfg).empty    # falling EMA
    assert pullback((101, 101, 99.9, 100.5), 101, vwap=100.8, cfg=cfg).empty    # below VWAP
    assert pullback((101, 101, 99.9, 100.5), 99.8, cfg=cfg).empty               # the bar before was already under the EMA


def test_pullback_short_mirrors_the_long(cfg):
    f = frame([(99, 99.5, 98.5, 99), (99, 100.1, 99, 99.5)], ema=100.0, ema_prev=100.0, ema_slope=-0.5, vwap=101.0)
    s = signals(f, cfg)
    assert len(s) == 1 and s.iloc[0].side == -1


# --- the entry window and unusable rows ------------------------------------------------------------------------------


def test_signals_outside_the_entry_window_or_on_bad_days_are_dropped(cfg):
    pose = [(101, 102, 100.5, 101), (101, 101.5, 99.75, 100.5)]
    assert not signals(frame(pose, start="2026-03-03 13:45", pdl=100.0), cfg).empty   # closes 13:55: fills at 13:55
    assert signals(frame(pose, start="2026-03-03 13:50", pdl=100.0), cfg).empty       # closes 14:00: too late
    assert not signals(frame(pose, start="2026-03-03 08:20", pdl=100.0), cfg).empty   # closes 08:30: fills at 08:30, allowed
    assert signals(frame(pose, start="2026-03-03 08:15", pdl=100.0), cfg).empty       # closes 08:25: would fill before the session
    bad = frame(pose, pdl=100.0)
    bad["degraded_day"] = True
    assert signals(bad, cfg).empty
    no_atr = frame(pose, pdl=100.0)
    no_atr["atr"] = np.nan
    assert signals(no_atr, cfg).empty
