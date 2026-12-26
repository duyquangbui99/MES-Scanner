"""Audit 4: can volatility and market regime be predicted better than simple historical baselines? (MES development data and ES; the MES
holdout is never read.) Walk-forward by calendar year: each test year is predicted by a model fitted only on earlier years.

Intraday: the log of the next 60 minutes' price range after a 5-minute close (8:35-14:00 CT), against the same time slot's average over the
previous 20 sessions. Daily: the log of the day's 8:30-15:00 range, and the day's trend efficiency |close - open| / range, against simple
historical baselines, using only what is known at 8:30.

    uv run python audit/vol_predictability.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import config as qc  # noqa: E402
from quant import daily as qd2  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import events as qe  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import research as rs  # noqa: E402
from quant import rules as qr  # noqa: E402

TICK = 0.25


def skill(y, pred, base, days, reps=2000, seed=3):
    """Out-of-sample skill = 1 - SSE(model) / SSE(baseline), with a 95% range resampling whole days."""
    e_m, e_b = (y - pred) ** 2, (y - base) ** 2
    _, inv = np.unique(days, return_inverse=True)
    sm, sb = np.bincount(inv, e_m), np.bincount(inv, e_b)
    rng = np.random.default_rng(seed)
    idx = rng.integers(len(sm), size=(reps, len(sm)))
    boot = 1 - sm[idx].sum(1) / sb[idx].sum(1)
    return 1 - sm.sum() / sb.sum(), np.percentile(boot, 2.5), np.percentile(boot, 97.5)


def walk_forward(t, feats, target, first_year, model=LinearRegression, min_train=1000):
    out = pd.Series(np.nan, index=t.index)
    for y in sorted(set(t["year"][t["year"] >= first_year])):
        tr, te = t["year"] < y, t["year"] == y
        if tr.sum() < min_train:
            continue
        m = model().fit(t.loc[tr, feats].to_numpy(), t.loc[tr, target].to_numpy())
        out[te] = m.predict(t.loc[te, feats].to_numpy())
    return out


def intraday(bars, cfg, ds):
    f = qr.add_columns(qf.build_features(bars, cfg, 5), 5)
    g = f.groupby("segment")
    f["rng12"] = g["h"].transform(lambda s: s.rolling(12, min_periods=6).max()) - g["l"].transform(lambda s: s.rolling(12, min_periods=6).min())
    f = rs.add_research_columns(f)
    grid = rs.Grid(bars)
    pool = rs.build_pool(f, grid, cfg)
    ev = qe.detect(f, cfg)
    thrust = set(zip(ev.loc[ev["event"] == "thrust_bar", "trading_day"], ev.loc[ev["event"] == "thrust_bar", "decision"]))
    mod = qf.minute_of_day(bars.index)
    last = pd.Series(mod, index=bars.index)[(mod >= 510) & (mod < 960)].groupby(bars["trading_day"].to_numpy()[(mod >= 510) & (mod < 960)]).max()
    early = set(last.index[last < 900])
    p = pool[(pool["decision_mod"] >= 515) & ~pool["trading_day"].isin(early)].copy()
    p["range60"] = (p["mu_60"] - p["md_60"]).clip(lower=TICK)
    slot = p.pivot_table(index="trading_day", columns="decision_mod", values="range60", aggfunc="first")
    hist = slot.rolling(20, min_periods=10).mean().shift(1).stack()
    p["slot_hist"] = hist.reindex(pd.MultiIndex.from_arrays([p["trading_day"], p["decision_mod"]])).to_numpy()
    p["y"] = np.log(p["range60"])
    p["x_slot"] = np.log(p["slot_hist"])
    p["x_atr"] = np.log(p["atr"].clip(lower=TICK))
    p["x_rng12"] = np.log(p["rng12"].clip(lower=TICK))
    p["x_prev"] = np.log((p["pdh"] - p["pdl"]).clip(lower=TICK))
    p["x_on"] = np.log((p["onh"] - p["onl"]).clip(lower=TICK))
    p["x_rv"] = np.log(p["rel_vol"].clip(lower=0.05))
    p["x_gapabs"] = (p["gap"].abs() / p["prev_rth_close"] * 100)
    p["gap_day"] = (p["x_gapabs"] >= 0.3).astype(float)
    p["thrust"] = [float((d, a) in thrust) for d, a in zip(p["trading_day"], p["avail"])]
    for b in range(1, 11):
        p[f"tb{b}"] = (p["time_bucket"] == b).astype(float)
    p["year"] = p["trading_day"].dt.year
    p = p.dropna(subset=["y", "x_slot", "x_atr", "x_rng12", "x_prev", "x_on", "x_rv", "x_gapabs"]).reset_index(drop=True)
    tb = [f"tb{b}" for b in range(1, 11)]
    models = {
        "M0 same-slot 20-session average (historical baseline)": ["x_slot"],
        "M1 + current 5m ATR": ["x_slot", "x_atr"],
        "M2 + last hour's range, yesterday's range, overnight range, relative volume, time of day": ["x_slot", "x_atr", "x_rng12", "x_prev", "x_on", "x_rv"] + tb,
        "M3 + opening gap size, gap-day flag, thrust-bar flag": ["x_slot", "x_atr", "x_rng12", "x_prev", "x_on", "x_rv"] + tb + ["x_gapabs", "gap_day", "thrust"],
    }
    first = int(p["year"].min()) + 1
    preds = {k: walk_forward(p, v, "y", first) for k, v in models.items()}
    test = preds[list(models)[0]].notna()
    y, days = p.loc[test, "y"].to_numpy(), p.loc[test, "trading_day"].to_numpy()
    base = preds[list(models)[0]][test].to_numpy()
    mean_only = np.full(len(y), p.loc[~test, "y"].mean() if (~test).any() else y.mean())
    print(f"\n--- {ds} intraday: log 60-minute range, {test.sum():,} out-of-sample 5m closes, test years {first}-{int(p['year'].max())} ---")
    for k in models:
        pr = preds[k][test].to_numpy()
        s0 = skill(y, pr, mean_only, days)
        s1 = skill(y, pr, base, days)
        print(f"{k:95s} R2 vs a constant {s0[0]:.3f} | skill vs M0 {s1[0]:+.3f} [{s1[1]:+.3f},{s1[2]:+.3f}]")
    for k in list(models)[2:]:
        resid = (y - preds[k][test].to_numpy())  # log residual: 0 on average when the model is unbiased
        print(f"   {k[:2]} mean log residual on all rows: {resid.mean():+.3f}")
        for flag in ("thrust", "gap_day"):
            m = p.loc[test, flag].to_numpy() == 1
            r = rs.cluster_stats(resid[m], days[m], reps=2000)
            print(f"   {k[:2]} range left unexplained on {flag:8s} rows ({m.sum():5d}): {np.exp(r['mean']) - 1:+.1%} [{np.exp(r['lo']) - 1:+.1%},{np.exp(r['hi']) - 1:+.1%}]  (0 = fully predicted)")


def daily(bars, cfg, ds):
    d = qd2.daily_table(bars, cfg)
    d = d[d["range"] > 0].copy()
    d["y"] = np.log(d["range"])
    d["E"] = (d["rth_pts"].abs() / (d["rth_h"] - d["rth_l"])).clip(0, 1)
    lr = np.log(d["range"])
    d["x_m20"] = lr.rolling(20, min_periods=15).mean().shift()
    d["x_prev"] = lr.shift()
    d["x_m5"] = lr.rolling(5, min_periods=4).mean().shift()
    d["x_on"] = np.log(d["on_range"].clip(lower=1e-5))
    d["x_gap"] = d["gap"].abs() * 100
    d["x_gapz"] = (d["gap"].abs() / d["vol20"])
    d["x_onz"] = d["on_range"] / d["vol20"]
    d["x_Eprev"] = d["E"].shift()
    d["x_onpos"] = (d["on_pos"] - 0.5).abs()
    for k in range(1, 5):
        d[f"dow{k}"] = (d.index.day_of_week == k).astype(float)
    d["year"] = d.index.year
    d = d.dropna(subset=["y", "x_m20", "x_prev", "x_m5", "x_on", "x_gap", "x_gapz", "x_onz", "x_Eprev", "x_onpos"]).copy()
    d["trading_day"] = d.index
    first = int(d["year"].min()) + 2
    vol_models = {"historical 20-day average (baseline)": ["x_m20"], "HAR: yesterday, 5-day, 20-day": ["x_m20", "x_m5", "x_prev"],
                  "HAR + overnight range and gap (known at 8:30)": ["x_m20", "x_m5", "x_prev", "x_on", "x_gap"]}
    pr = {k: walk_forward(d, v, "y", first, min_train=250) for k, v in vol_models.items()}
    test = pr[list(vol_models)[0]].notna()
    y, days = d.loc[test, "y"].to_numpy(), d.index[test].to_numpy()
    base = pr[list(vol_models)[0]][test].to_numpy()
    print(f"\n--- {ds} daily: log RTH range, {test.sum()} out-of-sample days ---")
    for k in vol_models:
        s = skill(y, pr[k][test].to_numpy(), base, days)
        r2 = 1 - ((y - pr[k][test].to_numpy()) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        print(f"{k:50s} R2 {r2:.3f} | skill vs the 20-day average {s[0]:+.3f} [{s[1]:+.3f},{s[2]:+.3f}]")
    feats = ["x_gapz", "x_onz", "x_Eprev", "x_onpos", "dow1", "dow2", "dow3", "dow4"]
    pe = walk_forward(d, feats, "E", first, min_train=250)
    hist = d["E"].expanding().mean().shift()
    m = pe.notna() & hist.notna()
    s = skill(d.loc[m, "E"].to_numpy(), pe[m].to_numpy(), hist[m].to_numpy(), d.index[m].to_numpy())
    d["trend_day"] = (d["E"] >= 0.5).astype(int)
    pc = pd.Series(np.nan, index=d.index)
    for yr in sorted(set(d["year"][d["year"] >= first])):
        tr, te = d["year"] < yr, d["year"] == yr
        clf = LogisticRegression(max_iter=1000).fit(d.loc[tr, feats], d.loc[tr, "trend_day"])
        pc[te] = clf.predict_proba(d.loc[te, feats])[:, 1]
    mm = pc.notna()
    auc = roc_auc_score(d.loc[mm, "trend_day"], pc[mm])
    print(f"trend efficiency |close-open|/range from 8:30 information: skill vs its historical mean {s[0]:+.3f} [{s[1]:+.3f},{s[2]:+.3f}]; "
          f"trend days (efficiency >= 0.5, {d.loc[mm, 'trend_day'].mean():.0%} of days): AUC {auc:.3f} (0.5 = no better than chance)")


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    for ds in ("MES", "ES"):
        bars = qd.load_clean(ROOT / "data" / "clean", ds)[0]
        intraday(bars, cfg, ds)
        daily(bars, cfg, ds)


if __name__ == "__main__":
    main()
