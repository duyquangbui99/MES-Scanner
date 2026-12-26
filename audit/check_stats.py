"""Audit 3: statistical methodology and the random baseline, on MES development data and ES (the MES holdout is never read).

  a) stratum sizes behind each matched baseline, and how much of the random pool is itself made of events
  b) placebo calibration on REAL data: random pseudo-events must be flagged at about the nominal 5% rate
  c) is the volatility-expansion effect specific to the event, or the day it happens on? (same-day placebo)
  d) does it survive finer volatility matching? (deciles of relative ATR instead of three buckets)
  e) the multiple-testing ledger

    uv run python audit/check_stats.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import events as qe  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import research as rs  # noqa: E402
from quant import rules as qr  # noqa: E402

PERIODS = {"MES discovery": ("MES", "2019-05-01", "2023-12-31"), "MES validation": ("MES", "2024-01-01", "2026-03-24"), "ES 2010-19": ("ES", "2010-06-01", "2019-05-06")}


def prepare(ds, cfg):
    bars = qd.load_clean(ROOT / "data" / "clean", ds)[0]
    f = rs.add_research_columns(qr.add_columns(qf.build_features(bars, cfg, 5), 5))
    grid = rs.Grid(bars)
    ev, _ = rs.build_events(f, qe.detect(f, cfg), grid, cfg)
    pool = rs.build_pool(f, grid, cfg)
    for t in (ev, pool):
        t["range60"] = t["mu_60"] - t["md_60"]
    return ev, pool


def ratio_vs(ev, pool, key_ev, key_pool):
    base = pool.groupby(key_pool)["range60"].mean()
    return ev["range60"].to_numpy() / base.reindex(key_ev).to_numpy() - 1


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    data = {ds: prepare(ds, cfg) for ds in ("MES", "ES")}
    rng = np.random.default_rng(11)
    for period, (ds, lo, hi) in PERIODS.items():
        ev_all, pool_all = data[ds]
        ev = ev_all[(ev_all["trading_day"] >= lo) & (ev_all["trading_day"] <= hi)].reset_index(drop=True)
        pool = pool_all[(pool_all["trading_day"] >= lo) & (pool_all["trading_day"] <= hi)].reset_index(drop=True)
        print(f"\n================ {period}: {len(ev):,} events, {len(pool):,} random-entry candidates ================")

        # a) strata
        size = pool.groupby("key").size()
        ev_size = size.reindex(ev["key"]).fillna(0).to_numpy()
        print(f"strata used by events: {ev['key'].nunique()} of {pool['key'].nunique()}; pool rows behind an event's baseline: median {np.median(ev_size):.0f}, "
              f"events with < 30 behind them: {(ev_size < 30).mean():.1%}, with none: {(ev_size == 0).mean():.1%}")
        key_ev = set(zip(ev["trading_day"], ev["decision_mod"]))
        contaminated = np.fromiter(((d, m) in key_ev for d, m in zip(pool["trading_day"], pool["decision_mod"])), bool, len(pool))
        print(f"random pool rows that are themselves an event: {contaminated.mean():.1%}")

        # b) placebo calibration
        if period != "ES 2010-19":
            base = rs.baseline_table(pool)
            hits, rhits, trials = Counter(), 0, 150
            for k in range(trials):
                pe = pool.iloc[rng.choice(len(pool), 600, replace=False)].copy()
                pe["side"] = rng.choice([-1, 1], len(pe))
                eb = rs.attach_baseline(pe, base)
                t = rs.effect_tests(eb, reps=400, seed=k)
                for r in t.itertuples():
                    hits[r.test] += r.p < 0.05
                rr = rs.range_ratio(eb, 60)
                rhits += rs.cluster_stats(rr, pd.factorize(eb["trading_day"])[0], reps=400, seed=k)["p"] < 0.05
            rate = {k: v / trials for k, v in hits.items()}
            print(f"placebo false-positive rate at p<0.05 ({trials} sets of 600 random entries): " + ", ".join(f"{k} {v:.0%}" for k, v in rate.items()) + f"; range ratio {rhits / trials:.0%}")

        # c) same-day placebo and d) finer matching, for the volatility-expansion events
        for name in ("thrust_bar", "opening_gap"):
            e = ev[ev["event"] == name].reset_index(drop=True)
            if e.empty:
                continue
            codes = pd.factorize(e["trading_day"])[0]
            coarse = ratio_vs(e, pool, e["key"], pool["key"])
            by_day = pool.groupby("trading_day").indices
            pick = np.array([rng.choice(by_day[d]) if d in by_day else -1 for d in e["trading_day"]])
            same_day = pool.iloc[pick[pick >= 0]].reset_index(drop=True)
            sd_ratio = ratio_vs(same_day, pool, same_day["key"], pool["key"])
            edges = np.quantile(pool["atr_rel"], np.linspace(0, 1, 11)[1:-1])
            dec_pool = np.searchsorted(edges, pool["atr_rel"])
            dec_ev = np.searchsorted(edges, e["atr_rel"])
            k_pool = pool["time_bucket"].to_numpy() * 100 + dec_pool * 3 + (pool["trend_sign"].to_numpy() + 1)
            k_ev = e["time_bucket"].to_numpy() * 100 + dec_ev * 3 + (e["trend_sign"].to_numpy() + 1)
            fine = ratio_vs(e, pool.assign(k=k_pool), k_ev, pool.assign(k=k_pool)["k"])
            s = lambda x, c: rs.cluster_stats(x, c, reps=2000)
            a, b, c = s(coarse, codes), s(sd_ratio, pd.factorize(same_day["trading_day"])[0]), s(fine, codes)
            top = (dec_ev == 9).mean()
            print(f"{name:12s} n={len(e):4d} | expansion vs 3-bucket baseline {a['mean']:+.0%} [{a['lo']:+.0%},{a['hi']:+.0%}] | "
                  f"random bar SAME DAY {b['mean']:+.0%} [{b['lo']:+.0%},{b['hi']:+.0%}] | vs ATR-decile baseline {c['mean']:+.0%} [{c['lo']:+.0%},{c['hi']:+.0%}] | in top ATR decile: {top:.0%}")

    # e) multiple-testing ledger
    rows = [json.loads(l) for l in (ROOT / "experiments" / "log.jsonl").read_text().splitlines()]
    fam = Counter(r["name"].split(":")[0] for r in rows)
    print(f"\nexperiment log: {len(rows)} entries: {dict(fam)}")


if __name__ == "__main__":
    main()
