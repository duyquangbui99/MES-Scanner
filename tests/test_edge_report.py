import numpy as np
import pandas as pd
import pytest

from quant import edge_report as er

PV = 5.0
SPLIT = er.Split(pd.Timestamp("2024-06-30"), pd.Timestamp("2025-01-02"))


def trades(pnl, risk=None, days=("2024-01-02", "2024-01-03", "2025-01-02", "2025-01-03"), hold=(10, 20, 30, 40)):
    d = pd.to_datetime(list(days))
    return pd.DataFrame({"entry_time": d.tz_localize("UTC") + pd.Timedelta(hours=15), "exit_time": d.tz_localize("UTC") + pd.Timedelta(hours=16),
                         "trading_day": d, "pnl_pts": pnl, "risk": risk if risk is not None else [2.0] * len(pnl), "minutes_held": list(hold),
                         "reason": "target", "side": 1})


T = trades([3.0, -1.0, 2.0, -1.0])


def test_headline_numbers_match_a_hand_worked_trade_list():
    h = er.headline(T, PV)
    assert h["trades"] == 4 and h["months"] == 2 and h["per_month"] == 2
    assert h["total_usd"] == 15 and h["win_rate"] == 0.5
    assert h["breakeven_win_rate"] == pytest.approx(1 / 3.5)            # average loss 1.0 / (average win 2.5 + average loss 1.0)
    assert (h["avg_win_usd"], h["avg_loss_usd"]) == (12.5, -5.0)
    assert (h["avg_win_r"], h["avg_loss_r"]) == (1.25, -0.5)             # (3/2 + 2/2) / 2 and -1/2
    assert (h["best_usd"], h["worst_usd"]) == (15.0, -5.0)
    assert h["profit_factor"] == 2.5                                     # 5 won / 2 lost
    assert (h["expectancy_usd"], h["expectancy_r"]) == (3.75, 0.375)
    assert h["max_drawdown_usd"] == 5.0 and h["longest_losing_streak"] == 1   # equity 3, 2, 4, 3: the deepest dip is 1 point
    assert h["avg_hold_minutes"] == 25 and h["avg_risk_usd"] == 10
    assert h["sharpe_trade"] == pytest.approx(0.75 / np.sqrt(4.25))      # sample variance of 3, -1, 2, -1 is 12.75 / 3
    assert h["sortino_trade"] == pytest.approx(0.75 / np.sqrt(0.5))      # downside deviation: sqrt(mean([0, 1, 0, 1]) = 0.5)


def test_breakeven_win_rate_is_the_win_rate_at_which_expectancy_is_zero():
    t = trades([4.0, -2.0, -2.0, 4.0, -2.0, -2.0], days=["2024-01-02"] * 6, hold=[10] * 6)
    h = er.headline(t, PV)
    assert h["breakeven_win_rate"] == pytest.approx(1 / 3)               # win 4, lose 2: needs one win in three
    assert h["win_rate"] == pytest.approx(1 / 3) and h["expectancy_usd"] == 0   # and at exactly that rate the expectancy is zero


def test_drawdown_is_peak_to_trough_of_cumulative_pnl_and_starts_from_zero():
    assert er.drawdown(np.array([3, -1, 2, -1.0])).tolist() == [0, 1, 0, 1]
    assert er.drawdown(np.array([-2, 1, -3.0])).tolist() == [2, 1, 4]    # the peak is the starting 0, not the first trade


def test_per_year_table_and_totals():
    y = er.per_year(T, PV)
    assert y.loc[2024].tolist() == [2, 50.0, 10.0, 5.0, -5.0]
    assert y.loc[2025].tolist() == [2, 50.0, 5.0, 5.0, -5.0]
    assert y.loc["Total"].tolist() == [4, 50.0, 15.0, 5.0, -5.0]


def test_allocation_splits_pnl_by_how_much_the_data_was_used():
    a = er.allocation(T, PV, SPLIT)
    assert a["trades"].tolist() == [2, 1, 1]
    assert a["pnl_usd"].tolist() == [10.0, 10.0, -5.0]                  # discovery, validation (ends 2025-01-02, inclusive), holdout


def test_verdict_names_every_failed_check():
    status, fails = er.verdict(T, SPLIT)
    assert status == "Rejected" and any("only 4 trades" in f for f in fails)
    assert er.verdict(T, SPLIT, min_trades=1)[0] == "Candidate"
    bad = trades([3.0, -1.0, -2.0, 2.0])  # validation trade (2025-01-02) loses
    status, fails = er.verdict(bad, SPLIT, min_trades=1)
    assert status == "Rejected"
    assert any("validation expectancy" in f for f in fails) and any("95% range" in f for f in fails)
    assert er.verdict(trades([-1.0, -1.0, 2.0, 2.0]), SPLIT, min_trades=1)[1][0].startswith("discovery expectancy")


def test_a_period_with_no_trades_is_a_failure_not_a_pass():
    only_old = trades([3.0, 2.0, 1.0, 1.0], days=("2024-01-02", "2024-01-03", "2024-02-02", "2024-02-03"))
    assert any("no validation trades" in f for f in er.verdict(only_old, SPLIT, min_trades=1)[1])


def test_report_renders_the_headline_the_breakeven_the_reasons_and_the_curve(tmp_path):
    h = er.headline(T, PV)
    md = er.render("Demo edge", "A demo.", "MES futures", h, er.per_year(T, PV), er.allocation(T, PV, SPLIT), "Rejected", ["only 4 trades (need 200)"],
                   15.0, 5.0, SPLIT, "backtest", "Live tracking: not started.")
    for want in ("# Demo edge", "**Rejected**", "50.0% (breakeven 28.6%)", "only 4 trades", "Normal fills +$15 vs worst-case fills (slippage doubled) +$5", "Hypothetical results"):
        assert want in md
    er.curve_png(T, PV, SPLIT, tmp_path / "c.png", "Demo", live_start=pd.Timestamp("2025-01-03"))
    assert (tmp_path / "c.png").stat().st_size > 2000
