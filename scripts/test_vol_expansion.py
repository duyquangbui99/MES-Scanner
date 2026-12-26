"""Pre-registration v1 (preregistration/vol_expansion_v1.md): volatility expansion after a thrust bar or an opening gap.

    uv run python scripts/test_vol_expansion.py --register          # logs the hashes of the spec and the code, once, before the test
    uv run python scripts/test_vol_expansion.py                     # the single run on the holdout window 2026-03-25 .. 2026-12-24
    uv run python scripts/test_vol_expansion.py --start 2027-01-02 --end 2027-06-30 --window forward-1   # later, on new data (its own pre-registration)

The run refuses if the spec or the code changed since --register, and refuses to run the same window twice. It never tunes anything.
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
from quant import events as qe  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import research as rs  # noqa: E402
from quant import rules as qr  # noqa: E402
from quant import stats as st  # noqa: E402

PREREG = "vol_expansion_v1"
FILES = ["preregistration/vol_expansion_v1.md", "scripts/test_vol_expansion.py", "quant/research.py", "quant/events.py", "quant/features.py", "quant/rules.py", "quant/user_rules.py"]
EVENT_NAMES = ("thrust_bar", "opening_gap")
MIN_EVENTS, THRESHOLD, REPS, SEED = 100, 0.10, 4000, 1
HOLDOUT = ("2026-03-25", "2026-12-24")
log_path = ROOT / "experiments" / "log.jsonl"


def hashes() -> dict[str, str]:
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()[:16] for f in FILES}


def log_rows() -> list[dict]:
    return [json.loads(l) for l in log_path.read_text().splitlines()] if log_path.exists() else []


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--start", default=HOLDOUT[0])
    ap.add_argument("--end", default=HOLDOUT[1])
    ap.add_argument("--window", default="holdout")
    ap.add_argument("--dry", action="store_true", help="check the script on development data only: no guard, no holdout, nothing logged")
    args = ap.parse_args()
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    rows = log_rows()
    reg = [r for r in rows if r["name"] == f"prereg:{PREREG}:registered"]

    if args.register:
        if reg:
            sys.exit("already registered; a changed spec is a new pre-registration (v2), not a re-registration")
        st.log_experiment(f"prereg:{PREREG}:registered", cfg, {"window": HOLDOUT}, {"hashes": hashes(), "threshold": THRESHOLD, "min_events": MIN_EVENTS})
        print("registered:", json.dumps(hashes(), indent=1))
        return

    if args.dry:
        args.window = "dry-run"
    elif not reg:
        sys.exit("not registered: run with --register first")
    if not args.dry and reg[-1]["results"]["hashes"] != hashes():
        changed = [f for f, h in hashes().items() if reg[-1]["results"]["hashes"].get(f) != h]
        sys.exit(f"the spec or the code changed since registration: {changed}")
    if not args.dry and any(r["name"] == f"prereg:{PREREG}:result:{args.window}" for r in rows):
        sys.exit(f"window '{args.window}' was already tested; one run per window")
    lo, hi = pd.Timestamp(args.start), pd.Timestamp(args.end)

    dev = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    if args.window == "holdout" and not args.dry:
        hold = qd.load_holdout(ROOT / "data" / "holdout", "MES", final_evaluation=True)  # the one deliberate use
        bars = pd.concat([dev, hold]).sort_index(kind="stable")
    else:
        bars = dev  # later windows: append the new cleaned bars to data/clean first
    bars = bars[bars["trading_day"] <= hi]
    f = rs.add_research_columns(qr.add_columns(qf.build_features(bars, cfg, 5), 5))
    grid = rs.Grid(bars)
    raw = pd.concat([qe.EVENTS[n](f, cfg)[qe.COLS].assign(event=n) for n in EVENT_NAMES], ignore_index=True)
    raw["side"] = raw["side"].astype(int)
    ev, dropped = rs.build_events(f, raw, grid, cfg)
    pool = rs.build_pool(f, grid, cfg)
    ev = ev[(ev["trading_day"] >= lo) & (ev["trading_day"] <= hi)]
    pool = pool[(pool["trading_day"] >= lo) & (pool["trading_day"] <= hi)]
    eb = rs.attach_baseline(ev, rs.baseline_table(pool)).reset_index(drop=True)
    codes = pd.factorize(eb["trading_day"])[0]

    R = rs.range_ratio(eb, 60)
    pooled = rs.cluster_stats(R, codes, REPS, SEED)
    by_type = {n: rs.cluster_stats(R[(eb["event"] == n).to_numpy()], codes[(eb["event"] == n).to_numpy()], REPS, SEED) for n in EVENT_NAMES}
    n_events = len(eb)
    checks = {"at least 100 events": n_events >= MIN_EVENTS, "pooled mean >= +10%": pooled["mean"] >= THRESHOLD, "95% range above zero": pooled["lo"] > 0,
              "each event type > 0": all(v["mean"] > 0 for v in by_type.values())}
    verdict = "INCONCLUSIVE (too few events)" if not checks["at least 100 events"] else ("SUPPORTED" if all(checks.values()) else "NOT SUPPORTED")

    sec = {}
    for w in (30, 60):
        r = rs.range_ratio(eb, w)
        sec[f"{w}-minute range expansion"] = rs.cluster_stats(r, codes, REPS, SEED)
    cal = []
    for k_event, k_base, label in ((1.5, 1.5, "stop at 1.5 ATR touched within 60 min"), (1.8, 1.5, "stop widened 1.2x (1.8 ATR) touched, against the baseline at 1.5 ATR")):
        e_rate = rs.stop_touch_rate(eb, k_event)
        b_rate = rs.stop_touch_baseline(eb, pool, k_base)
        cal.append({"measure": label, "events": e_rate.mean(), "matched baseline": b_rate.mean(), "difference": e_rate.mean() - b_rate.mean()})

    L = [f"# Pre-registration v1, run on window '{args.window}' ({args.start} to {args.end})", "",
         f"Spec: `preregistration/{PREREG}.md`, " + ("DRY RUN (nothing registered or logged). " if args.dry else "registered hashes verified. ") + f"Events: {n_events} ({int((eb['event'] == 'thrust_bar').sum())} thrust bars, {int((eb['event'] == 'opening_gap').sum())} opening gaps; "
         f"{dropped} more dropped earlier for missing conditions). Candidate random entries in the window: {len(pool):,}.", "",
         f"## Result: {verdict}", "", f"- pooled 60-minute range vs matched baseline: **{pooled['mean']:+.1%}** (95% range {pooled['lo']:+.1%} to {pooled['hi']:+.1%}, p = {pooled['p']:.4f}) over {pooled['n']} events"]
    L += [f"- {n}: {v['mean']:+.1%} (95% range {v['lo']:+.1%} to {v['hi']:+.1%}) over {v['n']} events" for n, v in by_type.items()]
    L += ["", "| decision check | holds |", "|---|---|", *[f"| {k} | {'yes' if v else 'NO'} |" for k, v in checks.items()], "",
          "## Descriptive (not decisive)", *[f"- {k}: {v['mean']:+.1%} (95% range {v['lo']:+.1%} to {v['hi']:+.1%})" for k, v in sec.items()], "",
          pd.DataFrame(cal).round(3).to_markdown(index=False), "",
          "A matched baseline is the average over random 5-minute closes in the same window with the same half-hour, volatility bucket and 15m trend sign."]
    if args.dry:
        print("\n".join(L), "\n\n(dry run: nothing written or logged)")
        return
    (ROOT / "reports" / "research" / f"{PREREG}_{args.window}.md").write_text("\n".join(L))
    st.log_experiment(f"prereg:{PREREG}:result:{args.window}", cfg, {"window": [args.start, args.end]},
                      {"verdict": verdict, "events": n_events, "pooled": pooled, "by_type": by_type, "checks": {k: bool(v) for k, v in checks.items()}, "descriptive": {**sec, "calibration": cal}})
    print("\n".join(L))


if __name__ == "__main__":
    main()
