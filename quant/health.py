"""Read-only status of the fresh-data collection and the shadow scanner, for scripts/doctor.py and the local dashboard (scripts/dashboard.py).

Everything here reads: the launchd job, data/daily_status.json, the downloaded day files, the experiment log (names of logged evaluations
only), the registered hashes, and the shadow log opened READ-ONLY. Nothing is written, fetched or bought.

SEALED: nothing here reports forecast accuracy, calibration, skill, coverage or any realized outcome value. Outcomes appear only as counts by
status (a statement about data validity). Every fresh session is also one of the sessions pre-registration v3 will be judged on, so showing
how forecasts turned out would be an unplanned look at the decisive data (docs/live_shadow.md).
"""

from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from quant import data as qd
from quant import fresh as fr
from quant import prereg as pr

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
STORE = ROOT / "data" / "live" / "shadow.sqlite"
DAILY = ROOT / "data" / "daily_status.json"
DEGRADED = ROOT / "data" / "degraded_days.json"
LOG = ROOT / "experiments" / "log.jsonl"
LABEL = "com.mes-scanner.fresh-data"
PREREG = "vol_model_v3"
REGIME = {0: "low", 1: "normal", 2: "high"}
CT = "America/Chicago"


def _iso(t) -> str | None:
    return None if t is None or pd.isna(t) else pd.Timestamp(t).tz_convert(CT).isoformat(timespec="minutes")


def schedule() -> dict:
    out = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{LABEL}"], capture_output=True, text=True).stdout
    if not out:
        return {"installed": False}
    field = lambda k: next((l.split("=", 1)[1].strip() for l in out.splitlines() if l.strip().startswith(f"{k} =")), None)  # noqa: E731
    return {"installed": True, "runs_daily_job": "daily_job.py" in out, "state": field("state"), "last_exit": field("last exit code")}


def last_run() -> dict | None:
    if not DAILY.exists():
        return None
    st = json.loads(DAILY.read_text())
    st["age_hours"] = round((datetime.now() - datetime.fromisoformat(st.get("finished") or st["started"])).total_seconds() / 3600, 1)
    return st


def network_up(host: str = "hist.databento.com", port: int = 443, timeout: float = 3.0) -> bool:
    try:
        socket.create_connection((host, port), timeout=timeout).close()
        return True
    except OSError:
        return False


def downloads(check_network: bool = True) -> dict:
    spans = [s for s in fr.file_spans(RAW, "MES") if s[0] > fr.FRESH_AFTER]
    today = pd.Timestamp(datetime.now(timezone.utc).date())
    return {"day_files": len(spans), "covered_until": str(max(s[1] for s in spans).date()) if spans else None,
            "overlaps": fr.overlaps(RAW, "MES"), "missing_before_yesterday": [str(d.date()) for d in fr.missing_days(RAW, "MES", today - pd.Timedelta(days=1))],
            "network": network_up() if check_network else None}


def fresh_bars() -> tuple[pd.DataFrame, pd.DataFrame, set]:
    """The downloaded bars from 60 days before the fresh window (enough for the roll rule), front month, degraded days flagged."""
    raw = qd.load_raw(RAW, "MES")
    raw = raw[raw.index >= (fr.FRESH_AFTER - pd.Timedelta(days=60)).tz_localize("UTC")]
    degraded = set(json.loads(DEGRADED.read_text())["days"])
    bars = qd.flag_degraded(qd.continuous(raw, "MES", qd.DEFAULT_ROLL["MES"])[0], degraded)
    return raw, bars, degraded


def checkpoint_dates(have: int, last: pd.Timestamp) -> dict[str, str | None]:
    """When each checkpoint would be reached if every exchange session from here on counts (an estimate)."""
    import pandas_market_calendars as mcal

    days = list(mcal.get_calendar("CME_Equity").schedule(start_date=last + pd.Timedelta(days=1), end_date=last + pd.Timedelta(days=500)).index)
    return {k: (str(days[n - have - 1].date()) if n > have and n - have <= len(days) else None) for k, n in pr.MILESTONES.items()}


def sessions(bars: pd.DataFrame, degraded: set) -> dict:
    """Complete fresh sessions for pre-registration v3 and progress to its checkpoints. Names of logged evaluations only, never results."""
    t = pr.sessions_table(bars, degraded=degraded)
    complete = list(t.index[t["complete"]]) if len(t) else []
    rows = [json.loads(l) for l in LOG.read_text().splitlines()] if LOG.exists() else []
    run = {r["name"].split(":")[-1]: r.get("timestamp") or r.get("time") for r in rows if r["name"].startswith(f"prereg:{PREREG}:")
           and not r["name"].endswith(":registered")}
    eta = checkpoint_dates(len(complete), complete[-1] if complete else fr.FRESH_AFTER)
    checkpoints = [{"name": k, "target": n, "complete": min(len(complete), n), "reached": len(complete) >= n, "evaluation_logged": k in run,
                    "expected_date": eta[k]} for k, n in pr.MILESTONES.items()]
    gone = []
    if len(t) and t["over"].any():
        gone = [str(d.date()) for d in fr.expected_sessions(t.index[0], t.index[t["over"]].max()) if d > fr.FRESH_AFTER and d not in t.index]
    return {"complete": len(complete), "first": str(complete[0].date()) if complete else None, "last": str(complete[-1].date()) if complete else None,
            "not_counted": {str(d.date()): r for d, r in t.loc[~t["complete"], "reason"].items()} if len(t) else {},
            "exchange_sessions_without_data": gone, "checkpoints": checkpoints, "evaluations_logged": sorted(run), "table": t}


def integrity() -> dict:
    rows = [json.loads(l) for l in LOG.read_text().splitlines()] if LOG.exists() else []
    reg = [r for r in rows if r["name"] == f"prereg:{PREREG}:registered"]
    if not reg:
        return {"registered": False, "files": 0, "changed": []}
    hashes = reg[-1]["results"]["hashes"]
    return {"registered": True, "files": len(hashes), "changed": pr.changed(hashes, ROOT),
            "models": {k: v for k, v in hashes.items() if k.startswith("models/")}}


# --- the shadow log, opened read-only -------------------------------------------------------------------------------------------


def _ro(path: Path) -> sqlite3.Connection | None:
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True) if path.exists() else None


def _q(db: sqlite3.Connection, sql: str, args=()) -> list:
    try:
        return db.execute(sql, args).fetchall()
    except sqlite3.OperationalError:  # a table the shadow scanner has not created yet
        return []


def _ts(x) -> pd.Timestamp:
    return pd.Timestamp(int(x), tz="UTC")


def shadow(table: pd.DataFrame, path: Path = STORE) -> dict:
    """Health of the shadow scanner: sessions finished and pending, decisions refused and why, outcome counts by status, data problems."""
    db = _ro(path)
    if db is None:
        return {"exists": False}
    finished = [d for (d,) in _q(db, "SELECT trading_day FROM shadow_days ORDER BY trading_day")]
    over = [str(d.date()) for d in table.index[table["over"]]] if len(table) else []
    n, ready = (_q(db, "SELECT COUNT(*), COALESCE(SUM(ready), 0) FROM decisions") or [(0, 0)])[0]
    holes = dict(_q(db, "SELECT status, COUNT(*) FROM holes GROUP BY status"))
    events = dict(_q(db, "SELECT kind, COUNT(*) FROM events GROUP BY kind"))
    one = lambda sql: (_q(db, sql) or [(0,)])[0][0]  # noqa: E731
    out = {"exists": True, "finished": finished, "pending": [d for d in over if d not in set(finished)],
           "decisions": n, "with_forecast": ready, "refused": n - ready,
           "refusals": [{"reason": r, "count": k} for r, k in _q(db, "SELECT reasons, COUNT(*) FROM decisions WHERE ready = 0 GROUP BY reasons ORDER BY 2 DESC LIMIT 5")],
           "outcomes_by_status": dict(_q(db, "SELECT status, COUNT(*) FROM outcomes GROUP BY status")),
           "bars": one("SELECT COUNT(*) FROM bars"), "backfilled": one("SELECT COUNT(*) FROM bars WHERE backfilled = 1"),
           "conflicts": one("SELECT COUNT(*) FROM conflicts"), "rejects": one("SELECT COUNT(*) FROM rejects"),
           "holes_by_status": holes, "holes_open": sum(k for s, k in holes.items() if s in ("unverified", "failed", "retrying")),
           "stale_events": events.get("stale", 0), "gap_events": events.get("gap", 0) + events.get("backfill", 0),
           "modes": dict(_q(db, "SELECT mode, COUNT(*) FROM decisions GROUP BY mode"))}
    db.close()
    return out


def latest(path: Path = STORE) -> dict:
    """The newest forecast the shadow scanner logged and the session's decisions: forecasts, intervals, regime, price. Never an outcome."""
    db = _ro(path)
    if db is None or not _q(db, "SELECT 1 FROM decisions LIMIT 1"):
        return {"exists": False}
    cols = [c[1] for c in _q(db, "PRAGMA table_info(decisions)")]
    row = lambda r: dict(zip(cols, r))  # noqa: E731
    last = row(_q(db, "SELECT * FROM decisions ORDER BY at DESC LIMIT 1")[0])
    ready = _q(db, "SELECT * FROM decisions WHERE ready = 1 ORDER BY at DESC LIMIT 1")
    out: dict = {"exists": True, "last_decision": {"at": _iso(_ts(last["at"])), "ready": bool(last["ready"]), "reasons": last["reasons"],
                                                    "notes": last["notes"], "mode": last["mode"], "source": last["source"],
                                                    "computed": _iso(_ts(last["computed"]))}}
    if ready:
        d = row(ready[0])
        cond = json.loads(d["conditions"]) if d["conditions"] else {}
        fc = _q(db, "SELECT horizon, model, log_range, log_lo, log_hi, shown FROM forecasts WHERE at = ? ORDER BY horizon, model", (d["at"],))
        by_h: dict = {}
        for h, m, p, lo, hi, shown in fc:
            by_h.setdefault(h, {})[m] = {"range": round(float(np.exp(p)), 2), "low": round(float(np.exp(lo)), 2), "high": round(float(np.exp(hi)), 2),
                                         "shown": bool(shown)}
        horizons = []
        for h, ms in sorted(by_h.items()):
            shown = next((m for m, v in ms.items() if v["shown"]), None)
            usual = ms.get("time-of-day average", {}).get("range")
            horizons.append({"minutes": h, "model": shown, **(ms[shown] if shown else {}),
                             "vs_usual": round(ms[shown]["range"] / usual, 2) if shown and usual else None, "usual": usual,
                             "research_comparison": {m: v["range"] for m, v in ms.items() if m != shown}})
        out["forecast"] = {"at": _iso(_ts(d["at"])), "trading_day": d["trading_day"], "contract": d["contract"], "mode": d["mode"],
                           "source": d["source"], "computed": _iso(_ts(d["computed"])), "data_age_s": d["data_age_s"], "policy": d["policy"],
                           "policy_status": d["policy_status"], "horizons": horizons, "notes": d["notes"],
                           "regime": {"label": REGIME.get(cond.get("vol_bucket"), "unknown"), "atr_vs_usual": cond.get("atr_rel")},
                           "price_at_decision": cond.get("price")}
        day = d["trading_day"]
        rows = _q(db, "SELECT at, ready, reasons FROM decisions WHERE trading_day = ? ORDER BY at", (day,))
        shown = {(a, h): (p, lo, hi) for a, h, p, lo, hi in _q(db, "SELECT f.at, f.horizon, f.log_range, f.log_lo, f.log_hi FROM forecasts f JOIN decisions d "
                                                                  "ON f.at = d.at WHERE f.shown = 1 AND d.trading_day = ?", (day,))}
        out["session"] = [{"at": _iso(_ts(a)), "ready": bool(r), "reasons": why,
                           **{f"{h}m": (None if (a, h) not in shown else round(float(np.exp(shown[(a, h)][0])), 2)) for h in (15, 30, 60)}}
                          for a, r, why in rows]
    db.close()
    return out


def latest_price(path: Path = STORE) -> dict | None:
    """The newest front-month close: from the shadow log if it has bars, else from the downloaded day files."""
    db = _ro(path)
    if db is not None:
        c = _q(db, "SELECT contract FROM decisions WHERE contract IS NOT NULL ORDER BY at DESC LIMIT 1")
        r = _q(db, "SELECT t, c, contract FROM bars WHERE contract = ? ORDER BY t DESC LIMIT 1", (c[0][0],)) if c else []
        db.close()
        if r:
            return {"price": r[0][1], "contract": r[0][2], "bar": _iso(_ts(r[0][0])), "from": "shadow log"}
    files = sorted(RAW.glob("MES_*.parquet"))
    for f in reversed(files[-5:]):
        df = pd.read_parquet(f)
        df = df[qd.is_outright(df["symbol"], "MES")]
        if len(df):
            front = df.groupby("symbol")["v"].sum().idxmax()
            last = df[df["symbol"] == front].iloc[-1]
            return {"price": float(last["c"]), "contract": front, "bar": _iso(df[df["symbol"] == front].index[-1]), "from": f"download {f.name}"}
    return None


def problems(h: dict) -> list[str]:
    """What needs attention, from a status gathered by `gather`."""
    p = []
    s = h["schedule"]
    if not s.get("installed"):
        p.append("the morning job is not installed (scripts/schedule-fresh-data.sh install)")
    elif not s.get("runs_daily_job"):
        p.append("the installed job does not run scripts/daily_job.py: reinstall it")
    r = h["last_run"]
    if r is None:
        p.append("no morning run recorded yet")
    else:
        if not r["ok"]:
            p.append(f"the last morning run failed at {r['failed']}")
        if r["age_hours"] > 26:
            p.append("no morning run in the last 26 hours")
    d = h["downloads"]
    if d["overlaps"]:
        p.append(f"overlapping day files: {d['overlaps']}")
    if d["missing_before_yesterday"]:
        p.append(f"days not downloaded: {d['missing_before_yesterday']}")
    if h["sessions"]["exchange_sessions_without_data"]:
        p.append(f"exchange sessions with no data: {h['sessions']['exchange_sessions_without_data']}")
    i = h["integrity"]
    if not i["registered"]:
        p.append("pre-registration v3 is not registered")
    elif i["changed"]:
        p.append(f"files registered by pre-registration v3 changed: {i['changed']}")
    sh = h["shadow"]
    if sh.get("exists"):
        if sh["pending"]:
            p.append(f"finished sessions the shadow scanner has not run: {sh['pending']}")
        if sh["holes_open"] or sh["rejects"]:
            p.append(f"shadow data problems: {sh['holes_open']} open holes, {sh['rejects']} rejected bars")
    return p


def gather(check_network: bool = True, store: Path = STORE) -> dict:
    _, bars, degraded = fresh_bars()
    s = sessions(bars, degraded)
    table = s.pop("table")
    h = {"generated": datetime.now().astimezone().isoformat(timespec="seconds"), "schedule": schedule(), "last_run": last_run(),
         "downloads": downloads(check_network), "sessions": s, "integrity": integrity(), "shadow": shadow(table, store), "latest": latest(store),
         "price": latest_price(store), "store": str(store)}
    h["problems"] = problems(h)
    return h
