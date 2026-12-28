"""Health check of the fresh-data collection and the shadow scanner (D7). Reads only; changes nothing; buys nothing.

    uv run python scripts/doctor.py

Checks the launchd schedule, the last morning run, the downloaded days (missing or overlapping files), the complete fresh sessions for
pre-registration v3 and why other days do not count, the shadow log (sessions finished or pending, decisions refused and why, outcomes by
status, data problems), and that every file registered by pre-registration v3 is unchanged. Exits 1 if anything needs attention.
Counts only: forecast accuracy on fresh sessions stays sealed until pre-registration v3 is judged.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import data as qd  # noqa: E402
from quant import fresh as fr  # noqa: E402
from quant import prereg as pr  # noqa: E402
from quant import scanner as sc  # noqa: E402
from scripts.daily_job import STATUS, network_up  # noqa: E402

RAW = ROOT / "data" / "raw"
STORE = ROOT / "data" / "live" / "shadow.sqlite"
LOG = ROOT / "experiments" / "log.jsonl"
LABEL = "com.mes-scanner.fresh-data"


class Report:
    def __init__(self):
        self.problems: list[str] = []

    def head(self, title: str) -> None:
        print(f"\n{title}")

    def ok(self, msg: str) -> None:
        print(f"  ok  {msg}")

    def info(self, msg: str) -> None:
        print(f"      {msg}")

    def bad(self, msg: str) -> None:
        print(f"  !!  {msg}")
        self.problems.append(msg)


def schedule(r: Report) -> None:
    r.head("Schedule (launchd)")
    out = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{LABEL}"], capture_output=True, text=True).stdout
    if not out:
        r.bad(f"{LABEL} is not installed: run scripts/schedule-fresh-data.sh install")
        return
    args = next((l.strip() for l in out.splitlines() if "daily_job.py" in l), None)
    (r.ok if args else r.bad)("runs scripts/daily_job.py" if args else "the installed job does not run scripts/daily_job.py: reinstall it")
    for key in ("state", "last exit code"):
        line = next((l.strip() for l in out.splitlines() if l.strip().startswith(f"{key} =")), None)
        if line:
            r.info(line)


def last_run(r: Report) -> None:
    r.head("Last morning run (data/daily_status.json)")
    if not STATUS.exists():
        r.bad("no run recorded yet")
        return
    st = json.loads(STATUS.read_text())
    age = datetime.now() - datetime.fromisoformat(st.get("finished") or st["started"])
    msg = f"{st['started']} -> {'OK' if st['ok'] else 'FAILED at ' + str(st['failed'])} ({age.total_seconds() / 3600:.1f} h ago)"
    (r.ok if st["ok"] else r.bad)(msg)
    if st.get("network_wait_s"):
        r.info(f"waited {st['network_wait_s']:.0f} s for the network")
    d = st.get("download") or {}
    if d.get("attempts", 1) > 1 or d.get("error"):
        r.info(f"download: {d.get('attempts')} attempt(s), last error: {d.get('error')}")
    if (st.get("shadow") or {}).get("error"):
        r.info(f"shadow: {st['shadow']['error']}")
    if age > pd.Timedelta(hours=26):
        r.bad("no run in the last 26 hours: is the Mac asleep at every scheduled time, or the job unloaded?")


def downloads(r: Report) -> None:
    r.head("Downloaded fresh days (data/raw)")
    spans = [s for s in fr.file_spans(RAW, "MES") if s[0] > fr.FRESH_AFTER]
    last = max((s[1] for s in spans), default=None)
    r.info(f"{len(spans)} day files; covered up to {last.date() if last is not None else 'nothing yet'} (exclusive)")
    over = fr.overlaps(RAW, "MES")
    if over:
        r.bad(f"overlapping files (would duplicate bars): {over}")
    today = pd.Timestamp(datetime.now(timezone.utc).date())
    late = fr.missing_days(RAW, "MES", today - pd.Timedelta(days=1))  # yesterday may legitimately not be published yet
    (r.bad if late else r.ok)(f"missing days before yesterday: {[str(d.date()) for d in late] or 'none'}")
    (r.ok if network_up() else r.info)(f"network: {'the vendor answers' if network_up() else 'the vendor does not answer right now'}")


def sessions(r: Report) -> tuple[pd.DataFrame, set]:
    r.head("Fresh sessions for pre-registration v3")
    raw = qd.load_raw(RAW, "MES")
    raw = raw[raw.index >= (fr.FRESH_AFTER - pd.Timedelta(days=60)).tz_localize("UTC")]
    degraded = set(json.loads((ROOT / "data" / "degraded_days.json").read_text())["days"])
    bars = qd.flag_degraded(qd.continuous(raw, "MES", qd.DEFAULT_ROLL["MES"])[0], degraded)
    t = pr.sessions_table(bars, degraded=degraded)
    n = int(t["complete"].sum()) if len(t) else 0
    ms = fr.milestone_status(n)
    r.ok(f"complete: {n} (next milestone {ms['next_milestone']}, {ms['sessions_to_next']} to go)")
    for d, why in (t.loc[~t["complete"], "reason"].items() if len(t) else []):
        r.info(f"{d.date()} not counted: {why}")
    if len(t):
        cal = [d for d in fr.expected_sessions(t.index[0], t.index[t["over"]].max() if t["over"].any() else t.index[0]) if d > fr.FRESH_AFTER]
        gone = [d for d in cal if d not in t.index]
        (r.bad if gone else r.ok)(f"exchange sessions with no data at all: {[str(d.date()) for d in gone] or 'none'}")
    rows = [json.loads(l) for l in LOG.read_text().splitlines()]
    reg = [x for x in rows if x["name"] == f"prereg:{sc.PREREG}:registered"]
    looks = [x["name"] for x in rows if x["name"].startswith(f"prereg:{sc.PREREG}:") and not x["name"].endswith(":registered")]
    r.info(f"evaluations run: {looks or 'none'}")
    for m in ms["reached"]:
        kind = {60: "interim-60", 125: "interim-125", 250: "result"}[m]
        if f"prereg:{sc.PREREG}:{kind}" not in looks:
            r.info(f"milestone {m} reached; when ready: uv run python scripts/test_vol_model_v3.py --evaluate {kind}")
    r.head("Pre-registration v3 files")
    if not reg:
        r.bad("v3 is not registered")
    else:
        bad = pr.changed(reg[-1]["results"]["hashes"], ROOT)
        (r.bad if bad else r.ok)(f"changed since registration: {bad}" if bad else f"all {len(reg[-1]['results']['hashes'])} registered files unchanged")
    return t, degraded


def shadow(r: Report, t: pd.DataFrame) -> None:
    r.head("Shadow scanner (data/live/shadow.sqlite), counts only: accuracy is sealed")
    if not STORE.exists():
        r.info("no shadow log yet")
        return
    from live.store import Store
    from live.shadow import finished_days
    from scripts.shadow_day import pending

    store = Store(STORE)
    done = finished_days(store)
    todo = pending(store, t)
    r.info(f"sessions finished: {len(done)}" + (f" ({min(done)} to {max(done)})" if done else ""))
    (r.bad if todo else r.ok)(f"finished sessions not yet run: {[str(d.date()) for d in todo] or 'none'}")
    q = lambda sql: store.db.execute(sql).fetchall()  # noqa: E731
    try:
        n, ready = q("SELECT COUNT(*), COALESCE(SUM(ready), 0) FROM decisions")[0]
    except Exception:  # noqa: BLE001  no decision logged yet
        return
    r.info(f"decisions: {n}, with forecasts: {ready}, refused: {n - ready}")
    for why, k in q("SELECT reasons, COUNT(*) FROM decisions WHERE ready = 0 GROUP BY reasons ORDER BY 2 DESC LIMIT 5"):
        r.info(f"  refused {k}x: {why}")
    for note, k in q("SELECT notes, COUNT(*) FROM decisions WHERE notes IS NOT NULL GROUP BY notes ORDER BY 2 DESC LIMIT 3"):
        r.info(f"  note {k}x: {note}")
    try:
        r.info("outcomes: " + ", ".join(f"{s} {k}" for s, k in q("SELECT status, COUNT(*) FROM outcomes GROUP BY status")))
    except Exception:  # noqa: BLE001
        pass
    c = store.counts()
    r.info(f"bars stored {c['bars']:,}, backfilled {c['backfilled']}, conflicts {c['conflicts']}, rejected {c['rejects']}, open holes {c['holes_open']}")
    if c["holes_open"] or c["rejects"]:
        r.bad("open holes or rejected bars: see the holes and rejects tables")


def main() -> int:
    r = Report()
    print(f"MES scanner doctor, {datetime.now():%Y-%m-%d %H:%M}")
    schedule(r)
    last_run(r)
    downloads(r)
    t, _ = sessions(r)
    shadow(r, t)
    print(f"\n{'all good' if not r.problems else f'{len(r.problems)} problem(s):'}")
    for p in r.problems:
        print(f"  - {p}")
    return 1 if r.problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
