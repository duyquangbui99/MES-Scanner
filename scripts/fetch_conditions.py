"""Save the days Databento marks as degraded or missing for CME Globex to data/degraded_days.json (free metadata call).

    uv run python scripts/fetch_conditions.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import databento as db
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DATASET = "GLBX.MDP3"


def main() -> None:
    load_dotenv(ROOT / ".env")
    client = db.Historical(os.environ["DATABENTO_API_KEY"])
    rows = client.metadata.get_dataset_condition(dataset=DATASET, start_date="2010-06-06")
    bad = {r["condition"] for r in rows} - {"available"}
    days = sorted(r["date"] for r in rows if r["condition"] != "available")
    out = ROOT / "data" / "degraded_days.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"conditions": sorted(bad), "days": days}, indent=1))
    print(f"{len(days)} of {len(rows)} days are not 'available' ({', '.join(sorted(bad)) or 'none'}) -> {out}")


if __name__ == "__main__":
    main()
