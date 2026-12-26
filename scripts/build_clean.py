"""Turn data/raw into clean front-month bars, a roll table, a holdout split and a quality report.

    uv run python scripts/build_clean.py                 # MES and MNQ
    uv run python scripts/build_clean.py --symbols MES --holdout-months 12
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant.data import build_clean  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--symbols", nargs="+", default=["MES", "MNQ"])
    ap.add_argument("--holdout-months", type=int, default=9, help="PLAN.md: 6-12 months")
    args = ap.parse_args()

    degraded = ROOT / "data" / "degraded_days.json"
    days = json.loads(degraded.read_text())["days"] if degraded.exists() else []
    if not days:
        print("note: data/degraded_days.json missing or empty (run scripts/fetch_conditions.py); nothing flagged as degraded")
    for root in args.symbols:
        r = build_clean(ROOT / "data" / "raw", ROOT / "data", root, args.holdout_months, days)
        q = r["quality"]
        print(f"\n== {root} ==")
        print(f"bars in {r['bars_in']:,} | spreads dropped {r['spread_bars_dropped']:,} | other contracts dropped {r['other_contract_bars_dropped']:,}")
        print(f"clean {q['bars']:,} bars, {q['days']} trading days, {q['first'][:10]} -> {q['last'][:10]} | contracts used {r['contracts_used']}")
        print(f"dev {r['development']['days']} days | holdout {r['holdout']['days']} days after {r['holdout']['last_development_day']} (not loaded by default)")
        print(f"rolls {r['rolls']['count']}, largest gap {r['rolls']['largest_abs_gap']} pts, rolls without a common minute {r['rolls']['missing_gap']}")
        print(f"duplicates {q['duplicate_times']}, bad prices {q['bad_prices']}, price range {q['price_range']}")
        print(f"minutes/day p10/p50/p90 {q['minutes_per_day']} | short days (<600 min) {len(q['short_days_under_600_minutes'])} | opens after 17:15 CT {len(q['days_opening_after_17_15_ct'])}")
        print(f"gaps > limit: {q['gaps_over_limit']} | degraded days in data: {q['degraded_days_in_data']} | days off the roll rule {len(r['days_off_the_rule'])}")
        for y, v in q["by_year"].items():
            print(f"  {y}: {v['days']} days, {v['mean_minutes']} min/day, {v['gaps']} gaps")
        print(f"report: data/clean/{root}_report.json")


if __name__ == "__main__":
    main()
