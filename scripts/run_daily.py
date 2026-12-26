"""Daily study (round 7): does the open predict the day, and does the day predict the overnight? Walk-forward, development data only.

    uv run python scripts/run_daily.py

Every test day from 2022 on is predicted by a model fitted only on days resolved before that year. Models and rules are fixed in
advance (no tuning): a ridge regression and a logistic regression on standardized features, plus three zero-parameter rules.
They trade EVERY day (sign of the prediction), so there is no threshold to pick. Each is judged on net points per day after the
1-point cost, on how much it adds to simply being long, and on its information coefficient against 200 shuffled-label runs.
The holdout is never loaded. Results are logged as round 7 in experiments/log.jsonl, once per (test, config).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import config as qc  # noqa: E402
from quant import daily as qd2  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import stats as st  # noqa: E402

FIRST_TEST_YEAR = 2022
SHUFFLES = 200
EARLIER_TESTS = 32  # rules and setups tried before this round (see config/edges.yaml)


def boot(x: np.ndarray, alpha: float, reps: int = 5000, seed: int = 5) -> tuple[float, float]:
    """(1 - alpha) range of the mean of one-trade-a-day results, resampling days."""
    rng = np.random.default_rng(seed)
    means = x[rng.integers(len(x), size=(reps, len(x)))].mean(axis=1)
    return float(np.percentile(means, 100 * alpha / 2)), float(np.percentile(means, 100 * (1 - alpha / 2)))


def row(name: str, x: pd.Series, bench: pd.Series, alpha: float, extra: dict | None = None) -> dict:
    wins, losses = x[x > 0], x[x <= 0]
    ex = (x - bench).to_numpy()
    return {"test": name, "days": len(x), "net_pts": x.mean(), "win": (x > 0).mean(), "pf": wins.sum() / -losses.sum() if losses.sum() < 0 else np.inf,
            "total_usd": x.sum() * 5, "low_adj": boot(x.to_numpy(), alpha)[0], "vs_long": ex.mean(), "vs_long_low_adj": boot(ex, alpha)[0] if np.ptp(ex) > 0 else float("nan"),
            **(extra or {})}


def main() -> None:
    cfg = qc.load()
    cost = cfg.costs.commission_round_trip_points + 2 * cfg.costs.slippage_ticks * cfg.instrument.tick
    bars, _ = qd.load_clean(ROOT / "data" / "clean", cfg.instrument.name)
    d = qd2.daily_table(bars, cfg)
    sig = {"bars": len(bars), "last_day": str(bars["trading_day"].max().date())}
    logged = {(r["name"], r["config_sha"]) for r in (json.loads(l) for l in (ROOT / "experiments" / "log.jsonl").read_text().splitlines())}
    n_new = 8
    alpha = 0.05 / (EARLIER_TESTS + n_new)
    ridge = lambda: make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    logit = lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))
    out = [f"# Round 7: the open and the overnight, daily, walk-forward from {FIRST_TEST_YEAR}", "",
           f"Cost {cost:.1f} pt per trade (1 contract = $5 a point). {EARLIER_TESTS + n_new} tests tried in all, so ranges are at {100 * (1 - alpha):.2f}% confidence. "
           "Holdout untouched. 'vs long' is the daily difference from always being long (so beta is not counted as an edge).", ""]
    rows = []
    for which, title in (("rth", "Trade the 8:30 AM CT open, flat at 3 PM"), ("overnight", "Trade the 3 PM CT open, flat at the next 8:30 AM")):
        t = qd2.target_set(d, which)
        feats = t.attrs["features"]
        preds = {"ridge": qd2.walk_forward(t, ridge, "ridge", FIRST_TEST_YEAR), "logit": qd2.walk_forward(t, logit, "logit", FIRST_TEST_YEAR)}
        oos = t.loc[preds["ridge"].index]
        long_ = qd2.pnl(oos, pd.Series(1.0, index=oos.index), cost)
        sides = {"ridge": np.sign(preds["ridge"]).replace(0, 1), "logit": np.sign(preds["logit"]).replace(0, 1)}
        if which == "rth":
            sides |= {"gap_fade": -np.sign(oos["gap"]), "gap_go": np.sign(oos["gap"]), "on_momentum": np.sign(oos["on_ret"])}
        else:
            sides |= {"after_down_day": -np.sign(oos["rth_ret"])}
        sub = [row(f"{which}: always long", long_, long_, alpha, {"ic": np.nan, "shuffle_p": np.nan})]
        for name, side in sides.items():
            x = qd2.pnl(oos, side, cost)
            extra = {"ic": np.nan, "shuffle_p": np.nan}
            if name in preds:
                extra["ic"] = float(spearmanr(preds[name], oos["ret"]).statistic)
                kind = "ridge" if name == "ridge" else "logit"
                rng = np.random.default_rng(13)
                null = []
                for _ in range(SHUFFLES):
                    p = qd2.walk_forward(t, ridge if kind == "ridge" else logit, kind, FIRST_TEST_YEAR, shuffle=rng)
                    null.append(qd2.pnl(oos, np.sign(p).replace(0, 1), cost).mean())
                extra["shuffle_p"] = float((np.array(null) >= x.mean()).mean())
            r = row(f"{which}: {name}", x, long_, alpha, extra)
            sub.append(r)
            if (f"rule:daily_{which}_{name}", cfg.sha) not in logged:
                st.log_experiment(f"rule:daily_{which}_{name}", cfg, sig, {"round": 7, **{k: (None if pd.isna(v) else float(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items() if k != "test"}})
        tbl = pd.DataFrame(sub).set_index("test")
        out += [f"## {title}", f"features: {', '.join(feats)}; {len(oos)} test days ({oos.index.min().date()} to {oos.index.max().date()})", "",
                tbl.round(3).to_markdown(), ""]
        by_year = pd.DataFrame({k: qd2.pnl(oos, v, cost) for k, v in {"always long": pd.Series(1.0, index=oos.index), **sides}.items()}).groupby(oos.index.year).mean()
        out += ["Net points per day by year:", by_year.round(2).to_markdown(), ""]
        rows += sub
    best = pd.DataFrame(rows).set_index("test")
    ok = best[(best["net_pts"] > 0) & (best["low_adj"] > 0) & (best["vs_long_low_adj"] > 0)]
    out += ["## Verdict", f"- passes (net points per day positive with its range above zero, AND better than always-long with its range above zero): {len(ok)} of {len(best) - 2}",
            *(f"  - {k}" for k in ok.index)]
    (ROOT / "reports" / "daily_study.md").write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
