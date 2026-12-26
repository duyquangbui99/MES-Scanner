"""Fetch MES / MNQ 1-minute bars from Databento (CME Globex, dataset GLBX.MDP3).

Phase 0 of PLAN.md. Dry run by default: prints the dataset's available range and the exact
cost, and downloads nothing. Add --download to fetch.

    uv run python scripts/fetch_databento.py                       # dry run, both symbols, full range
    uv run python scripts/fetch_databento.py --symbols MES --start 2025-01-01
    uv run python scripts/fetch_databento.py --symbols MES --start 2025-01-01 --download

Bars are per contract (MESZ6, MESH7, ...), never stitched, and prices stay raw. One Parquet file
per symbol and year in data/raw/, so an interrupted run resumes and a finished year is not paid for twice.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

import databento as db
import pandas as pd
from dotenv import load_dotenv

DATASET = "GLBX.MDP3"
SCHEMA = "ohlcv-1m"
MES_LAUNCH = date(2019, 5, 6)  # MES began trading in May 2019; MNQ the same day
ROOT = Path(__file__).resolve().parents[1]


def parent(symbol: str) -> str:
    return f"{symbol}.FUT"  # every outright contract of the product, from one request


def year_chunks(start: date, end: date) -> list[tuple[date, date]]:
    """Calendar-year pieces [start, end), so each file is a whole year (or the requested part)."""
    out = []
    cur = start
    while cur < end:
        nxt = min(date(cur.year + 1, 1, 1), end)
        out.append((cur, nxt))
        cur = nxt
    return out


def target(out_dir: Path, symbol: str, lo: date, hi: date) -> Path:
    return out_dir / f"{symbol}_{lo.isoformat()}_{hi.isoformat()}.parquet"


def tidy(df: pd.DataFrame) -> pd.DataFrame:
    """Keep the raw contract and the UTC bar-open time; rename to the scanner's column names."""
    df = df.rename(columns={"open": "o", "high": "h", "low": "l", "close": "c", "volume": "v"})
    df.index.name = "t"  # ts_event: the bar's OPEN time, UTC
    return df[["instrument_id", "symbol", "o", "h", "l", "c", "v"]]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--symbols", nargs="+", default=["MES", "MNQ"])
    ap.add_argument("--start", type=date.fromisoformat, default=MES_LAUNCH)
    ap.add_argument("--end", type=date.fromisoformat, default=None, help="exclusive; default: the dataset's last full day")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "raw")
    ap.add_argument("--download", action="store_true", help="fetch for real (without it, only prices the request)")
    args = ap.parse_args()

    load_dotenv(ROOT / ".env")
    key = os.environ.get("DATABENTO_API_KEY")
    if not key:
        print("DATABENTO_API_KEY is not set (put it in .env)", file=sys.stderr)
        return 2
    client = db.Historical(key)

    rng = client.metadata.get_dataset_range(DATASET)
    ds_start = pd.Timestamp(rng["start"]).date()
    ds_end = pd.Timestamp(rng["end"]).date()  # the last instant available; the day itself may be partial
    start = max(args.start, ds_start)
    end = min(args.end or ds_end, ds_end)
    print(f"{DATASET}: available {ds_start} -> {ds_end}; asking for {start} -> {end} (end exclusive)")
    if start >= end:
        print("nothing to fetch in that range", file=sys.stderr)
        return 2

    total = 0.0
    todo: list[tuple[str, date, date]] = []
    for sym in args.symbols:
        for lo, hi in year_chunks(start, end):
            have = target(args.out, sym, lo, hi).exists()
            cost = 0.0 if have else client.metadata.get_cost(
                dataset=DATASET, symbols=[parent(sym)], stype_in="parent", schema=SCHEMA,
                start=lo.isoformat(), end=hi.isoformat(),
            )
            total += cost
            print(f"  {sym} {lo} -> {hi}: {'already downloaded' if have else f'${cost:,.2f}'}")
            if not have:
                todo.append((sym, lo, hi))
    print(f"total to pay: ${total:,.2f} across {len(todo)} file(s)")

    if not args.download:
        print("dry run: nothing downloaded. Add --download to fetch.")
        return 0

    args.out.mkdir(parents=True, exist_ok=True)
    for sym, lo, hi in todo:
        store = client.timeseries.get_range(
            dataset=DATASET, symbols=[parent(sym)], stype_in="parent", schema=SCHEMA,
            start=lo.isoformat(), end=hi.isoformat(),
        )
        df = tidy(store.to_df(price_type="float", pretty_ts=True, map_symbols=True))
        path = target(args.out, sym, lo, hi)
        tmp = path.with_suffix(".tmp")
        df.to_parquet(tmp)  # write whole, then rename, so a half-written file is never taken for a finished year
        tmp.replace(path)
        print(f"  wrote {path.name}: {len(df):,} bars, {df['symbol'].nunique()} contracts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
