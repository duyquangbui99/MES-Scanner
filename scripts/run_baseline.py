"""Phase 1: the baseline backtest on the development data (never the holdout).

    uv run python scripts/run_baseline.py                # config/baseline.yaml
    uv run python scripts/run_baseline.py --reps 50
Writes reports/baseline/ (report.md, trades.parquet, setups.parquet, equity.png) and appends to experiments/log.jsonl.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import backtest as bt  # noqa: E402
from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import setups as qs  # noqa: E402
from quant import stats as st  # noqa: E402

GATE_SETUPS = 1000
GATE_EXPECTANCY = -0.5


def fmt(d: dict) -> str:
    return (f"n={d['trades']:,}  win {d['win_rate']:.1%}  avg win {d['avg_win']:+.2f}  avg loss {d['avg_loss']:+.2f}  "
            f"expectancy {d['expectancy']:+.3f} pts  PF {d['profit_factor']:.2f}  total {d['total']:+,.0f} pts  "
            f"maxDD {d['max_drawdown']:.0f} pts  losing streak {d['longest_losing_streak']}  "
            f"target/stop/timeout {d['target']:.0%}/{d['stop']:.0%}/{d['timeout']:.0%}") if d["trades"] else "no trades"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "config" / "baseline.yaml"))
    ap.add_argument("--reps", type=int, default=30, help="random-entry repetitions")
    ap.add_argument("--out", default=str(ROOT / "reports" / "baseline"))
    args = ap.parse_args()

    cfg = qc.load(args.config)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    bars, rolls = qd.load_clean(ROOT / "data" / "clean", cfg.instrument.name)  # development data only
    sig_data = {"bars": len(bars), "first_day": str(bars["trading_day"].min().date()), "last_day": str(bars["trading_day"].max().date())}
    print(f"{cfg.instrument.name} development data: {sig_data['first_day']} -> {sig_data['last_day']}, {len(bars):,} bars, config {cfg.sha}")

    f = qf.build_features(bars, cfg)
    signals = qs.find_signals(f, cfg)
    tape = bt.Tape.from_bars(bars)
    blackouts = bt.load_blackouts(cfg)
    news = f"ON ({len(blackouts)} windows)" if blackouts else "OFF (config/news_events.yaml is empty)"

    outcomes = bt.simulate_all(tape, signals, cfg)
    doubled = bt.simulate_all(tape, signals, cfg, slip_mult=2.0)
    taken = bt.select_trades(outcomes, cfg, blackouts)
    taken_2x = bt.select_trades(doubled, cfg, blackouts)
    trades = taken[taken["taken"]]
    trades_2x = taken_2x[taken_2x["taken"]]

    rand = bt.random_entries(tape, f, signals, cfg, args.reps)
    rand_all = rand[rand["setup"] == "all"]["mean_pts"]
    real_all = outcomes["pnl_pts"].mean()

    lines = [f"# Baseline backtest: {cfg.instrument.name}, {sig_data['first_day']} to {sig_data['last_day']} (development data)", "",
             f"config `{cfg.sha}` | news filter {news} | degraded days excluded | holdout untouched", ""]
    n_sig = len(signals)
    lines += ["## Setups found", f"- {n_sig:,} signals in the entry window ({(signals['setup'] == 'sweep').sum():,} sweep, {(signals['setup'] == 'pullback').sum():,} pullback); "
              f"{len(outcomes):,} had an entry bar and a valid stop", ""]
    lines += ["## Every setup, each simulated alone (these are the Phase 2 labels)", "```", fmt(st.summarize(outcomes)), "```"]
    for name, g in outcomes.groupby("setup"):
        lines += [f"{name}:", "```", fmt(st.summarize(g)), "```"]
    lo, hi = st.bootstrap_expectancy(outcomes)
    lines += [f"95% range of expectancy (resampled by day): {lo:+.3f} to {hi:+.3f} pts", ""]
    lines += ["## Taken trades (one position at a time, risk limits, sizing)",
              f"skipped: {taken[~taken['taken']]['skip'].value_counts().to_dict()}", "```", fmt(st.summarize(trades)), "```",
              f"net P&L with sizing: ${trades['pnl_usd'].sum():,.0f} over {len(trades):,} trades", ""]
    lo2, hi2 = st.bootstrap_expectancy(trades)
    lines += [f"95% range of expectancy (taken, resampled by day): {lo2:+.3f} to {hi2:+.3f} pts", ""]
    lines += ["## Slippage doubled (2 ticks each way instead of 1)", "```", "all setups: " + fmt(st.summarize(doubled)), "taken:      " + fmt(st.summarize(trades_2x)), "```", ""]
    lines += ["## Random entries, same exits, same half-hour of the day, same direction",
              f"- {args.reps} repetitions; mean net points per trade: random {rand_all.mean():+.3f} (sd {rand_all.std():.3f}, range {rand_all.min():+.3f} to {rand_all.max():+.3f}); setups {real_all:+.3f}",
              f"- repetitions that beat the setups: {(rand_all >= real_all).mean():.0%}"]
    for name, g in rand[rand["setup"] != "all"].groupby("setup"):
        real = outcomes[outcomes["setup"] == name]["pnl_pts"].mean()
        lines.append(f"- {name}: random {g['mean_pts'].mean():+.3f}, setup {real:+.3f}, repetitions beating the setup {(g['mean_pts'] >= real).mean():.0%}")
    lines.append("")
    for title, t in st.tables(trades).items():
        lines += [f"## Taken trades by {title}", t.round(3).to_markdown(), ""]
    lines += ["## Rolls", f"{len(rolls)} contract rolls; trades close the same trading day, so none straddles a roll.", ""]

    all_exp, taken_exp = st.summarize(outcomes)["expectancy"], st.summarize(trades)["expectancy"]
    gate_n, gate_e = len(outcomes) >= GATE_SETUPS, min(all_exp, taken_exp) >= GATE_EXPECTANCY
    lines += ["## Gate", f"- at least {GATE_SETUPS:,} labeled setups: {len(outcomes):,} -> {'PASS' if gate_n else 'FAIL'}",
              f"- net expectancy no worse than {GATE_EXPECTANCY} pts/trade: all {all_exp:+.3f}, taken {taken_exp:+.3f} -> {'PASS' if gate_e else 'FAIL'}",
              f"- result: **{'PASS' if gate_n and gate_e else 'FAIL'}**"]
    (out / "report.md").write_text("\n".join(lines))
    outcomes.to_parquet(out / "setups.parquet")
    taken.to_parquet(out / "trades.parquet")
    st.equity_png({"all setups": outcomes, "taken": trades, "all setups, slippage x2": doubled}, out / "equity.png")
    st.log_experiment("baseline", cfg, sig_data, {"setups": len(outcomes), "all": st.summarize(outcomes), "taken": st.summarize(trades),
                                                   "slippage_x2_taken": st.summarize(trades_2x), "random_mean": float(rand_all.mean()), "gate": bool(gate_n and gate_e)})
    print("\n".join(lines))
    print(f"\nwritten to {out}")


if __name__ == "__main__":
    main()
