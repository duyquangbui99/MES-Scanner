"""Pre-registration v3 (preregistration/vol_model_v3.md): the frozen volatility forecasts, judged on fresh MES data.

    uv run python scripts/test_vol_model_v3.py --register            # once, before the first fresh session: withdraws v2 and logs the v3 hashes
    uv run python scripts/test_vol_model_v3.py --status              # how many complete fresh sessions exist and why others do not count
    uv run python scripts/test_vol_model_v3.py --dry                 # code check on development data (in-sample, nothing logged)
    uv run python scripts/test_vol_model_v3.py --evaluate interim-60     # descriptive, once, on exactly the first 60 complete sessions
    uv run python scripts/test_vol_model_v3.py --evaluate interim-125    # descriptive, once, on exactly the first 125
    uv run python scripts/test_vol_model_v3.py --evaluate result         # the decisive run, once, on exactly the first 250

Hypotheses, thresholds and models are those of v2 (models/vol_v2, unchanged files). What v3 changes is only the safeguards (quant/prereg.py):
one definition of a complete session, looks fixed at 60 / 125 / 250 and allowed once each, no evaluation after the decisive one whatever it is
called, the degraded-day list frozen with each result, and a causal session_ranges (bit-identical in batch).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import prereg as pr  # noqa: E402
from quant import stats as st  # noqa: E402
from quant import volmodel as vm  # noqa: E402

PREREG = "vol_model_v3"
MODEL_DIR = ROOT / "models" / "vol_v2"  # the v2 models, unchanged (their hashes are registered again here)
DEV_END = pd.Timestamp("2026-03-24")
ALPHA = 0.025  # each hypothesis at 97.5%, both together at 95%
CODE = ["preregistration/vol_model_v3.md", "scripts/test_vol_model_v3.py", "quant/prereg.py", "quant/volmodel.py", "quant/features.py",
        "quant/rules.py", "quant/research.py", "quant/calendar.py", "quant/data.py", "quant/events.py", "quant/setups.py", "quant/user_rules.py",
        "config/baseline_points.yaml", "config/news_events.yaml"]
EVENTS = ROOT / "config" / "news_events.yaml"
LOG = ROOT / "experiments" / "log.jsonl"


def registered_files() -> list[str]:
    return CODE + sorted(str(p.relative_to(ROOT)) for p in MODEL_DIR.glob("*"))


def log_rows() -> list[dict]:
    return [json.loads(l) for l in LOG.read_text().splitlines()] if LOG.exists() else []


def fresh_bars() -> pd.DataFrame:
    raw = qd.load_raw(ROOT / "data" / "raw", "MES")
    bars, _, _ = qd.continuous(raw, "MES", qd.DEFAULT_ROLL["MES"])
    return bars


def register(cfg) -> None:
    rows = log_rows()
    names = {r["name"] for r in rows}
    if f"prereg:{PREREG}:registered" in names:
        sys.exit("v3 is already registered; a change is a new pre-registration (v4)")
    v2_looks = [r["name"] for r in rows if r["name"].startswith("prereg:vol_model_v2:") and r["name"] != "prereg:vol_model_v2:registered"]
    if v2_looks:
        sys.exit(f"v2 has already been evaluated ({v2_looks}); it cannot be withdrawn as 'before any fresh data'")
    n = len(pr.completed_sessions(fresh_bars()))
    if n:
        sys.exit(f"{n} complete fresh sessions already exist: v3 had to be registered before the first one")
    if not (MODEL_DIR / "models.json").exists():
        sys.exit("the v2 models are missing")
    st.log_experiment("prereg:vol_model_v2:withdrawn", cfg, {"complete_fresh_sessions": n},
                      {"reason": "withdrawn before any fresh data, superseded by vol_model_v3: the safeguards had gaps (audit A1-A7); "
                                 "hypotheses, thresholds and models unchanged", "evaluations_run": 0})
    st.log_experiment(f"prereg:{PREREG}:registered", cfg, {"supersedes": "vol_model_v2", "complete_fresh_sessions": n},
                      {"hashes": pr.file_hashes(ROOT, registered_files()), "sessions": pr.MILESTONES, "alpha": ALPHA,
                       "coverage_min": pr.COVERAGE_MIN})
    print(json.dumps({"withdrawn": "vol_model_v2", "registered": PREREG, "hashes": pr.file_hashes(ROOT, registered_files())}, indent=1))


def status() -> None:
    bars = fresh_bars()
    degraded = json.loads((ROOT / "data" / "degraded_days.json").read_text())["days"]
    t = pr.sessions_table(bars, degraded=set(degraded))
    done = [r["name"] for r in log_rows() if r["name"].startswith(f"prereg:{PREREG}:") and not r["name"].endswith(":registered")]
    print(f"complete fresh sessions: {int(t['complete'].sum()) if len(t) else 0}; looks already run: {done or 'none'}")
    if len(t):
        print(t[~t["complete"]][["rth_minutes", "expected", "coverage", "reason"]].to_string())


def load_models():
    from catboost import CatBoostRegressor

    meta = json.loads((MODEL_DIR / "models.json").read_text())
    out = {}
    for h, by in meta["horizons"].items():
        for name, e in by.items():
            if "file" in e:
                m = vm.Boost(e["cols"])
                m.model = CatBoostRegressor()
                m.model.load_model(str(MODEL_DIR / e["file"]))
            else:
                m = vm.Linear(e["cols"])
                m.beta = np.array(e["beta"])
            out[(int(h), name)] = (m, tuple(e["interval"]))
    return out


def skill_at(y, pred, base, weeks, alpha, reps=4000, seed=3):
    e_m, e_b = (y - pred) ** 2, (y - base) ** 2
    _, inv = np.unique(weeks, return_inverse=True)
    sm, sb = np.bincount(inv, e_m), np.bincount(inv, e_b)
    idx = np.random.default_rng(seed).integers(len(sm), size=(reps, len(sm)))
    boot = 1 - sm[idx].sum(1) / sb[idx].sum(1)
    return float(1 - sm.sum() / sb.sum()), float(np.percentile(boot, 100 * alpha / 2)), float(np.percentile(boot, 100 * (1 - alpha / 2)))


def evaluate(cfg, kind: str | None, dry: bool) -> None:
    rows = log_rows()
    reg = [r for r in rows if r["name"] == f"prereg:{PREREG}:registered"]
    if dry:
        bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
        days = sorted(bars["trading_day"].unique())[-60:]  # in-sample: only proves the code runs
        snap = {"days": [], "sha16": ""}
    else:
        if not reg:
            sys.exit("not registered: run --register first")
        bad = pr.changed(reg[-1]["results"]["hashes"], ROOT)
        if bad:
            sys.exit(f"registered files changed: {bad}")
        bars = fresh_bars()
        snap = pr.degraded_snapshot(json.loads((ROOT / "data" / "degraded_days.json").read_text())["days"])  # frozen with the result (A5)
        sessions = pr.completed_sessions(bars, degraded=set(snap["days"]))
        ok, why = pr.allowed(rows, PREREG, kind, len(sessions))
        if not ok:
            sys.exit(why)
        days = pr.window(sessions, kind)
        bars = qd.flag_degraded(bars, snap["days"])
    models = load_models()
    frame = vm.build_vol_frame(bars[bars["trading_day"] <= days[-1]], cfg, EVENTS)
    frame = frame[frame["trading_day"].isin(days)]
    label = "DRY RUN, in-sample" if dry else ("decisive" if kind == "result" else "interim, descriptive only")
    out = [f"# Pre-registration v3 ({label}): {len(days)} sessions, {days[0].date()} to {days[-1].date()}", ""]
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
        out += [f"## {h} minutes: {len(res):,} forecasts", f"CatBoost: {json.dumps({k: round(v, 3) for k, v in s.items()})}",
                *[f"- skill vs {b}: {v[0]:+.3f} (95% range {v[1]:+.3f} to {v[2]:+.3f})" for b, v in sk.items()], ""]
        if h == 30:
            tod = skill_at(y, res["CatBoost|pred"].to_numpy(), res["time-of-day average|pred"].to_numpy(), w, ALPHA)
            har = skill_at(y, res["CatBoost|pred"].to_numpy(), res["HAR-style|pred"].to_numpy(), w, ALPHA)
            verdict = {"H1 usable forecast": bool(tod[1] > 0 and 0.75 <= s["coverage_80"] <= 0.85 and 0.9 <= s["calibration_slope"] <= 1.1),
                       "H2 beats HAR-style": bool(har[1] > 0), "skill_vs_tod_975_low": tod[1], "skill_vs_har_975_low": har[1],
                       "coverage_80": s["coverage_80"], "calibration_slope": s["calibration_slope"]}
    out += [f"## Hypotheses (30 minutes, {label})", *[f"- {k}: {v}" for k, v in verdict.items()]]
    text = "\n".join(out)
    print(text)
    if dry:
        print("\n(dry run: nothing written or logged)")
        return
    (ROOT / "reports" / "volmodel" / f"{PREREG}_{kind}.md").write_text(text)
    st.log_experiment(pr.run_name(PREREG, kind), cfg, {"sessions": len(days), "first": str(days[0].date()), "last": str(days[-1].date()),
                                                       "degraded_days_sha16": snap["sha16"]}, {**verdict, "degraded_days_used": snap["days"]})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--evaluate", choices=sorted(pr.MILESTONES))
    a = ap.parse_args()
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    if a.register:
        register(cfg)
    elif a.status:
        status()
    elif a.dry or a.evaluate:
        evaluate(cfg, a.evaluate, a.dry)
    else:
        sys.exit("choose --register, --status, --dry or --evaluate {interim-60,interim-125,result}")


if __name__ == "__main__":
    main()
