import numpy as np
import pandas as pd

from quant import user_rules as ur
from tests.test_setups import frame, at


def f5(bars, **cols):
    f = frame(bars, **cols)
    for k in ("vwap_sd", "ema34", "ema_slope3"):
        if k not in f or f[k].isna().all():
            f[k] = cols.get(k, np.nan)
    return f


def sigs(rule, f, cfg):
    return rule(f, cfg)


# 1. sweep ----------------------------------------------------------------------------------------------------------------------------


def test_sweep_stop_is_a_tick_beyond_the_sweep_extreme(cfg):
    f = f5([(101, 102, 100.5, 101), (101, 101.5, 99.75, 100.5), (100.5, 101, 100.25, 100.75)], pdl=100.0)
    s = ur.sweep_reversal(f, cfg)
    assert len(s) == 1 and (s.iloc[0].side, s.iloc[0].stop_price, s.iloc[0].target_r) == (1, 99.5, 2.0)  # sweep low 99.75 minus a tick
    late = f5([(101, 102, 100.5, 101), (100.5, 100.6, 99.5, 99.8), (99.8, 100.2, 99.6, 99.9), (99.9, 100.8, 99.7, 100.4)], pdl=100.0)
    r = ur.sweep_reversal(late, cfg).iloc[0]
    assert r.stop_price == 99.25 and r.bars_to_reclaim == 1 and r.decision == pd.Timestamp("2026-03-03 09:20", tz="America/Chicago").tz_convert("UTC")  # lowest low 99.5 of the three, minus a tick


def test_sweep_short_and_a_close_at_the_level_does_not_reclaim(cfg):
    s = ur.sweep_reversal(f5([(109, 109.5, 108.5, 109), (109, 110.25, 108.8, 109.5), (109.5, 109.8, 109, 109.2)], pdh=110.0), cfg).iloc[0]
    assert s.side == -1 and s.stop_price == 110.5                      # sweep high 110.25 plus a tick
    assert ur.sweep_reversal(f5([(101, 102, 100.5, 101), (101, 101.5, 99.75, 100.0)], pdl=100.0), cfg).empty  # closes AT the level: not back above


def test_sweep_levels_signalling_together_make_one_trade(cfg):
    f = f5([(101, 102, 100.5, 101), (101, 101.5, 99.75, 100.5)], pdl=100.0, onl=100.0)
    assert len(ur.sweep_reversal(f, cfg)) == 1


# 2. EMA 34 trend pullback ------------------------------------------------------------------------------------------------------------


def pullback(bar, cfg, **kw):
    base = dict(ema34=100.0, ema_slope3=0.5, vwap=99.0)
    base.update(kw)
    return ur.ema34_trend_pullback(f5([(101, 101.5, 100.5, 101), bar], **base), cfg)


def test_ema_pullback_needs_every_condition(cfg):
    s = pullback((101, 101, 99.9, 100.5), cfg)
    assert len(s) == 1 and (s.iloc[0].side, s.iloc[0].stop_atr, s.iloc[0].target_r) == (1, 1.5, 2.0)
    assert pullback((101, 101, 100.1, 100.5), cfg).empty                   # never touched the 5m EMA
    assert pullback((101, 101, 99.9, 99.9), cfg).empty                     # closed below the EMA
    assert pullback((101, 101, 99.9, 100.5), cfg, ema_slope3=-0.1).empty    # 15m EMA not above its value 3 candles ago
    assert pullback((101, 101, 99.9, 100.5), cfg, vwap=100.8).empty         # close below VWAP


def test_ema_pullback_short_mirrors(cfg):
    f = f5([(99, 99.5, 98.5, 99), (99, 100.1, 99, 99.5)], ema34=100.0, ema_slope3=-0.5, vwap=101.0)
    s = ur.ema34_trend_pullback(f, cfg)
    assert len(s) == 1 and s.iloc[0].side == -1


# 3. VWAP mean reversion --------------------------------------------------------------------------------------------------------------


def vw(bars, **kw):
    cols = dict(vwap=100.0, vwap_sd=1.0)
    cols.update(kw)
    return ur.vwap_reversion(f5(bars, **cols), kw.pop("cfg", None))


def test_vwap_reversion_bands_and_target(cfg):
    f = f5([(99, 99.5, 98.6, 98.9), (98.9, 99.0, 97.8, 98.4)], vwap=100.0, vwap_sd=1.0)  # lower band 98.0: pierced by the wick, closed back inside
    s = ur.vwap_reversion(f, cfg)
    assert len(s) == 1 and (s.iloc[0].side, s.iloc[0].target_price, s.iloc[0].min_rr, s.iloc[0].stop_atr) == (1, 100.0, 1.5, 1.5)
    prev_out = f5([(98.5, 98.6, 97.0, 97.5), (97.6, 98.7, 97.6, 98.2)], vwap=100.0, vwap_sd=1.0)  # previous close outside, this one closes back in
    assert len(ur.vwap_reversion(prev_out, cfg)) == 1
    assert ur.vwap_reversion(f5([(99, 99.5, 98.6, 98.9), (98.9, 99.0, 97.8, 97.9)], vwap=100.0, vwap_sd=1.0), cfg).empty  # closed still outside
    assert ur.vwap_reversion(f5([(99, 99.5, 98.6, 98.9), (98.9, 99.0, 98.5, 98.7)], vwap=100.0, vwap_sd=1.0), cfg).empty  # never reached the band
    assert ur.vwap_reversion(f5([(99, 99.5, 98.6, 98.9), (98.9, 99.0, 97.8, 98.4)], vwap=100.0, vwap_sd=0.0), cfg).empty  # no band yet


def test_vwap_reversion_short_mirrors(cfg):
    s = ur.vwap_reversion(f5([(101, 101.4, 100.6, 101.1), (101.1, 102.2, 101.0, 101.6)], vwap=100.0, vwap_sd=1.0), cfg)
    assert len(s) == 1 and (s.iloc[0].side, s.iloc[0].target_price) == (-1, 100.0)


# 4. FVG ----------------------------------------------------------------------------------------------------------------------------


def fvg(bars, cfg):
    return ur.fvg_retest(f5(bars), cfg)


UP = [(99.5, 100.0, 99.0, 99.8), (99.9, 100.4, 99.8, 100.3), (100.6, 101.0, 100.5, 100.9)]  # candle 1 high 100.0, candle 3 low 100.5: a 2-tick gap [100.0, 100.5]


def test_fvg_long_retest_signals_with_the_stop_below_the_gap(cfg):
    s = fvg(UP + [(100.8, 100.9, 100.4, 100.7)], cfg)  # retraces to 100.4 (inside the gap) and closes 100.7, above its top
    assert len(s) == 1 and (s.iloc[0].side, s.iloc[0].stop_price, s.iloc[0].target_r) == (1, 99.75, 2.0)  # a tick under the gap's bottom (100.0)
    two_step = fvg(UP + [(100.8, 100.85, 100.3, 100.4), (100.4, 100.9, 100.4, 100.8)], cfg)  # dips in and closes inside the gap, then closes above
    assert len(two_step) == 1 and two_step.iloc[0].decision == pd.Timestamp("2026-03-03 09:25", tz="America/Chicago").tz_convert("UTC")


QUIET = (100.9, 101.0, 100.6, 100.95)  # a candle that stays above the gap and forms no gap of its own


def test_fvg_needs_two_ticks_a_retrace_and_stays_valid(cfg):
    small = [(99.5, 100.0, 99.0, 99.8), (99.9, 100.4, 99.8, 100.3), (100.4, 101.0, 100.25, 100.9)]  # gap of one tick
    assert fvg(small + [(100.8, 100.9, 100.2, 100.7)], cfg).empty
    assert fvg(UP + [(100.8, 101.2, 100.7, 101.0)], cfg).empty                       # never came back into the gap
    assert fvg(UP + [(100.4, 100.45, 99.6, 99.8), (99.9, 100.9, 99.8, 100.8)], cfg).empty  # closed below the gap's bottom: voided
    retrace = (100.8, 100.9, 100.4, 100.7)
    assert len(fvg(UP + [QUIET] * 11 + [retrace], cfg)) == 1   # the 12th candle after the gap: inside the window
    assert fvg(UP + [QUIET] * 12 + [retrace], cfg).empty      # the 13th: too late


def test_fvg_one_trade_per_gap_and_the_bearish_mirror(cfg):
    again = fvg(UP + [(100.8, 100.9, 100.4, 100.7), (100.7, 100.8, 100.4, 100.75)], cfg)
    assert len(again) == 1
    down = [(100.5, 101.0, 100.0, 100.2), (100.1, 100.2, 99.6, 99.7), (99.4, 99.5, 98.9, 99.0)]  # candle 1 low 100.0, candle 3 high 99.5: gap [99.5, 100.0]
    s = fvg(down + [(99.3, 99.8, 99.2, 99.3)], cfg)  # high 99.8 reaches into the gap; closes 99.3, below its bottom (99.5)
    assert len(s) == 1 and (s.iloc[0].side, s.iloc[0].stop_price) == (-1, 100.25)


# 5. previous-day break and retest --------------------------------------------------------------------------------------------------------


def pdr(bars, cfg, **kw):
    return ur.pd_breakout_retest(f5(bars, pdh=kw.get("pdh", 100.0), pdl=kw.get("pdl", np.nan)), cfg)


def test_pd_retest_signals_on_the_retest_candle_within_six_candles(cfg):
    base = [(99.0, 99.6, 98.9, 99.5), (99.6, 100.6, 99.5, 100.5)]            # the second candle closes above 100
    s = pdr(base + [(100.5, 100.6, 99.9, 100.3)], cfg)                        # low 99.9 trades back through 100, closes above
    assert len(s) == 1 and (s.iloc[0].side, s.iloc[0].stop_atr, s.iloc[0].target_r) == (1, 1.5, 2.0)
    quiet = (100.6, 101.0, 100.4, 100.8)                                       # stays above the level
    retest = (100.8, 100.9, 99.9, 100.3)
    assert len(pdr(base + [quiet] * 5 + [retest], cfg)) == 1                  # the 6th candle after the break: inside the window
    assert pdr(base + [quiet] * 6 + [retest], cfg).empty                      # the 7th: too late
    assert pdr(base + [(100.5, 100.6, 99.8, 99.9)], cfg).empty                # the retest candle closes back below the level


def test_pd_retest_short_mirrors_at_the_previous_low(cfg):
    s = pdr([(101.0, 101.1, 100.4, 100.5), (100.4, 100.5, 99.4, 99.5), (99.5, 100.1, 99.4, 99.7)], cfg, pdh=np.nan, pdl=100.0)
    assert len(s) == 1 and s.iloc[0].side == -1
