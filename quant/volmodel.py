"""Volatility forecasting (research only): the price range of the next 15, 30 and 60 minutes after a 5-minute close.

Target: log(highest high - lowest low) over the next h minutes, from the open of the 1-minute bar after the close (the research grid, which
never fills from the future and never runs past a halt). Forecasts are made at 5-minute closes from 8:35 to 14:00 CT (earlier on half days).

Every feature is known at the forecast time (tests/test_volmodel.py cuts the data and checks): bar and session ranges so far, ATR, recent
realized volatility, volume against its usual level, overnight and previous-session ranges, the gap, the same time slot's average range over the
previous 20 sessions, the published macro calendar (FOMC, CPI and jobs-report days: known in advance) and the published half-day halt times.

Models: three simple baselines (time-of-day average, ATR, a HAR-style regression) and CatBoost. All are fitted on earlier data only.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quant import calendar as cal
from quant import events as qe
from quant import features as qf
from quant import research as rs
from quant import rules as qr

HORIZONS = (15, 30, 60)
TICK = 0.25
FOMC_MINUTE = 13 * 60  # the FOMC statement: 13:00 CT
FIRST_DECISION = 8 * 60 + 35  # the first 5m RTH bar has closed
TIME_BUCKETS = list(range(1, 11))

BASE_FEATURES = ["minute", "dow", "log_atr", "atr_rel", "log_rng12", "log_rng3", "log_bar_range", "log_rv12", "log_rng_today", "log_rel_vol",
                 "log_on_range", "log_day_prev", "log_day_m5", "log_day_m20", "gap_abs", "thrust", "fomc_day", "min_to_fomc", "cpi_day", "nfp_day",
                 "early_close", "min_to_halt", "dist_vwap_atr", "dist_level_atr", "trend_atr"]


def features_for(h: int) -> list[str]:
    return BASE_FEATURES + [f"x_slot_{h}"]


HAR = lambda h: [f"x_slot_{h}", "log_atr", "log_rng12", "log_day_prev", "log_on_range", "log_rel_vol"] + [f"tb{b}" for b in TIME_BUCKETS]
BASELINES = {"time-of-day average": lambda h: [f"x_slot_{h}"], "ATR": lambda h: ["log_atr"], "HAR-style": HAR}


def _log(x, floor=TICK):
    return np.log(np.maximum(np.asarray(x, float), floor))


def macro_days(events_file: Path) -> dict[str, set]:
    """FOMC, CPI and jobs-report days from the published calendar (config/news_events.yaml)."""
    ev = (yaml.safe_load(Path(events_file).read_text()) or {}).get("events") or []
    out = {"fomc": set(), "cpi": set(), "nfp": set()}
    for e in ev:
        d = pd.Timestamp(e["date"])
        name = str(e["name"])
        if name.startswith("FOMC"):
            out["fomc"].add(d)
        elif name.startswith("CPI"):
            out["cpi"].add(d)
        elif name.startswith("Employment"):
            out["nfp"].add(d)
    return out


def session_ranges(bars: pd.DataFrame) -> pd.DataFrame:
    """Per trading day: the 8:30-15:00 range, and its average over the previous 1, 5 and 20 FULL sessions (half days skipped)."""
    mod = qf.minute_of_day(bars.index)
    rth = bars[(mod >= qf.RTH_OPEN) & (mod < qf.RTH_CLOSE)]
    d = rth.groupby("trading_day").agg(h=("h", "max"), l=("l", "min"))
    d["range"] = d["h"] - d["l"]
    full = d[~cal.early_close(d.index)]["range"]
    # value at full session j = the statistic over sessions up to and including j (the same rolling arithmetic as v2, so values are bit-identical)
    upto = pd.DataFrame({"day_prev": full, "day_m5": full.rolling(5, min_periods=4).mean(), "day_m20": full.rolling(20, min_periods=15).mean()})
    all_days = pd.Index(sorted(bars["trading_day"].unique()))
    # pre-registration v3 (audit A7): each day takes the values of the last full session strictly BEFORE it, which a live process has too.
    # v2 looked up the NEXT full session's row instead, identical in batch but missing live on a half day.
    k = full.index.searchsorted(all_days, side="left")  # full sessions before each day
    ok = k > 0
    out = pd.DataFrame(np.nan, index=all_days, columns=upto.columns)
    out.loc[all_days[ok]] = upto.to_numpy()[k[ok] - 1]
    return out


def build_vol_frame(bars: pd.DataFrame, cfg, events_file: Path) -> pd.DataFrame:
    """One row per 5-minute close (8:35-14:00 CT) with its features, the time-slot baselines and the three targets."""
    f = rs.add_research_columns(qr.add_columns(qf.build_features(bars, cfg, 5), 5))
    g = f.groupby("segment")
    for n, k in (("rng12", 12), ("rng3", 3)):
        f[n] = g["h"].transform(lambda s, k=k: s.rolling(k, min_periods=k // 2).max()) - g["l"].transform(lambda s, k=k: s.rolling(k, min_periods=k // 2).min())
    lr = np.log(f["c"]).groupby(f["segment"]).diff()
    f["rv12"] = lr.groupby(f["segment"]).transform(lambda s: s.rolling(12, min_periods=6).std()) * f["c"]
    hi = f["h"].where(f["rth"]).groupby(f["trading_day"]).cummax()
    lo = f["l"].where(f["rth"]).groupby(f["trading_day"]).cummin()
    f["rng_today"] = hi - lo
    th = qe.thrust_bar(f, cfg)
    th_keys = set(zip(th["trading_day"], th["decision"])) if len(th) else set()
    f["thrust"] = [float((d, a) in th_keys) for d, a in zip(f["trading_day"], f["avail"])]

    grid = rs.Grid(bars)
    rows = rs.decision_rows(f, cfg)
    rows = rows[rows["decision_mod"] >= FIRST_DECISION]
    rows = rs.with_outcomes(rows, grid).copy()
    for h in HORIZONS:
        rows[f"range_{h}"] = (rows[f"mu_{h}"] - rows[f"md_{h}"]).clip(lower=TICK)
        rows[f"y_{h}"] = np.log(rows[f"range_{h}"])
        slot = rows.pivot_table(index="trading_day", columns="decision_mod", values=f"range_{h}", aggfunc="first")
        hist = slot.rolling(20, min_periods=10).mean().shift(1).stack()  # earlier sessions only: their outcomes are known
        rows[f"x_slot_{h}"] = _log(hist.reindex(pd.MultiIndex.from_arrays([rows["trading_day"], rows["decision_mod"]])).to_numpy())

    days = session_ranges(bars)
    for c in ("day_prev", "day_m5", "day_m20"):
        rows[f"log_{c}"] = _log(rows["trading_day"].map(days[c]).to_numpy())
    macro = macro_days(events_file)
    rows["minute"] = rows["decision_mod"]
    rows["dow"] = rows["trading_day"].dt.day_of_week
    rows["log_atr"] = _log(rows["atr"])
    rows["log_rng12"], rows["log_rng3"] = _log(rows["rng12"]), _log(rows["rng3"])
    rows["log_bar_range"] = _log(rows["h"] - rows["l"])
    rows["log_rv12"] = _log(rows["rv12"], 0.01)
    rows["log_rng_today"] = _log(rows["rng_today"])
    rows["log_rel_vol"] = np.log(rows["rel_vol"].clip(lower=0.05))
    rows["log_on_range"] = _log(rows["onh"] - rows["onl"])
    rows["gap_abs"] = (rows["gap"].abs() / rows["prev_rth_close"] * 100)
    rows["fomc_day"] = rows["trading_day"].isin(macro["fomc"]).astype(float)
    rows["min_to_fomc"] = np.where(rows["fomc_day"] == 1, FOMC_MINUTE - rows["decision_mod"], np.nan)
    rows["cpi_day"] = rows["trading_day"].isin(macro["cpi"]).astype(float)
    rows["nfp_day"] = rows["trading_day"].isin(macro["nfp"]).astype(float)
    halt = cal.halt_minute(rows["trading_day"])
    rows["early_close"] = (halt < qf.RTH_CLOSE).astype(float)
    rows["min_to_halt"] = halt - rows["decision_mod"].to_numpy()
    rows["dist_vwap_atr"] = ((rows["c"] - rows["vwap"]) / rows["atr"]).abs()
    lv = np.column_stack([(rows["c"] - rows[k]).abs() for k in ("pdh", "pdl", "onh", "onl")])
    rows["dist_level_atr"] = np.nanmin(np.where(np.isnan(lv), np.inf, lv), axis=1) / rows["atr"]
    rows.loc[~np.isfinite(rows["dist_level_atr"]), "dist_level_atr"] = np.nan
    rows["trend_atr"] = rows["ema_slope3"] / rows["atr"]
    for b in TIME_BUCKETS:
        rows[f"tb{b}"] = (rows["time_bucket"] == b).astype(float)
    rows["year"] = rows["trading_day"].dt.year
    keep = ["trading_day", "avail", "decision_mod", "time_bucket", "vol_bucket", "year"] + [f"y_{h}" for h in HORIZONS] + [f"range_{h}" for h in HORIZONS] + \
           sorted(set(BASE_FEATURES + [f"x_slot_{h}" for h in HORIZONS] + [f"tb{b}" for b in TIME_BUCKETS]))
    return rows[keep].reset_index(drop=True)


# --- models ----------------------------------------------------------------------------------------------------------------------------

CATBOOST_PARAMS = dict(loss_function="RMSE", depth=6, learning_rate=0.05, l2_leaf_reg=3.0, iterations=3000, random_seed=7, verbose=False,
                       thread_count=-1, allow_writing_files=False)
EARLY_STOPPING = 100
CAL_SHARE = 0.2      # the last 20% of the training days: early stopping and the interval's residual quantiles
INTERVAL = (0.1, 0.9)  # an 80% forecast interval


class Linear:
    """Ordinary least squares on a fixed feature list (the baselines)."""

    def __init__(self, cols):
        self.cols = cols

    def fit(self, X: pd.DataFrame, y: np.ndarray, Xv=None, yv=None):
        A = np.column_stack([np.ones(len(X)), X[self.cols].to_numpy(float)])
        self.beta = np.linalg.lstsq(A, y, rcond=None)[0]
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return np.column_stack([np.ones(len(X)), X[self.cols].to_numpy(float)]) @ self.beta


class Boost:
    """CatBoost with fixed parameters, early-stopped on the calibration slice of the TRAINING data."""

    def __init__(self, cols, **params):
        self.cols, self.params = cols, {**CATBOOST_PARAMS, **params}

    def fit(self, X, y, Xv=None, yv=None):
        from catboost import CatBoostRegressor

        self.model = CatBoostRegressor(**self.params)
        eval_set = (Xv[self.cols], yv) if Xv is not None else None
        self.model.fit(X[self.cols], y, eval_set=eval_set, early_stopping_rounds=EARLY_STOPPING if eval_set else None, use_best_model=bool(eval_set))
        return self

    def predict(self, X):
        return self.model.predict(X[self.cols])


def split_calibration(train: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chronological: the last CAL_SHARE of the training days is held back for early stopping and interval calibration."""
    days = np.sort(train["trading_day"].unique())
    cut = days[int(len(days) * (1 - CAL_SHARE))]
    return train[train["trading_day"] < cut], train[train["trading_day"] >= cut]


def fit_with_interval(model, train: pd.DataFrame, target: str):
    """Fit on the core of the training data; the residual quantiles on the calibration slice give the interval. Returns (model, (q_lo, q_hi))."""
    core, calib = split_calibration(train)
    model.fit(core, core[target].to_numpy(), calib, calib[target].to_numpy())
    resid = calib[target].to_numpy() - model.predict(calib)
    return model, tuple(np.quantile(resid, INTERVAL))


def model_set(h: int) -> dict:
    out = {name: Linear(fn(h)) for name, fn in BASELINES.items()}
    out["CatBoost"] = Boost(features_for(h))
    return out


def walk_forward(frame: pd.DataFrame, h: int, test_years: list[int]) -> pd.DataFrame:
    """Out-of-sample forecasts: each test year by models fitted only on the years before it. Columns: pred / lo / hi per model."""
    target = f"y_{h}"
    usable = frame.dropna(subset=HAR(h) + [target]).copy()  # every model is scored on the same rows
    out = []
    for year in test_years:
        train, test = usable[usable["year"] < year], usable[usable["year"] == year]
        if test.empty:
            continue
        res = test[["trading_day", "avail", "decision_mod", "time_bucket", "vol_bucket", "year", target, f"range_{h}"]].copy()
        for name, m in model_set(h).items():
            m, (qlo, qhi) = fit_with_interval(m, train, target)
            p = m.predict(test)
            res[f"{name}|pred"], res[f"{name}|lo"], res[f"{name}|hi"] = p, p + qlo, p + qhi
        out.append(res)
    return pd.concat(out, ignore_index=True)


# --- evaluation ------------------------------------------------------------------------------------------------------------------------


def skill(y, pred, base, weeks, reps=2000, seed=3) -> tuple[float, float, float]:
    """1 - SSE(model)/SSE(baseline) with a 95% range resampling whole weeks."""
    e_m, e_b = (y - pred) ** 2, (y - base) ** 2
    _, inv = np.unique(weeks, return_inverse=True)
    sm, sb = np.bincount(inv, e_m), np.bincount(inv, e_b)
    rng = np.random.default_rng(seed)
    idx = rng.integers(len(sm), size=(reps, len(sm)))
    boot = 1 - sm[idx].sum(1) / sb[idx].sum(1)
    return float(1 - sm.sum() / sb.sum()), float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))


def scores(res: pd.DataFrame, h: int, model: str) -> dict:
    y = res[f"y_{h}"].to_numpy()
    p, lo, hi = res[f"{model}|pred"].to_numpy(), res[f"{model}|lo"].to_numpy(), res[f"{model}|hi"].to_numpy()
    rng_pts = res[f"range_{h}"].to_numpy()
    slope, intercept = np.polyfit(p, y, 1)
    return {"rmse_log": float(np.sqrt(np.mean((y - p) ** 2))), "mae_points": float(np.mean(np.abs(np.exp(p) - rng_pts))),
            "r2": float(1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2)), "calibration_slope": float(slope), "calibration_intercept": float(intercept),
            "coverage_80": float(np.mean((y >= lo) & (y <= hi))), "interval_width_points": float(np.median(np.exp(hi) - np.exp(lo)))}
