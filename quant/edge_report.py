"""Edge report: the same disclosures as a published "edge" page, for any list of futures trades (see reference/dansteel_edge_page.md).

Everything is for ONE contract. Trades need: entry_time, exit_time, trading_day, pnl_pts (net of costs), risk (stop distance in
points), minutes_held, reason, side. Money = points x the instrument's point value.

Honest framing built in: the breakeven win rate sits beside the actual one, expectancy carries a 95% range, P/L is split by how
much the data was used to BUILD the rule, and fills are shown at normal and at doubled slippage. A rule is only a Candidate if it
clears the checks in `verdict`; otherwise it is Rejected, and the reasons are printed.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from quant import stats as st


@dataclass(frozen=True)
class Split:
    """Dates are trading days. Discovery built the rules; validation was looked at once the rules were fixed; after `validation_end` nothing has been seen (the holdout)."""
    discovery_end: pd.Timestamp
    validation_end: pd.Timestamp


def drawdown(pnl: np.ndarray) -> np.ndarray:
    equity = np.cumsum(pnl)
    return np.maximum.accumulate(np.maximum(equity, 0)) - equity


def headline(t: pd.DataFrame, pv: float) -> dict:
    """Backtest summary for one contract, in the order a published edge page shows it."""
    t = t.sort_values("entry_time")
    p, risk = t["pnl_pts"].to_numpy(), t["risk"].to_numpy()
    wins, losses = p[p > 0], p[p <= 0]
    days = t["trading_day"]
    years = max((days.max() - days.min()).days / 365.25, 1e-9)
    months = max(days.dt.to_period("M").nunique(), 1)
    sd = p.std(ddof=1) if len(p) > 1 else float("nan")
    down = np.sqrt(np.mean(np.minimum(p, 0) ** 2))
    lo, hi = st.bootstrap_expectancy(t)
    avg_win, avg_loss = (wins.mean() if len(wins) else 0.0), (losses.mean() if len(losses) else 0.0)
    return {
        "trades": len(p), "months": int(months), "per_month": len(p) / months,
        "total_usd": float(p.sum() * pv), "win_rate": float((p > 0).mean()),
        "breakeven_win_rate": float(-avg_loss / (avg_win - avg_loss)) if avg_win - avg_loss > 0 else float("nan"),
        "avg_win_usd": float(avg_win * pv), "avg_loss_usd": float(avg_loss * pv),
        "avg_win_r": float((wins / risk[p > 0]).mean()) if len(wins) else 0.0, "avg_loss_r": float((losses / risk[p <= 0]).mean()) if len(losses) else 0.0,
        "best_usd": float(p.max() * pv), "worst_usd": float(p.min() * pv),
        "profit_factor": float(wins.sum() / -losses.sum()) if losses.sum() < 0 else float("inf"),
        "expectancy_usd": float(p.mean() * pv), "expectancy_r": float((p / risk).mean()),
        "expectancy_low_usd": lo * pv, "expectancy_high_usd": hi * pv,
        "max_drawdown_usd": float(drawdown(p).max() * pv), "longest_losing_streak": st.longest_streak(p <= 0),
        "avg_hold_minutes": float(t["minutes_held"].mean()), "avg_risk_usd": float(risk.mean() * pv),
        "sharpe_trade": float(p.mean() / sd) if sd and sd > 0 else float("nan"),
        "sortino_trade": float(p.mean() / down) if down > 0 else float("nan"),
        "sharpe_year": float(p.mean() / sd * np.sqrt(len(p) / years)) if sd and sd > 0 else float("nan"),
        "sortino_year": float(p.mean() / down * np.sqrt(len(p) / years)) if down > 0 else float("nan"),
    }


def per_year(t: pd.DataFrame, pv: float) -> pd.DataFrame:
    rows = []
    for year, g in t.sort_values("entry_time").groupby(t["trading_day"].dt.year):
        p = g["pnl_pts"].to_numpy()
        rows.append({"year": int(year), "trades": len(p), "win_%": 100 * (p > 0).mean(), "pnl_usd": p.sum() * pv,
                     "max_dd_usd": drawdown(p).max() * pv, "worst_usd": p.min() * pv})
    out = pd.DataFrame(rows).set_index("year")
    p = t.sort_values("entry_time")["pnl_pts"].to_numpy()
    out.loc["Total"] = [len(p), 100 * (p > 0).mean(), p.sum() * pv, drawdown(p).max() * pv, p.min() * pv]
    return out


def allocation(t: pd.DataFrame, pv: float, split: Split) -> pd.DataFrame:
    """P/L by how much the data was used to build the rule. The holdout row is empty until the one final run."""
    d = t["trading_day"]
    buckets = {"used to build the rules (discovery)": d <= split.discovery_end,
               "looked at once the rules were fixed (validation)": (d > split.discovery_end) & (d <= split.validation_end),
               "never seen (holdout)": d > split.validation_end}
    rows = {k: {"trades": int(m.sum()), "pnl_usd": float(t.loc[m, "pnl_pts"].sum() * pv),
                "expectancy_usd": float(t.loc[m, "pnl_pts"].mean() * pv) if m.any() else float("nan"),
                "win_rate": float((t.loc[m, "pnl_pts"] > 0).mean()) if m.any() else float("nan")} for k, m in buckets.items()}
    return pd.DataFrame(rows).T


def verdict(t: pd.DataFrame, split: Split, min_trades: int = 200, n_tried: int = 1) -> tuple[str, list[str]]:
    """Candidate only if it has enough trades, makes money after costs overall and in BOTH periods, and the range of the
    validation period's expectancy is above zero, at 95% confidence divided by the number of rules tried (n_tried; Bonferroni).
    Otherwise Rejected, with every failed check named."""
    fails = []
    disc = t[t["trading_day"] <= split.discovery_end]
    val = t[(t["trading_day"] > split.discovery_end) & (t["trading_day"] <= split.validation_end)]
    if len(t) < min_trades:
        fails.append(f"only {len(t)} trades (need {min_trades})")
    for name, part in (("discovery", disc), ("validation", val)):
        if len(part) == 0:
            fails.append(f"no {name} trades")
        elif part["pnl_pts"].mean() <= 0:
            fails.append(f"{name} expectancy {part['pnl_pts'].mean():+.2f} pts is not positive")
    if len(val):
        lo, _ = st.bootstrap_expectancy(val, alpha=0.05 / n_tried)
        if not lo > 0:
            level = f"{100 * (1 - 0.05 / n_tried):.1f}%" if n_tried > 1 else "95%"
            fails.append(f"validation {level} range of expectancy starts at {lo:+.2f} pts (must be above zero; {n_tried} rules tried)")
    return ("Rejected" if fails else "Candidate"), fails


def curve_png(t: pd.DataFrame, pv: float, split: Split, path, title: str, live_start: pd.Timestamp | None = None) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = t.sort_values("entry_time")
    x, p = t["entry_time"], t["pnl_pts"].to_numpy() * pv
    fig, (a, b) = plt.subplots(2, 1, figsize=(10, 6), sharex=True, gridspec_kw={"height_ratios": [3, 1.4]})
    a.plot(x, np.cumsum(p), lw=1.1)
    b.fill_between(x, -drawdown(p / pv) * pv, 0, color="tab:red", alpha=0.35, step="post")
    for ax in (a, b):
        ax.axhline(0, color="grey", lw=0.5)
        ax.grid(alpha=0.2)
        for edge, label in ((split.discovery_end, "validation starts"), (split.validation_end, "holdout starts")):
            ax.axvline(pd.Timestamp(edge, tz="UTC"), color="tab:orange", ls="--", lw=0.8)
    a.text(pd.Timestamp(split.discovery_end, tz="UTC"), a.get_ylim()[1], " validation", va="top", fontsize=8, color="tab:orange")
    if live_start is not None:
        a.axvline(pd.Timestamp(live_start, tz="UTC"), color="tab:green", lw=1.2)
        a.text(pd.Timestamp(live_start, tz="UTC"), a.get_ylim()[0], " live", color="tab:green", fontsize=8)
    a.set_title(f"{title}: cumulative P/L, 1 contract (net of costs)")
    a.set_ylabel("USD")
    b.set_ylabel("drawdown, USD")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def money(x: float, cents: bool = False) -> str:
    return f"{'-' if x < 0 else '+'}${abs(x):,.2f}" if cents else f"{'-' if x < 0 else '+'}${abs(x):,.0f}"


def render(name: str, description: str, market: str, h: dict, years: pd.DataFrame, alloc: pd.DataFrame, status: str, fails: list[str],
           normal_usd: float, worst_usd: float, split: Split, stage: str, live_note: str) -> str:
    L = [f"# {name}", "", f"**{status}** · {market} · {int(h['trades']):,} trades, 1 contract" + (f" · {stage}" if stage else ""), "", description, ""]
    if fails:
        L += ["**Why it is rejected**", *[f"- {f}" for f in fails], ""]
    L += [f"| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |", "|---|---|---|---|---|",
          f"| {money(h['total_usd'])} | {h['win_rate']:.1%} (breakeven {h['breakeven_win_rate']:.1%}) | {money(-h['max_drawdown_usd'])} | {h['profit_factor']:.2f} | "
          f"{money(h['expectancy_usd'], True)} ({h['expectancy_r']:+.2f}R); 95% range {money(h['expectancy_low_usd'], True)} to {money(h['expectancy_high_usd'], True)} |", "",
          f"![curve](curve.png)", "", live_note, "", "## By year (1 contract)", years.round(1).to_markdown(), "",
          "## Backtest summary", "| | |", "|---|---|",
          f"| Trades / months | {int(h['trades']):,} over {h['months']} months ({h['per_month']:.1f} a month) |",
          f"| Win rate vs breakeven | {h['win_rate']:.2%} vs {h['breakeven_win_rate']:.2%} |",
          f"| Average win / loss | {money(h['avg_win_usd'])} ({h['avg_win_r']:+.2f}R) / {money(h['avg_loss_usd'])} ({h['avg_loss_r']:+.2f}R) |",
          f"| Largest win / loss | {money(h['best_usd'])} / {money(h['worst_usd'])} |",
          f"| Average risk (stop distance) | ${h['avg_risk_usd']:,.0f} |",
          f"| Longest losing streak | {h['longest_losing_streak']} trades |", f"| Average hold | {h['avg_hold_minutes']:.0f} minutes |",
          f"| Sharpe (trade / year) | {h['sharpe_trade']:.3f} / {h['sharpe_year']:.2f} |", f"| Sortino (trade / year) | {h['sortino_trade']:.3f} / {h['sortino_year']:.2f} |", "",
          "## Data allocation and fill sensitivity", alloc.round(2).to_markdown(), "",
          f"Normal fills {money(normal_usd)} vs worst-case fills (slippage doubled) {money(worst_usd)}.", "",
          "## Disclosures",
          "- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.",
          f"- The rules were built and chosen on 2019-05 to {split.discovery_end.date()}, and checked on {split.discovery_end.date()} to {split.validation_end.date()} after being fixed. "
          "Many rules were tried; the more tried, the more likely a good-looking one is luck.",
          "- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).",
          "- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.", ""]
    return "\n".join(L)
