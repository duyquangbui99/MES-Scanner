"""Phase B (research only): forecast the next 15, 30 and 60 minutes' MES price range, CatBoost against three simple baselines.

    uv run python scripts/run_vol_model.py

MES development data only (2019-05 .. 2026-03-24); the spent holdout is never read. Walk-forward by calendar year: each test year (2021 on) is
forecast by models fitted only on earlier years, with the last 20% of the training days held back for early stopping and the 80% interval.
Model parameters are fixed in quant/volmodel.py and were not tuned on these results. Writes reports/volmodel/ and logs to experiments/log.jsonl.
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
from quant import research as rs  # noqa: E402
from quant import stats as st  # noqa: E402
from quant import volmodel as vm  # noqa: E402

OUT = ROOT / "reports" / "volmodel"
TEST_YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
MODELS = ["time-of-day average", "ATR", "HAR-style", "CatBoost"]
REGIME = {0: "low vol", 1: "normal vol", 2: "high vol"}
TIMES = [("open 8:35-9:30", 515, 570), ("morning 9:30-11:00", 570, 660), ("midday 11:00-13:00", 660, 780), ("afternoon 13:00-14:00", 780, 840)]


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    code_sha = hashlib.sha256("".join((ROOT / p).read_text() for p in ("quant/volmodel.py", "scripts/run_vol_model.py")).encode()).hexdigest()[:10]
    OUT.mkdir(parents=True, exist_ok=True)
    bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    assert bars["trading_day"].max() <= pd.Timestamp("2026-03-24"), "development data only"
    frame = vm.build_vol_frame(bars, cfg, ROOT / "config" / "news_events.yaml")
    L = ["# Volatility forecast: next 15, 30 and 60 minutes' MES range (research only)", "",
         f"MES development data {frame['trading_day'].min().date()} to {frame['trading_day'].max().date()}; forecasts at 5-minute closes 8:35-14:00 CT. "
         f"Walk-forward: test years {TEST_YEARS[0]}-{TEST_YEARS[-1]} (2026 = January to 24 March), each forecast by models fitted on earlier years only. "
         "Target: log of the range (highest high - lowest low) over the horizon. Skill = reduction in squared error against a baseline, "
         f"95% range from resampling whole weeks. Intervals: 80%, from residual quantiles on the last 20% of the training days. code `{code_sha}`.", ""]
    all_res, summary = {}, []
    for h in vm.HORIZONS:
        res = vm.walk_forward(frame, h, TEST_YEARS)
        res.to_parquet(OUT / f"oos_{h}.parquet")
        all_res[h] = res
        weeks = pd.DatetimeIndex(res["trading_day"]).to_period("W").astype(str).to_numpy()
        y = res[f"y_{h}"].to_numpy()
        rows = []
        for m in MODELS:
            s = vm.scores(res, h, m)
            sk = {b: vm.skill(y, res[f"{m}|pred"].to_numpy(), res[f"{b}|pred"].to_numpy(), weeks) for b in MODELS[:3] if b != m}
            rows.append({"model": m, **{k: round(v, 3) for k, v in s.items()},
                         **{f"skill vs {b}": f"{v[0]:+.3f} [{v[1]:+.3f},{v[2]:+.3f}]" for b, v in sk.items()}})
            summary.append({"h": h, "model": m, **s, **{f"skill_vs_{b}": v[0] for b, v in sk.items()}, **{f"skill_lo_vs_{b}": v[1] for b, v in sk.items()}})
        L += [f"## {h} minutes ({len(res):,} out-of-sample forecasts)", pd.DataFrame(rows).set_index("model").to_markdown(), ""]

        # regimes, time of day and years: CatBoost against the HAR-style model, and each model's interval coverage
        reg = []
        for dim, groups in (("volatility", [(REGIME[k], res["vol_bucket"] == k) for k in (0, 1, 2)]),
                            ("time of day", [(n, (res["decision_mod"] >= lo) & (res["decision_mod"] < hi)) for n, lo, hi in TIMES]),
                            ("year", [(str(yv), res["year"] == yv) for yv in TEST_YEARS])):
            for name, mask in groups:
                m = mask.to_numpy()
                if m.sum() < 200:
                    continue
                sk = vm.skill(y[m], res.loc[m, "CatBoost|pred"].to_numpy(), res.loc[m, "HAR-style|pred"].to_numpy(), weeks[m])
                cov = {f"80% coverage {mm}": round(float(np.mean((y[m] >= res.loc[m, f"{mm}|lo"]) & (y[m] <= res.loc[m, f"{mm}|hi"]))), 3) for mm in ("HAR-style", "CatBoost")}
                bias = {f"bias {mm}": round(float(np.mean(y[m] - res.loc[m, f"{mm}|pred"])), 3) for mm in ("HAR-style", "CatBoost")}
                reg.append({"by": dim, "group": name, "n": int(m.sum()), "CatBoost skill vs HAR": f"{sk[0]:+.3f} [{sk[1]:+.3f},{sk[2]:+.3f}]", **cov, **bias})
        L += [f"By regime, time of day and year ({h} minutes; bias = mean of realized minus forecast log range, 0 = unbiased):",
              pd.DataFrame(reg).set_index(["by", "group"]).to_markdown(), ""]

    # calibration (reliability) at 30 minutes
    res = all_res[30]
    rel = []
    for m in ("HAR-style", "CatBoost"):
        dec = pd.qcut(res[f"{m}|pred"], 10, labels=False)
        g = res.groupby(dec)
        rel.append(pd.DataFrame({"model": m, "decile": range(1, 11), "forecast range (pts)": np.exp(g[f"{m}|pred"].mean()).round(2).to_numpy(),
                                 "realized median range (pts)": g["range_30"].median().round(2).to_numpy(), "n": g.size().to_numpy()}))
    L += ["## Calibration at 30 minutes: forecast deciles against what happened",
          "Forecast = exp(mean forecast log range), comparable to the median realized range.", "", pd.concat(rel).set_index(["model", "decile"]).to_markdown(), ""]

    # what CatBoost leans on (the last fold, 30 minutes)
    last = frame[frame["year"] < TEST_YEARS[-1]].dropna(subset=vm.HAR(30) + ["y_30"])
    model, _ = vm.fit_with_interval(vm.Boost(vm.features_for(30)), last, "y_30")
    imp = pd.Series(model.model.get_feature_importance(), index=vm.features_for(30)).sort_values(ascending=False)
    L += ["## CatBoost feature importance (30 minutes, model trained on 2019-2025)", imp.round(1).to_frame("importance").to_markdown(), ""]

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, h in zip(axes, vm.HORIZONS):
        r = all_res[h]
        for m in ("time-of-day average", "HAR-style", "CatBoost"):
            dec = pd.qcut(r[f"{m}|pred"], 10, labels=False)
            g = r.groupby(dec)
            ax.plot(np.exp(g[f"{m}|pred"].mean()), g[f"range_{h}"].median(), marker="o", ms=3, lw=1, label=m)
        lim = [r[f"range_{h}"].quantile(0.02), r[f"range_{h}"].quantile(0.98)]
        ax.plot(lim, lim, color="grey", lw=0.6, ls="--")
        ax.set_xscale("log"), ax.set_yscale("log")
        ax.set_title(f"{h} minutes: forecast vs realized (deciles)", fontsize=9)
        ax.set_xlabel("forecast range, points"), ax.set_ylabel("median realized range, points")
        ax.legend(fontsize=7)
        ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(OUT / "calibration.png", dpi=110)
    plt.close(fig)
    L += ["![calibration](calibration.png)", ""]

    log = ROOT / "experiments" / "log.jsonl"
    seen = {(r["name"], r["data"].get("code")) for r in (json.loads(l) for l in log.read_text().splitlines())}
    for s in summary:
        name = f"volmodel:dev:{s['h']}m:{s['model']}"
        if (name, code_sha) not in seen:
            st.log_experiment(name, cfg, {"code": code_sha, "test_years": TEST_YEARS}, {k: v for k, v in s.items() if k not in ("h", "model")})
    (OUT / "report.md").write_text("\n".join(L))
    pd.DataFrame(summary).to_csv(OUT / "summary.csv", index=False)
    print("\n".join(L))


if __name__ == "__main__":
    main()
