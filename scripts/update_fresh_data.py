"""Download MES 1-minute bars after the spent holdout, one UTC day per file, and report how many complete fresh sessions pre-registration v3 has.

    uv run python scripts/update_fresh_data.py             # fetch every complete missing day, refresh the vendor's degraded-day list, report
    uv run python scripts/update_fresh_data.py --dry-run   # show what would be fetched and what it would cost; fetch nothing
    scripts/schedule-fresh-data.sh install                 # run it daily with launchd (through scripts/daily_job.py)

It never evaluates anything: no outcome, no forecast, no score. When a milestone (60, 125 or 250 sessions) is reached it says which command
to run; running it stays a deliberate step. Status is written to data/fresh_status.json, output to logs/fresh_data.log when scheduled.
"""

from __future__ import annotations

import argparse
import json
import os
import runpy
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import data as qd  # noqa: E402
from quant import fresh as fr  # noqa: E402

DATASET, SCHEMA, ROOT_SYMBOL = "GLBX.MDP3", "ohlcv-1m", "MES"
RAW = ROOT / "data" / "raw"
COLUMNS = ["instrument_id", "symbol", "o", "h", "l", "c", "v"]
DTYPES = {"instrument_id": "uint32", "symbol": "string", "o": "float64", "h": "float64", "l": "float64", "c": "float64", "v": "uint64"}


def empty_day() -> pd.DataFrame:
    """A day with no trading (weekend, holiday), typed like the vendor's files so concatenating it never changes a column's type."""
    return pd.DataFrame({c: pd.Series(dtype=t) for c, t in DTYPES.items()}, index=pd.DatetimeIndex([], tz="UTC", name="t", dtype="datetime64[ns, UTC]"))


def tidy(df: pd.DataFrame) -> pd.DataFrame:
    """As scripts/fetch_databento.py: the raw contract and the UTC bar-open time, renamed to the scanner's columns."""
    df = df.rename(columns={"open": "o", "high": "h", "low": "l", "close": "c", "volume": "v"})
    df.index.name = "t"
    return df[COLUMNS]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-cost", type=float, default=1.0, help="refuse to spend more than this many dollars in one run")
    args = ap.parse_args(argv)
    print(f"--- {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} update_fresh_data")
    if fr.overlaps(RAW, ROOT_SYMBOL):
        print(f"REFUSING: raw files overlap and would duplicate bars: {fr.overlaps(RAW, ROOT_SYMBOL)}", file=sys.stderr)
        return 2

    import databento as db

    load_dotenv(ROOT / ".env")
    client = db.Historical(os.environ["DATABENTO_API_KEY"])
    rng = client.metadata.get_dataset_range(DATASET)
    available_end = pd.Timestamp(rng["end"]).tz_convert("UTC").tz_localize(None).normalize()  # only whole days before this are complete
    today = pd.Timestamp(datetime.now(timezone.utc).date())
    until = min(available_end, today)
    todo = fr.missing_days(RAW, ROOT_SYMBOL, until)
    if todo:
        cost = client.metadata.get_cost(dataset=DATASET, symbols=[f"{ROOT_SYMBOL}.FUT"], stype_in="parent", schema=SCHEMA,
                                        start=todo[0].date().isoformat(), end=(todo[-1] + pd.Timedelta(days=1)).date().isoformat())
        print(f"missing days: {len(todo)} ({todo[0].date()} .. {todo[-1].date()}), cost about ${cost:.2f}")
        if cost > args.max_cost:
            print(f"REFUSING: ${cost:.2f} is over --max-cost ${args.max_cost:.2f}", file=sys.stderr)
            return 2
    else:
        print(f"no missing days before {until.date()}")
    if args.dry_run:
        print("dry run: nothing fetched")
        return 0

    for day in todo:
        store = client.timeseries.get_range(dataset=DATASET, symbols=[f"{ROOT_SYMBOL}.FUT"], stype_in="parent", schema=SCHEMA,
                                            start=day.date().isoformat(), end=(day + pd.Timedelta(days=1)).date().isoformat())
        df = store.to_df(price_type="float", pretty_ts=True, map_symbols=True)
        df = tidy(df).astype(DTYPES) if len(df) else empty_day()
        path = RAW / fr.day_file(ROOT_SYMBOL, day)
        tmp = path.with_suffix(".tmp")
        df.to_parquet(tmp)
        tmp.replace(path)  # a day file exists only once complete, so an interrupted run resumes cleanly
        print(f"  {path.name}: {len(df):,} bars")
    if fr.overlaps(RAW, ROOT_SYMBOL):
        print(f"ERROR: files now overlap: {fr.overlaps(RAW, ROOT_SYMBOL)}", file=sys.stderr)
        return 2

    runpy.run_path(str(ROOT / "scripts" / "fetch_conditions.py"), run_name="__main__")  # the vendor's degraded-day list, free

    raw = qd.load_raw(RAW, ROOT_SYMBOL)
    dup = raw.reset_index().duplicated(["t", "symbol"]).sum()
    if dup:
        print(f"ERROR: {dup} duplicated bars in data/raw", file=sys.stderr)
        return 2
    bars, _, _ = qd.continuous(raw[raw.index >= (fr.FRESH_AFTER - pd.Timedelta(days=60)).tz_localize("UTC")], ROOT_SYMBOL, qd.DEFAULT_ROLL[ROOT_SYMBOL])
    bars = qd.flag_degraded(bars, json.loads((ROOT / "data" / "degraded_days.json").read_text())["days"])
    sessions = fr.fresh_sessions(bars)
    status = fr.milestone_status(len(sessions))
    from quant import prereg as pr
    table = pr.sessions_table(bars)
    status["not_counted"] = {str(d.date()): r for d, r in table.loc[~table["complete"], "reason"].items()}
    if sessions:
        expected = [d for d in fr.expected_sessions(sessions[0], sessions[-1]) if d > fr.FRESH_AFTER]
        status["missing_sessions"] = [d.date().isoformat() for d in expected if d not in set(sessions)]
        status["first"], status["last"] = sessions[0].date().isoformat(), sessions[-1].date().isoformat()
    status["updated"] = datetime.now().isoformat(timespec="seconds")
    (ROOT / "data" / "fresh_status.json").write_text(json.dumps(status, indent=1))
    print(f"complete fresh sessions for pre-registration v3: {status['fresh_sessions']} (next milestone {status['next_milestone']}, "
          f"{status['sessions_to_next']} to go)" + (f"; MISSING from the vendor: {status['missing_sessions']}" if status.get("missing_sessions") else ""))
    for m in status["reached"]:
        kind = {60: "interim-60", 125: "interim-125", 250: "result"}[m]
        print(f"  milestone {m} reached: when ready, run  uv run python scripts/test_vol_model_v3.py --evaluate {kind}  (each runs once)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
