import numpy as np
import pandas as pd
import pytest

from quant import costs as qc

T0 = pd.Timestamp("2026-03-03 15:05", tz="UTC")


def tape(rows):
    """rows: (seconds after T0, trade price, bid before, ask before)."""
    return qc.tape(pd.DataFrame({"ts_event": [T0 + pd.Timedelta(seconds=s) for s, *_ in rows], "price": [r[1] for r in rows], "size": 1,
                                 "bid_px_00": [r[2] for r in rows], "ask_px_00": [r[3] for r in rows], "sequence": range(len(rows))}))


def test_a_market_buy_pays_the_ask_and_is_compared_with_the_backtest_and_the_mid():
    tp = tape([(-2, 100.00, 99.75, 100.00), (0.2, 100.25, 100.00, 100.25), (2, 100.50, 100.25, 100.50), (6, 101.00, 100.75, 101.25)])
    e0 = qc.entry(tp, T0, +1, 0)
    # the first trade at or after T0 is the bar's open (100.25); the book before it is 100.00 x 100.25; the backtest fills at 100.50
    assert (e0["spread_ticks"], e0["extra_vs_backtest_ticks"], e0["cost_vs_mid_ticks"], e0["drift_ticks"]) == (1, -1, 0.5, 0)
    e5 = qc.entry(tp, T0, +1, 5)  # five seconds late: the book before the 6-second trade, 100.75 x 101.25 (mid 101.00; the mid at T0 was 100.125)
    assert (e5["spread_ticks"], e5["extra_vs_backtest_ticks"], e5["drift_ticks"]) == (2, 3, 3.5)
    s = qc.entry(tp, T0, -1, 0)   # a sell at the bid, 100.00; the backtest's sell is 100.25 - 0.25 = 100.00
    assert s["extra_vs_backtest_ticks"] == 0 and s["cost_vs_mid_ticks"] == 0.5


def test_no_trade_after_the_signal_means_no_measurement():
    assert qc.entry(tape([(-5, 100, 99.75, 100.25)]), T0, 1, 0) is None


def test_stop_slippage_uses_the_book_after_the_trigger_and_never_a_better_price():
    tp = tape([(0.1, 100.25, 100.00, 100.25), (10, 99.00, 98.75, 99.00), (11, 98.25, 98.00, 98.50), (12, 98.00, 97.75, 98.00)])
    # a long filled at 100.25 with a 2-point stop at 98.25: triggered by the 98.25 print; the next book's bid is 97.75
    assert qc.stop(tp, 0, 100.25, +1, 2) == pytest.approx((98.25 - 97.75) / 0.25)
    assert np.isnan(qc.stop(tp, 0, 100.25, +1, 8))  # never reached within the window
    short = tape([(0.1, 100.00, 100.00, 100.25), (5, 102.25, 102.00, 102.25), (6, 102.50, 102.25, 102.75)])
    assert qc.stop(short, 0, 100.00, -1, 2) == pytest.approx((102.75 - 102.00) / 0.25)  # short stop at 102.00, bought at the next ask 102.75


def test_a_record_without_a_two_sided_book_is_dropped():
    tp = tape([(0, 100.0, 0.0, 100.25), (1, 100.0, 100.25, 100.0), (2, 100.0, 99.75, 100.0)])
    assert len(tp) == 1


def test_measure_covers_both_sides_when_the_event_has_no_direction():
    tp = tape([(0.1, 100.25, 100.00, 100.25), (2, 100.50, 100.25, 100.50), (40, 100.0, 99.75, 100.0)])
    rows = qc.measure(tp, T0, 0, "fomc", T0 + pd.Timedelta(minutes=5))
    assert {r["side"] for r in rows} == {1, -1} and {r["latency_s"] for r in rows} == set(qc.LATENCIES)
    assert all("stop_2_ticks" in r for r in rows if r["latency_s"] == 0)


def test_nothing_is_filled_from_a_later_window_of_the_same_contract():
    """One contract's tape holds many windows, days apart: a stop or a late order must not be filled from the next one."""
    tp = tape([(0.1, 100.25, 100.00, 100.25), (60, 100.50, 100.25, 100.50), (86400, 90.00, 89.75, 90.00)])  # the next day, 10 points lower
    end = T0 + pd.Timedelta(minutes=5)
    assert np.isnan(qc.stop(tp, 0, 100.25, +1, 2, end))            # not hit inside the window, whatever happens the next day
    assert qc.stop(tp, 0, 100.25, +1, 2) > 30                       # without the bound it would be "filled" 10 points away
    assert qc.entry(tp, T0, +1, 600, end) is None                  # a 10-minute delay falls outside the window
