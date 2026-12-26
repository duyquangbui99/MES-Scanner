import numpy as np
import pandas as pd

from quant import events as ev
from tests.test_setups import frame


def f5(bars, **cols):
    f = frame(bars, **cols)
    f["open_mod"] = f["decision_mod"] - 5
    f["range"] = (f["h"] - f["l"]).replace(0, np.nan)
    for k in ("gap", "prev_rth_close", "rel_vol", "ema34", "ema_slope3", "vwap_sd", "or_high", "or_low"):
        f[k] = cols.get(k, np.nan)
    return f


def test_opening_gap_fires_once_at_9_05_for_a_gap_of_point_three_percent_or_more(cfg):
    bars = [(600, 601, 599, 600.5), (600.5, 601, 600, 600.7), (600.7, 601, 600.2, 600.8)]
    up = ev.opening_gap(f5(bars, gap=1.9, prev_rth_close=600.0), cfg)    # 1.9 / 600 = 0.317%
    assert len(up) == 1 and up.iloc[0].side == 1 and up.iloc[0].decision == pd.Timestamp("2026-03-03 09:05", tz="America/Chicago").tz_convert("UTC")
    assert ev.opening_gap(f5(bars, gap=-2.0, prev_rth_close=600.0), cfg).iloc[0].side == -1
    assert ev.opening_gap(f5(bars, gap=1.7, prev_rth_close=600.0), cfg).empty    # 0.283%: too small
    assert ev.opening_gap(f5(bars, gap=np.nan, prev_rth_close=np.nan), cfg).empty  # a roll day has no gap


def test_thrust_bar_needs_range_volume_and_a_close_near_the_extreme(cfg):
    quiet = (100.0, 100.5, 99.5, 100.0)
    big_up = (100.0, 106.0, 100.0, 105.5)                    # range 6 against a 2.0 ATR, closes in the top 8%
    assert len(ev.thrust_bar(f5([quiet, big_up], rel_vol=2.5), cfg)) == 1
    assert ev.thrust_bar(f5([quiet, big_up], rel_vol=1.5), cfg).empty                      # volume only 1.5x
    assert ev.thrust_bar(f5([quiet, (100.0, 103.5, 100.0, 103.3)], rel_vol=2.5), cfg).empty  # range 3.5 < 4
    assert ev.thrust_bar(f5([quiet, (100.0, 106.0, 100.0, 103.0)], rel_vol=2.5), cfg).empty  # closes mid-range
    s = ev.thrust_bar(f5([quiet, (106.0, 106.0, 100.0, 100.4)], rel_vol=2.5), cfg)
    assert len(s) == 1 and s.iloc[0].side == -1


def test_the_atr_used_is_the_one_before_the_bar(cfg):
    f = f5([(100.0, 100.5, 99.5, 100.0), (100.0, 106.0, 100.0, 105.5)], rel_vol=2.5)
    f["atr"] = [2.0, 40.0]  # the thrust bar's own ATR is inflated by its range; the event must use the earlier 2.0
    assert len(ev.thrust_bar(f, cfg)) == 1


def test_detect_returns_every_event_in_time_order_with_its_name(cfg):
    f = f5([(101, 102, 100.5, 101), (101, 101.5, 99.75, 100.5), (100.5, 101, 100.25, 100.75)], pdl=100.0)
    d = ev.detect(f, cfg)
    assert list(d.columns) == ["side", "decision", "trading_day", "segment", "atr", "event"] and (d["event"] == "sweep_reversal").all()
    assert d["decision"].is_monotonic_increasing and set(ev.EVENTS) >= set(d["event"])
    assert len(ev.EVENTS) == 8
