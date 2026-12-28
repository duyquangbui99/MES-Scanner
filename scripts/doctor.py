"""Health check of the fresh-data collection and the shadow scanner (D7). Reads only; changes nothing; buys nothing.

    uv run python scripts/doctor.py

Checks the launchd schedule, the last morning run, the downloaded days (missing or overlapping files), the complete fresh sessions for
pre-registration v3 and why other days do not count, that every file registered by pre-registration v3 is unchanged, and the shadow log
(sessions finished or pending, decisions refused and why, outcomes by status, data problems). Exits 1 if anything needs attention.
The facts come from quant/health.py, which the dashboard (scripts/dashboard.py) shows too. Counts only: accuracy stays sealed.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import health as hl  # noqa: E402


def main() -> int:
    h = hl.gather()
    print(f"MES scanner doctor, {datetime.now():%Y-%m-%d %H:%M}")
    s = h["schedule"]
    print("\nSchedule (launchd)")
    print(f"  installed: {s.get('installed')}, runs daily_job.py: {s.get('runs_daily_job')}, state: {s.get('state')}, last exit code: {s.get('last_exit')}")
    r = h["last_run"]
    print("\nLast morning run (data/daily_status.json)")
    if r:
        print(f"  {r['started']} -> {'OK' if r['ok'] else 'FAILED at ' + str(r['failed'])} ({r['age_hours']} h ago)"
              + (f", waited {r['network_wait_s']:.0f} s for the network" if r.get("network_wait_s") else ""))
        d = r.get("download") or {}
        if d.get("attempts", 1) > 1 or d.get("error"):
            print(f"  download: {d.get('attempts')} attempt(s), last error: {d.get('error')}")
    d = h["downloads"]
    print("\nDownloaded fresh days (data/raw)")
    print(f"  {d['day_files']} day files, covered up to {d['covered_until']} (exclusive); missing before yesterday: {d['missing_before_yesterday'] or 'none'}; "
          f"overlaps: {d['overlaps'] or 'none'}; vendor answers: {d['network']}")
    se = h["sessions"]
    print("\nFresh sessions for pre-registration v3")
    print(f"  complete: {se['complete']}" + (f" ({se['first']} to {se['last']})" if se["first"] else ""))
    for c in se["checkpoints"]:
        print(f"  {c['name']:12s} {c['complete']:3d}/{c['target']}  {'reached' if c['reached'] else 'expected ' + str(c['expected_date'])}"
              f"{', evaluation logged' if c['evaluation_logged'] else ''}")
    for day, why in se["not_counted"].items():
        print(f"  {day} not counted: {why}")
    i = h["integrity"]
    print("\nPre-registration v3 files")
    print(f"  {i['files']} registered files; changed: {i['changed'] or 'none'}")
    sh = h["shadow"]
    print("\nShadow scanner (data/live/shadow.sqlite), counts only: accuracy is sealed")
    if not sh.get("exists"):
        print("  no shadow log yet")
    else:
        print(f"  sessions finished: {len(sh['finished'])}, pending: {sh['pending'] or 'none'}; decisions {sh['decisions']}, with forecasts "
              f"{sh['with_forecast']}, refused {sh['refused']}; outcomes by status: {sh['outcomes_by_status'] or 'none'}")
        for x in sh["refusals"]:
            print(f"  refused {x['count']}x: {x['reason']}")
        print(f"  bars {sh['bars']:,}, backfilled {sh['backfilled']}, conflicts {sh['conflicts']}, rejected {sh['rejects']}, open holes {sh['holes_open']}, "
              f"stale events {sh['stale_events']}")
    print(f"\n{'all good' if not h['problems'] else str(len(h['problems'])) + ' problem(s):'}")
    for p in h["problems"]:
        print(f"  - {p}")
    return 1 if h["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
