"""Pre-registration v2 (preregistration/vol_model_v2.md): frozen volatility forecasts on fresh MES data.

    uv run python scripts/test_vol_model.py --freeze                       # train on development data and save the models (before registering)
    uv run python scripts/test_vol_model.py --dry                          # code check on development data (in-sample, nothing logged)
    uv run python scripts/test_vol_model.py --register                     # once: log the hashes of the spec, the code and the saved models
    uv run python scripts/test_vol_model.py --evaluate --interim           # descriptive report on the fresh sessions so far (not decisive)
    uv run python scripts/test_vol_model.py --evaluate                     # the decisive run, once 250 fresh sessions exist

Fresh data: download MES bars after 2026-12-24 into data/raw with scripts/fetch_databento.py (--start 2026-12-25). This script rebuilds the
continuous series from data/raw itself with the frozen pipeline; it does not touch the development and holdout files.
"""

from __future__ import annotations

import argparse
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
from quant import stats as st  # noqa: E402
from quant import volmodel as vm  # noqa: E402

PREREG = "vol_model_v2"
MODEL_DIR = ROOT / "models" / "vol_v2"
DEV_END = pd.Timestamp("2026-03-24")
FRESH_AFTER = pd.Timestamp("2026-12-24")
SESSIONS = 250
INTERIM = (60, 125)
ALPHA = 0.025  # each hypothesis at 97.5%, both together at 95%
CODE = ["preregistration/vol_model_v2.md", "scripts/test_vol_model.py", "quant/volmodel.py", "quant/features.py", "quant/rules.py", "quant/research.py",
        "quant/calendar.py", "quant/data.py", "quant/events.py", "quant/setups.py", "quant/user_rules.py", "config/baseline_points.yaml", "config/news_events.yaml"]
EVENTS = ROOT / "config" / "news_events.yaml"
LOG = ROOT / "experiments" / "log.jsonl"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def hashes() -> dict[str, str]:
    files = [ROOT / p for p in CODE] + sorted(MODEL_DIR.glob("*"))
    return {str(p.relative_to(ROOT)): sha(p) for p in files}


def log_rows() -> list[dict]:
    return [json.loads(l) for l in LOG.read_text().splitlines()] if LOG.exists() else []


def registered() -> bool:
    return any(r["name"] == f"prereg:{PREREG}:registered" for r in log_rows())


def freeze(cfg) -> None:
    if registered():
        sys.exit("already registered; a change is a new pre-registration (v3)")
    bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    assert bars["trading_day"].max() <= DEV_END
    frame = vm.build_vol_frame(bars, cfg, EVENTS)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    meta = {"trained_on": [str(frame["trading_day"].min().date()), str(frame["trading_day"].max().date())], "rows": len(frame), "horizons": {}}
    for h in vm.HORIZONS:
        train = frame.dropna(subset=vm.HAR(h) + [f"y_{h}"])
        meta["horizons"][str(h)] = {}
        for name, m in vm.model_set(h).items():
            m, q = vm.fit_with_interval(m, train, f"y_{h}")
            entry = {"interval": list(q), "cols": m.cols}
            if isinstance(m, vm.Boost):
                path = MODEL_DIR / f"catboost_{h}m.cbm"
                m.model.save_model(str(path))
                entry["file"], entry["iterations"] = path.name, int(m.model.tree_count_)
            else:
                entry["beta"] = m.beta.tolist()
            meta["horizons"][str(h)][name] = entry
    (MODEL_DIR / "models.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps({"saved": sorted(p.name for p in MODEL_DIR.glob("*")), "trained_on": meta["trained_on"]}, indent=1))


def register(cfg) -> None:
    if registered():
        sys.exit("already registered")
    if not (MODEL_DIR / "models.json").exists():
        sys.exit("no saved models: run --freeze first")
    meta = json.loads((MODEL_DIR / "models.json").read_text())
    st.log_experiment(f"prereg:{PREREG}:registered", cfg, {"trained_on": meta["trained_on"]}, {"hashes": hashes(), "sessions": SESSIONS, "alpha": ALPHA})
    print(json.dumps({"registered": hashes()}, indent=1))


def load_models():
    from catboost import CatBoostRegressor

    meta = json.loads((MODEL_DIR / "models.json").read_text())
    models = {}
    for h, by in meta["horizons"].items():
        for name, e in by.items():
            if "file" in e:
                m = vm.Boost(e["cols"])
                m.model = CatBoostRegressor()
                m.model.load_model(str(MODEL_DIR / e["file"]))
            else:
                m = vm.Linear(e["cols"])
                m.beta = np.array(e["beta"])
            models[(int(h), name)] = (m, tuple(e["interval"]))
    return models


def evaluate(cfg, interim: bool, dry: bool, window: str) -> None:
    rows = log_rows()
    reg = [r for r in rows if r["name"] == f"prereg:{PREREG}:registered"]
    if not dry:
        if not reg:
            sys.exit("not registered: run --freeze first")
        if reg[-1]["results"]["hashes"] != hashes():
            sys.exit("the registered files changed: " + str([f for f, h in hashes().items() if reg[-1]["results"]["hashes"].get(f) != h]))
        if not interim and any(r["name"] == f"prereg:{PREREG}:result:{window}" for r in rows):
            sys.exit(f"window '{window}' was already judged; one decisive run per window")
    models = load_models()
    if dry:
        bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
        days = sorted(bars["trading_day"].unique())[-60:]  # in-sample: only proves the code runs
    else:
        raw = qd.load_raw(ROOT / "data" / "raw", "MES")
        bars, _, _ = qd.continuous(raw, "MES", qd.DEFAULT_ROLL["MES"])
        bars = qd.flag_degraded(bars, json.loads((ROOT / "data" / "degraded_days.json").read_text())["days"])
        fresh = sorted(d for d in bars["trading_day"].unique() if d > FRESH_AFTER)
        if len(fresh) < SESSIONS and not interim:
            sys.exit(f"only {len(fresh)} of {SESSIONS} fresh sessions so far: use --interim for a descriptive report")
        days = fresh if interim else fresh[:SESSIONS]
        if not days:
            sys.exit("no fresh sessions yet")
    frame = vm.build_vol_frame(bars[bars["trading_day"] <= days[-1]], cfg, EVENTS)
    frame = frame[frame["trading_day"].isin(days)]
    out = [f"# Pre-registration v2, window '{window}': {len(days)} sessions, {days[0].date()} to {days[-1].date()}" + (" (DRY RUN, in-sample)" if dry else " (INTERIM, descriptive)" if interim else ""), ""]
    verdict = {}
    for h in vm.HORIZONS:
        f = frame.dropna(subset=vm.HAR(h) + [f"y_{h}"]).reset_index(drop=True)
        w = pd.DatetimeIndex(f["trading_day"]).to_period("W").astype(str).to_numpy()
        res = f[["trading_day", "decision_mod", "vol_bucket", f"y_{h}", f"range_{h}"]].copy()
        for name in ("time-of-day average", "ATR", "HAR-style", "CatBoost"):
            m, (qlo, qhi) = models[(h, name)]
            p = m.predict(f)
            res[f"{name}|pred"], res[f"{name}|lo"], res[f"{name}|hi"] = p, p + qlo, p + qhi
        y = res[f"y_{h}"].to_numpy()
        s = vm.scores(res, h, "CatBoost")
        sk = {b: vm.skill(y, res["CatBoost|pred"].to_numpy(), res[f"{b}|pred"].to_numpy(), w) for b in ("time-of-day average", "ATR", "HAR-style")}
        sk975 = {b: _skill_at(y, res["CatBoost|pred"].to_numpy(), res[f"{b}|pred"].to_numpy(), w) for b in ("time-of-day average", "HAR-style")}
        out += [f"## {h} minutes: {len(res):,} forecasts", f"CatBoost: {json.dumps({k: round(v, 3) for k, v in s.items()})}",
                *[f"- skill vs {b}: {v[0]:+.3f} (95% range {v[1]:+.3f} to {v[2]:+.3f})" for b, v in sk.items()], ""]
        if h == 30:
            h1 = sk975["time-of-day average"][1] > 0 and 0.75 <= s["coverage_80"] <= 0.85 and 0.9 <= s["calibration_slope"] <= 1.1
            h2 = sk975["HAR-style"][1] > 0
            verdict = {"H1 usable forecast": bool(h1), "H2 beats HAR-style": bool(h2), "skill_vs_tod_975_low": sk975["time-of-day average"][1],
                       "skill_vs_har_975_low": sk975["HAR-style"][1], "coverage_80": s["coverage_80"], "calibration_slope": s["calibration_slope"]}
    label = "decisive" if not (interim or dry) else "descriptive only"
    out += ["## Hypotheses (30 minutes, " + label + ")", *[f"- {k}: {v}" for k, v in verdict.items()]]
    text = "\n".join(out)
    print(text)
    if dry:
        print("\n(dry run: nothing written or logged)")
        return
    name = f"prereg:{PREREG}:{'interim' if interim else 'result'}:{window}"
    (ROOT / "reports" / "volmodel" / f"{PREREG}_{window}{'_interim_' + str(len(days)) if interim else ''}.md").write_text(text)
    st.log_experiment(name, cfg, {"sessions": len(days), "first": str(days[0].date()), "last": str(days[-1].date())}, verdict)


def _skill_at(y, pred, base, weeks, reps=4000, seed=3):
    e_m, e_b = (y - pred) ** 2, (y - base) ** 2
    _, inv = np.unique(weeks, return_inverse=True)
    sm, sb = np.bincount(inv, e_m), np.bincount(inv, e_b)
    idx = np.random.default_rng(seed).integers(len(sm), size=(reps, len(sm)))
    boot = 1 - sm[idx].sum(1) / sb[idx].sum(1)
    return float(1 - sm.sum() / sb.sum()), float(np.percentile(boot, 100 * ALPHA / 2)), float(np.percentile(boot, 100 * (1 - ALPHA / 2)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--evaluate", action="store_true")
    ap.add_argument("--interim", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--window", default="forward-1")
    args = ap.parse_args()
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    if args.freeze:
        freeze(cfg)
    elif args.register:
        register(cfg)
    elif args.evaluate or args.dry:
        evaluate(cfg, args.interim, args.dry, "dry-run" if args.dry else args.window)
    else:
        sys.exit("choose --freeze, --evaluate or --dry")


if __name__ == "__main__":
    main()
