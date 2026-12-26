"""Event research: what does price do after each of eight events, against matched random entries? (No trades, no tuning, no model.)

    uv run python scripts/run_research.py

Periods, fixed in advance: MES discovery 2019-05..2023-12, MES validation 2024-01..2026-03-24, ES 2010-06..2019-05 (confirmation, a different
instrument and years nobody looked at). The MES holdout after 2026-03-24 is never loaded. A behaviour is DISCOVERED if its false-discovery-rate
q-value (Benjamini-Hochberg over all 88 behaviour tests of the period) is below 0.05 in the discovery period, REPLICATED if it has p < 0.05 with
the same sign in validation, CONFIRMED if also p < 0.05 with the same sign on ES. A behaviour is only worth a strategy if the tradable (net of
cost) result is also positive and repeatable. Every test and every breakdown cell is counted and logged.
Writes reports/research/ (summary.md, tests.csv, breakdowns.csv, events_<dataset>.parquet) and experiments/log.jsonl.
"""

from __future__ import annotations

import hashlib
import json
import sys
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
from quant import stats as st  # noqa: E402

OUT = ROOT / "reports" / "research"
MIN_EVENTS = 100
MES_COMMISSION = 0.5  # points: $2.50 a round trip; shown as a separate column, since commission is converted by hand per contract
PERIODS = {"MES discovery": ("MES", "2019-05-01", "2023-12-31"), "MES validation": ("MES", "2024-01-01", "2026-03-24"), "ES 2010-19": ("ES", "2010-06-01", "2019-05-06")}
TREND = {1: "with trend", -1: "against trend", 0: "flat trend"}
VOL = {0: "low vol", 1: "normal vol", 2: "high vol"}
RV = {0: "low volume", 1: "normal volume", 2: "high volume"}


def prepare(bars, cfg):
    f = rs.add_research_columns(qr.add_columns(qf.build_features(bars, cfg, 5), 5))
    grid = rs.Grid(bars)
    raw = qe.detect(f, cfg)
    ev, dropped = rs.build_events(f, raw, grid, cfg)
    pool = rs.build_pool(f, grid, cfg)
    return ev, pool, len(raw), dropped


def in_period(t, lo, hi):
    return t[(t["trading_day"] >= lo) & (t["trading_day"] <= hi)]


def breakdown_cells(eb, period):
    """Exploratory: the 60-minute and 15-minute directional effect by session time, volatility, relative volume and trend alignment."""
    rows = []
    time = pd.Series(np.select([eb["decision_mod"].between(lo, hi - 1) for _, lo, hi in rs.COARSE_TIMES], [n for n, _, _ in rs.COARSE_TIMES], "other"), index=eb.index)
    dims = {"session time": time, "volatility": eb["vol_bucket"].map(VOL), "relative volume": eb["rv_bucket"].map(RV),
            "trend": (eb["trend_sign"] * eb["side"]).map(TREND)}
    codes = pd.factorize(eb["trading_day"])[0]
    for dim, lab in dims.items():
        for name, idx in eb.groupby(lab).indices.items():
            if len(idx) < 30:
                continue
            for h in (15, 60):
                e = (eb[f"x_ret_{h}"] - eb[f"b_x_ret_{h}"]).to_numpy()[idx]
                r = rs.cluster_stats(e, codes[idx], reps=1000)
                rows.append({"period": period, "event": eb["event"].iloc[0], "dimension": dim, "group": name, "horizon": h, "n": len(idx),
                             "event_mean": float(eb[f"x_ret_{h}"].iloc[idx].mean()), "baseline_mean": float(eb[f"b_x_ret_{h}"].iloc[idx].mean()),
                             "effect": r["mean"], "lo": r["lo"], "hi": r["hi"], "p": r["p"]})
    return rows


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    cost = 2 * cfg.costs.slippage_ticks * cfg.instrument.tick  # slippage round trip, in points; commission is added separately
    code_sha = hashlib.sha256("".join((ROOT / p).read_text() for p in ("quant/events.py", "quant/research.py", "scripts/run_research.py")).encode()).hexdigest()[:10]
    OUT.mkdir(parents=True, exist_ok=True)
    data, tables, pools, counts = {}, {}, {}, {}
    for ds in ("MES", "ES"):
        bars = qd.load_clean(ROOT / "data" / "clean", ds)[0]
        if ds == "MES":
            assert bars["trading_day"].max() <= pd.Timestamp(PERIODS["MES validation"][2]), "the MES holdout must not be loaded"
        ev, pool, n_raw, dropped = prepare(bars, cfg)
        data[ds] = bars
        tables[ds], pools[ds], counts[ds] = ev, pool, (n_raw, dropped)
        ev.drop(columns=[c for c in ev.columns if c.startswith("b_")], errors="ignore").to_parquet(OUT / f"events_{ds}.parquet")
        print(f"{ds}: {len(ev):,} events ({dropped} dropped for missing conditions), {len(pool):,} candidate random entries")

    tests, cells, per_period = [], [], {}
    for period, (ds, lo, hi) in PERIODS.items():
        ev_p, pool_p = in_period(tables[ds], lo, hi), in_period(pools[ds], lo, hi)
        parts = []
        for event, e in ev_p.groupby("event"):
            mine = set(zip(e["trading_day"], e["decision_mod"]))  # this event's own bars are not part of its own baseline (finding 8)
            exclude = np.fromiter(((d, m) in mine for d, m in zip(pool_p["trading_day"], pool_p["decision_mod"])), bool, len(pool_p))
            parts.append(rs.attach_baseline(e, rs.baseline_table(pool_p, exclude=exclude)))
        eb = pd.concat(parts).sort_values(["decision", "event"], kind="stable").reset_index(drop=True)
        per_period[period] = (eb, pool_p)
        for event, g in eb.groupby("event"):
            if len(g) < MIN_EVENTS:
                continue
            g = g.reset_index(drop=True)
            b = rs.effect_tests(g).assign(family="behaviour")
            n = rs.net_tests(g, cost).assign(family="tradable")
            for t in (b, n):
                t["event"], t["period"] = event, period
            tests += [b, n]
            cells += breakdown_cells(g, period)
    T = pd.concat(tests, ignore_index=True)
    for (period, fam), idx in T.groupby(["period", "family"]).groups.items():
        T.loc[idx, "q"] = rs.bh_fdr(T.loc[idx, "p"].to_numpy())
    T["net_after_mes_commission"] = np.where(T["family"] == "tradable", T["mean"] - MES_COMMISSION, np.nan)
    T.to_csv(OUT / "tests.csv", index=False)
    C = pd.DataFrame(cells)
    C.to_csv(OUT / "breakdowns.csv", index=False)

    # ---- log every test (and the exploratory count) once per (test, config, code version)
    log = ROOT / "experiments" / "log.jsonl"
    seen = {(r["name"], r["config_sha"], r["data"].get("code")) for r in (json.loads(l) for l in log.read_text().splitlines())} if log.exists() else set()
    sig = {"code": code_sha, "note": "re-analysis of the same 88 hypotheses per period after the audit remediation, not new hypotheses", "mes_last_day": str(data["MES"]["trading_day"].max().date()), "es_last_day": str(data["ES"]["trading_day"].max().date())}
    for r in T.itertuples():
        name = f"research:{r.period}:{r.event}:{r.test}"
        if (name, cfg.sha, code_sha) not in seen:
            st.log_experiment(name, cfg, sig, {"family": r.family, "n": int(r.n), "mean": r.mean, "p": r.p, "q": r.q})
    st.log_experiment(f"research:exploratory_cells:{len(C)}", cfg, sig, {"cells": len(C), "note": "breakdowns are descriptive; none is a confirmatory test"}) if (f"research:exploratory_cells:{len(C)}", cfg.sha, code_sha) not in seen else None

    # ---- the report
    n_b = int((T["family"] == "behaviour").groupby([T["period"]]).sum().iloc[0])
    L = ["# Event research: eight events, matched random baselines, three periods", "",
         "**Assumption to check:** the request referred to 'the eight market events listed above' but the list did not arrive with the message. The eight are the five patterns specified "
         "earlier (sweep reversal, EMA 34 pullback, VWAP band rejection, FVG retest, previous-day break and retest) plus the opening-range breakout, the opening gap (>= 0.3%) "
         "and the thrust bar. Events are a registry in `quant/events.py`: replace any of them and rerun.", "",
         "Baseline: random 5-minute closes in the same half-hour, relative-ATR decile (three buckets where a decile has under 30) and 15m trend sign, "
         "EXCLUDING the event's own bars; 95% ranges and p-values resample whole weeks. "
         f"Entry reference: the open of the 1-minute bar after the event candle closes; decisions 8:30-14:00 CT (earlier on early-close days). Costs: {cost:.2f} pt slippage round trip (1 tick each way), commission shown "
         f"separately ({MES_COMMISSION} pt for MES). Points per contract. code `{code_sha}`, config `{cfg.sha}`. MES holdout (after 2026-03-24) never loaded.", "",
         "## Events found", ""]
    ct = pd.DataFrame({p: per_period[p][0].groupby("event").size() for p in PERIODS}).fillna(0).astype(int)
    L += [ct.to_markdown(), "", f"Candidate random entries per period: " + ", ".join(f"{p} {len(per_period[p][1]):,}" for p in PERIODS) + ".", ""]

    L += ["## Multiple-testing accounting", ""]
    acc = []
    for period in PERIODS:
        for fam in ("behaviour", "tradable"):
            s = T[(T["period"] == period) & (T["family"] == fam)]
            acc.append({"period": period, "family": fam, "tests": len(s), "expected p<0.05 by chance": round(0.05 * len(s), 1), "observed p<0.05": int((s["p"] < 0.05).sum()), "q<0.05": int((s["q"] < 0.05).sum())})
    L += [pd.DataFrame(acc).to_markdown(index=False), "",
          f"Every test is two-sided. Breakdown cells ({len(C)}) are exploratory and are not counted as evidence.", ""]

    B = T[T["family"] == "behaviour"]
    wide = B.pivot_table(index=["event", "test"], columns="period", values=["mean", "p", "q", "n"]).reindex(columns=PERIODS.keys(), level=1)
    disc, val, es = "MES discovery", "MES validation", "ES 2010-19"
    flat = pd.DataFrame({"n(disc)": wide[("n", disc)], "effect(disc)": wide[("mean", disc)], "p(disc)": wide[("p", disc)], "q(disc)": wide[("q", disc)],
                         "effect(val)": wide[("mean", val)], "p(val)": wide[("p", val)], "effect(ES)": wide[("mean", es)], "p(ES)": wide[("p", es)]})
    same = lambda a, b: np.sign(a) == np.sign(b)
    flat["discovered"] = flat["q(disc)"] < 0.05
    flat["replicated"] = flat["discovered"] & (flat["p(val)"] < 0.05) & same(flat["effect(disc)"], flat["effect(val)"])
    flat["confirmed"] = flat["replicated"] & (flat["p(ES)"] < 0.05) & same(flat["effect(disc)"], flat["effect(ES)"])
    L += ["## Behaviour: does the event move price differently from a matched random entry? (effect = event minus baseline, directional points; "
          "first-passage effect = change in P(+X first) - P(-X first))", "",
          f"discovered (q<0.05): {int(flat['discovered'].sum())} of {len(flat)}; replicated in validation: {int(flat['replicated'].sum())}; confirmed on ES: {int(flat['confirmed'].sum())}", "",
          "Smallest discovery p-values:", flat.sort_values("p(disc)").head(15).round(4).to_markdown(), ""]

    N = T[T["family"] == "tradable"]
    nw = N.pivot_table(index=["event", "test"], columns="period", values=["mean", "lo", "p"]).reindex(columns=PERIODS.keys(), level=1)
    net = pd.DataFrame({"net(disc)": nw[("mean", disc)], "lo(disc)": nw[("lo", disc)], "net(val)": nw[("mean", val)], "lo(val)": nw[("lo", val)], "net(ES)": nw[("mean", es)], "lo(ES)": nw[("lo", es)]})
    net["positive in all three"] = (net[["net(disc)", "net(val)", "net(ES)"]] > 0).all(axis=1)
    net["CI above 0 in all three"] = (net[["lo(disc)", "lo(val)", "lo(ES)"]] > 0).all(axis=1)
    L += ["## Tradable outcomes after slippage (net points per trade; lo = 95% range's lower end; a time exit after h minutes, or a +/-X bracket)", "",
          f"positive after slippage in all three periods: {int(net['positive in all three'].sum())} of {len(net)}; with the 95% range above zero in all three: {int(net['CI above 0 in all three'].sum())}. "
          f"Subtract {MES_COMMISSION} pt more for MES commission.", "",
          "Best discovery results:", net.sort_values("net(disc)", ascending=False).head(12).round(3).to_markdown(), ""]

    disc_eb, disc_pool = per_period[disc]
    rows = []
    for event, g in disc_eb.groupby("event"):
        mine = set(zip(g["trading_day"], g["decision_mod"]))
        others = disc_pool[[(d, m) not in mine for d, m in zip(disc_pool["trading_day"], disc_pool["decision_mod"])]]
        draws = rs.random_baseline_draws(g.reset_index(drop=True), others)
        for h in (5, 15, 30, 60):
            col = f"x_ret_{h}"
            rows.append({"event": event, "horizon": h, "events": len(g), "event mean": g[col].mean(), "random mean": draws[col].mean(), "random sd": draws[col].std(), "percentile vs random": float((draws[col] <= g[col].mean()).mean())})
    L += ["## Against 200 matched random-entry draws (discovery period; directional points)", pd.DataFrame(rows).round(3).to_markdown(index=False), ""]

    fp = []
    for event, g in disc_eb.groupby("event"):
        for x in rs.LEVELS:
            fp.append({"event": event, "X": x, "P(+X first)": g[f"fav_{x}"].mean(), "base": g[f"b_fav_{x}"].mean(), "P(-X first)": g[f"adv_{x}"].mean(), "base ": g[f"b_adv_{x}"].mean(),
                       "both in one bar": g[f"both_{x}"].mean(), "neither in 60 min": 1 - g[f"fav_{x}"].mean() - g[f"adv_{x}"].mean() - g[f"both_{x}"].mean()})
    L += ["## First-passage within 60 minutes (discovery period; favourable = the event's implied direction)", pd.DataFrame(fp).round(3).to_markdown(index=False), ""]

    ex = []
    for event, g in disc_eb.groupby("event"):
        for w in (30, 60):
            ex.append({"event": event, "window": w, "MFE": g[f"mfe_{w}"].mean(), "MFE base": g[f"b_mfe_{w}"].mean(), "MAE": g[f"mae_{w}"].mean(), "MAE base": g[f"b_mae_{w}"].mean()})
    L += ["## MFE and MAE (discovery period, points; MAE is the adverse excursion as a positive number)", pd.DataFrame(ex).round(2).to_markdown(index=False), ""]

    rep = C[(C["period"] == disc) & (C["p"] < 0.01)].merge(C[C["period"] == val][["event", "dimension", "group", "horizon", "effect", "p"]], on=["event", "dimension", "group", "horizon"], suffixes=("", "_val"))
    rep = rep[(np.sign(rep["effect"]) == np.sign(rep["effect_val"])) & (rep["p_val"] < 0.05)]
    L += ["## Exploratory breakdowns", f"{len(C)} cells were examined (session time, volatility, relative volume, trend; 15 and 60 minutes), all in `breakdowns.csv`. "
          f"Cells with p<0.01 in discovery that also have p<0.05 with the same sign in validation: {len(rep)} (expect about {0.01 * 0.05 * len(C) / 2:.1f} by chance, a rough guide).", ""]
    if len(rep):
        L += [rep[["event", "dimension", "group", "horizon", "n", "effect", "p", "effect_val", "p_val"]].round(3).to_markdown(index=False), ""]

    cand = flat[flat["confirmed"]]
    tradable_cand = net[net["CI above 0 in all three"]]
    L += ["## Verdict", f"- behaviours discovered / replicated / confirmed: {int(flat['discovered'].sum())} / {int(flat['replicated'].sum())} / {int(flat['confirmed'].sum())} of {len(flat)} tests",
          f"- tradable results positive after costs with the range above zero in all three periods: {len(tradable_cand)} of {len(net)}",
          "- candidates for a strategy: " + (", ".join(f"{a}/{b}" for a, b in cand.index) if len(cand) else "none")]
    (OUT / "summary.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
