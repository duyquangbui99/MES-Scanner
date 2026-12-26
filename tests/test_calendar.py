from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quant import backtest as bt
from quant import calendar as cal
from quant import data as qd
from quant import features as qf

ROOT = Path(__file__).resolve().parents[1]


def test_halt_times_by_kind_of_session():
    days = ["2025-06-11", "2026-01-19", "2019-11-29", "2026-12-24", "2011-01-17", "2012-07-03"]
    assert cal.halt_minute(days).tolist() == [960, 720, 735, 735, 630, 960]
    # normal day; MLK holiday session 12:00; day after Thanksgiving 12:15; Christmas Eve 12:15; a 2011 holiday 10:30; the documented override


def test_flat_by_and_entry_cutoff_move_with_an_early_close():
    days = ["2025-06-11", "2019-11-29"]
    assert cal.flat_by_minute(days, 900).tolist() == [900, 735]
    assert cal.entry_until_minute(days, 840, 900).tolist() == [840, 675]  # keeps its usual hour before flat-by


def test_a_backtest_trade_is_closed_at_the_last_price_before_an_early_halt(cfg):
    start = pd.Timestamp("2019-11-29 11:00", tz="America/Chicago")
    idx = pd.date_range(start, periods=75, freq="1min").tz_convert("UTC")  # 11:00-12:14: nothing trades from the 12:15 halt
    p = np.full(75, 3150.0)
    bars = pd.DataFrame({"o": p, "h": p + 0.25, "l": p - 0.25, "c": p}, index=idx)
    bars["trading_day"] = pd.Timestamp("2019-11-29")
    r = bt.simulate(bt.Tape.from_bars(bars), 0, 1, 2.0, cfg, max_hold=390)
    exit_ct = pd.Timestamp(r["exit_time"], tz="UTC").tz_convert("America/Chicago").strftime("%H:%M")
    assert r["reason"] == "eod" and exit_ct == "12:14"  # flat at the session's last price, never carried past the halt


@pytest.mark.skipif(not (ROOT / "data" / "clean" / "MES_1m.parquet").exists(), reason="cleaned data not present")
@pytest.mark.parametrize("root", ["MES", "ES"])
def test_the_calendar_matches_every_early_close_in_the_data(root):
    path = ROOT / "data" / "clean" / f"{root}_1m.parquet"
    if not path.exists():
        pytest.skip("no data")
    bars = qd.load_clean(ROOT / "data" / "clean", root)[0]  # development data only
    mod = qf.minute_of_day(bars.index)
    rth = (mod >= 510) & (mod < 960)
    last = pd.Series(mod[rth], index=bars.index[rth]).groupby(bars["trading_day"].to_numpy()[rth]).max()
    observed_early = set(last.index[last < 900])
    calendar_early = set(last.index[cal.early_close(last.index)])
    assert observed_early == calendar_early
    early = sorted(calendar_early)
    gap = (last[early] + 1).to_numpy() - cal.halt_minute(early)
    assert np.all((gap >= 0) & (gap <= 1))  # the last bar starts the minute before the halt (or, rarely, in the halt minute)
