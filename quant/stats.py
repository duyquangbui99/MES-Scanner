"""Report numbers for a set of trades (PLAN.md 6.3). All P&L is net points per contract unless a column says USD."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from quant.config import ROOT


def longest_streak(losing: np.ndarray) -> int:
    best = run = 0
    for x in losing:
        run = run + 1 if x else 0
        best = max(best, run)
    return best


def summarize(t: pd.DataFrame, col: str = "pnl_pts") -> dict:
    """Trade statistics in time order. Max drawdown is peak to trough of cumulative P&L."""
    if t.empty:
        return {"trades": 0}
    p = t.sort_values("entry_time")[col].to_numpy()
    wins, losses = p[p > 0], p[p <= 0]
    equity = np.cumsum(p)
    drawdown = (np.maximum.accumulate(np.maximum(equity, 0)) - equity).max()
    return {
        "trades": len(p),
        "win_rate": float((p > 0).mean()),
        "avg_win": float(wins.mean()) if len(wins) else 0.0,
        "avg_loss": float(losses.mean()) if len(losses) else 0.0,
        "expectancy": float(p.mean()),
        "profit_factor": float(wins.sum() / -losses.sum()) if losses.sum() < 0 else float("inf"),
        "total": float(p.sum()),
        "max_drawdown": float(drawdown),
        "longest_losing_streak": longest_streak(p <= 0),
        "target": float((t["reason"] == "target").mean()), "stop": float((t["reason"] == "stop").mean()),
        "timeout": float(t["reason"].isin(["timeout", "eod"]).mean()),
        "both_touched": int(t["both_touched"].sum()),
    }


def bootstrap_expectancy(t: pd.DataFrame, reps: int = 2000, seed: int = 11, alpha: float = 0.05) -> tuple[float, float]:
    """(1 - alpha) range of the mean (95% by default), resampling whole trading days (trades within a day are not independent)."""
    if t.empty:
        return float("nan"), float("nan")
    by_day = t.groupby("trading_day")["pnl_pts"].agg(["sum", "size"])
    s, n = by_day["sum"].to_numpy(), by_day["size"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(len(s), size=(reps, len(s)))
    means = s[idx].sum(axis=1) / n[idx].sum(axis=1)
    return float(np.percentile(means, 100 * alpha / 2)), float(np.percentile(means, 100 * (1 - alpha / 2)))


def breakdown(t: pd.DataFrame, key) -> pd.DataFrame:
    g = t.groupby(key)["pnl_pts"]
    return pd.DataFrame({"trades": g.size(), "win_rate": g.apply(lambda s: (s > 0).mean()), "expectancy": g.mean(),
                         "profit_factor": g.apply(lambda s: s[s > 0].sum() / -s[s <= 0].sum() if s[s <= 0].sum() < 0 else float("inf")),
                         "total": g.sum()})


def tables(t: pd.DataFrame) -> dict[str, pd.DataFrame]:
    local = t["entry_time"].dt.tz_convert("America/Chicago")
    return {
        "year": breakdown(t, t["trading_day"].dt.year.rename("year")),
        "setup": breakdown(t, "setup"),
        "direction": breakdown(t, t["side"].map({1: "long", -1: "short"}).rename("direction")),
        "setup x direction": breakdown(t, ["setup", t["side"].map({1: "long", -1: "short"}).rename("direction")]),
        "entry time (CT)": breakdown(t, local.dt.strftime("%H:") .add(np.where(local.dt.minute < 30, "00", "30")).rename("half-hour")),
    }


def equity_png(trades: dict[str, pd.DataFrame], path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 4.5))
    for name, t in trades.items():
        if len(t):
            t = t.sort_values("entry_time")
            ax.plot(t["entry_time"], t["pnl_pts"].cumsum(), label=f"{name} ({len(t)})", lw=1)
    ax.axhline(0, color="grey", lw=0.5)
    ax.set_ylabel("cumulative net points (1 contract)")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def log_experiment(name: str, cfg, data_signature: dict, results: dict) -> None:
    """PLAN.md rule 6: every run is recorded, including the ones that fail. Append-only."""
    line = {"when": datetime.now(timezone.utc).isoformat(timespec="seconds"), "name": name, "config_sha": cfg.sha,
            "data": data_signature, "results": results}
    path = ROOT / "experiments" / "log.jsonl"
    path.parent.mkdir(exist_ok=True)
    with path.open("a") as fh:
        fh.write(json.dumps(line, default=str) + "\n")
