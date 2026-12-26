"""Print what the scanner would report at a past moment, from MES development data (research only: no feed, no alerts, no broker).

    uv run python scripts/scanner_snapshot.py --at "2026-03-20 10:30"          # Chicago time
    uv run python scripts/scanner_snapshot.py --at "2026-03-20 10:30" --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import scanner as sc  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--at", required=True, help="Chicago time, e.g. '2026-03-20 10:30'")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]  # development data only
    s = sc.snapshot(bars, args.at, cfg)
    print(json.dumps(s, indent=1, default=str) if args.json else sc.render(s))


if __name__ == "__main__":
    main()
