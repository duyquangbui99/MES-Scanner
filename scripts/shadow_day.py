"""Next-morning shadow (D3-D4): replay each finished fresh session from the daily download through the shadow scanner, log a forecast at
every 5-minute close, and log the outcomes. Buys nothing: it reads the day files scripts/update_fresh_data.py already downloaded.

    uv run python scripts/shadow_day.py               # every finished fresh session the shadow log has not finished, oldest first
    uv run python scripts/shadow_day.py --rehearse    # the same loop on six development sessions, checked against the research's batch values

The log is data/live/shadow.sqlite, apart from the pre-registration. Only counts are printed: forecast accuracy on fresh sessions stays sealed
until pre-registration v3 is judged (docs/live_shadow.md). Refuses to run if a file registered by pre-registration v3 has changed. Safe to
run again at any time: a finished session is skipped, and one left unfinished by an interrupted run is completed without duplicating anything.
Research only: no orders, no BUY or SELL.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from live.feeds import ReplayFeed  # noqa: E402
from live.forecasts import ForecastLog, RunInfo  # noqa: E402
from live.ingest import FrameBackfill, Ingestor  # noqa: E402
from live.outcomes import table as outcome_table  # noqa: E402
from live.shadow import finished_days, run_session  # noqa: E402
from live.store import Store  # noqa: E402
from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import prereg as pr  # noqa: E402
from quant import replay as rp  # noqa: E402
from quant import scanner as sc  # noqa: E402
from scripts.ingest_rehearsal import load_raw_dev  # noqa: E402
from scripts.replay_parity import pick_sessions  # noqa: E402

STORE = ROOT / "data" / "live" / "shadow.sqlite"
LOG = ROOT / "experiments" / "log.jsonl"
HISTORY = 60  # sessions handed to the ingestor (the parity harness shows 50 reproduce the research exactly)


def checks() -> tuple[str, str]:
    """Refuse if pre-registration v3 is missing or any of its registered files changed. Returns (models hash, code version)."""
    rows = [json.loads(l) for l in LOG.read_text().splitlines()]
    reg = [r for r in rows if r["name"] == f"prereg:{sc.PREREG}:registered"]
    if not reg:
        sys.exit("pre-registration v3 is not registered")
    bad = pr.changed(reg[-1]["results"]["hashes"], ROOT)
    if bad:
        sys.exit(f"files registered by pre-registration v3 changed: {bad}; the shadow scanner would not run the registered models")
    models = {k: v for k, v in reg[-1]["results"]["hashes"].items() if k.startswith("models/")}
    models_sha = hashlib.sha256(json.dumps(models, sort_keys=True).encode()).hexdigest()[:16]
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()  # noqa: E731
    return models_sha, git("rev-parse", "--short", "HEAD") + ("+dirty" if git("status", "--porcelain") else "")


def run_day(store: Store, bars: pd.DataFrame, raw: pd.DataFrame, raw_day: pd.Series, day: pd.Timestamp, degraded: set, cfg, models,
            info: RunInfo) -> tuple[Ingestor, ForecastLog, dict]:
    days = sorted(bars["trading_day"].unique())
    i = days.index(day)
    hist = bars[(bars["trading_day"] < day) & (bars["trading_day"] >= days[max(i - HISTORY, 0)])]
    seed = raw[(raw_day == days[i - 1]).to_numpy()]
    live = raw[(raw_day == day).to_numpy()]
    ing = Ingestor(store, hist, seed, backfill=FrameBackfill(live), degraded=degraded)  # the download is the vendor's full record
    log = ForecastLog(store)
    counts = asyncio.run(run_session(ReplayFeed(live), ing, log, day, cfg, models, info, sc.EVENTS))
    return ing, log, counts


def pending(store: Store, table: pd.DataFrame) -> list[pd.Timestamp]:
    """Fresh sessions that are over in the data and that the shadow log has not finished, oldest first."""
    done = finished_days(store)
    return [d for d in table.index[table["over"]] if str(d.date()) not in done] if len(table) else []


def run_pending(store: Store, bars: pd.DataFrame, raw: pd.DataFrame, table: pd.DataFrame, degraded: set, cfg, models, info: RunInfo) -> list:
    raw_day = pd.Series(qd.trading_day(raw.index), index=raw.index)
    out = []
    for day in pending(store, table):
        t0 = time.perf_counter()
        _, _, counts = run_day(store, bars, raw, raw_day, day, degraded, cfg, models, info)
        print(f"{day.date()}: decisions {counts['decisions']}, outcomes {counts['outcomes']}  ({time.perf_counter() - t0:.0f}s)")
        out.append((day, counts))
    return out


def fresh(cfg, models, info: RunInfo, degraded: set) -> None:
    raw = qd.load_raw(ROOT / "data" / "raw", "MES")
    bars = qd.flag_degraded(qd.continuous(raw, "MES", qd.DEFAULT_ROLL["MES"])[0], degraded)
    table = pr.sessions_table(bars)
    store = Store(STORE)
    todo = pending(store, table)
    print(f"finished fresh sessions: {int(table['over'].sum()) if len(table) else 0}; finished in the shadow log: {len(finished_days(store))}; "
          f"to run: {len(todo)}")
    run_pending(store, bars, raw, table, degraded, cfg, models, info)


def rehearse(cfg, models, degraded: set) -> int:
    clean = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    raw = load_raw_dev()
    raw_day = pd.Series(qd.trading_day(raw.index), index=raw.index)
    days = sorted(clean["trading_day"].unique())
    picked = [(d, w) for d, w in pick_sessions(clean) if "roll" in w or "half" in w or "FOMC" in w][:5] + [(pd.Timestamp("2025-01-15"), "ordinary")]
    info = RunInfo("rehearsal", "replay", "HAR-style", "rehearsal", "dev", "dev")
    bad = 0
    for day, why in picked:
        t0 = time.perf_counter()
        i = days.index(day)
        window = clean[(clean["trading_day"] >= days[i - HISTORY]) & (clean["trading_day"] <= day)]
        _, vf = rp.batch_frames(window, cfg)
        ing, log, counts = run_day(Store(), clean, raw, raw_day, day, degraded, cfg, models, info)
        fc, out = log.forecasts(), outcome_table(ing)
        diff = 0
        for at, g in fc.groupby("at"):
            want = sc.forecast_values(vf.loc[[at]], models)
            got = {(h, m): (p, lo, hi) for h, m, p, lo, hi in zip(g["horizon"], g["model"], g["log_range"], g["log_lo"], g["log_hi"])}
            diff += set(got) != set(want) or any(not np.allclose(got[k], want[k], rtol=rp.TOL, atol=rp.TOL) for k in want)
        ok = out[out["status"] == "ok"]
        odiff = sum(not np.isclose(y, vf.loc[at, f"y_{h}"], rtol=0, atol=1e-12) for at, h, y in zip(ok["at"], ok["horizon"], ok["log_range"]))
        missing = int(vf.loc[vf["trading_day"] == day, [f"y_{h}" for h in (15, 30, 60)]].notna().sum().sum()) - len(ok)
        bad += diff + odiff + abs(missing)
        print(f"{day.date()} decisions {counts['decisions']}, forecasts differing from batch: {diff}, outcomes {counts['outcomes']}, "
              f"differing: {odiff}, batch outcomes not logged: {missing}  ({time.perf_counter() - t0:.0f}s) [{why}]")
    print("\nall equal to the batch research" if not bad else f"\n{bad} differences")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rehearse", action="store_true")
    a = ap.parse_args(argv)
    models_sha, code = checks()
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    models = sc.load_models()
    degraded = set(json.loads((ROOT / "data" / "degraded_days.json").read_text())["days"])
    if a.rehearse:
        return rehearse(cfg, models, degraded)
    policy, status = sc.forecast_policy()
    fresh(cfg, models, RunInfo("next-morning replay", "databento download", policy, status, models_sha, code), degraded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
