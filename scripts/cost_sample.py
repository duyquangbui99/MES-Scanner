"""Measure real trading costs: the TBBO sample (every MES trade with the best bid and ask at that moment), chosen BEFORE any of it is seen.

    uv run python scripts/cost_sample.py --build      # choose the sample and write config/cost_sample.yaml (no data, no cost)
    uv run python scripts/cost_sample.py --quote      # exact price of the sample from Databento (free)
    uv run python scripts/cost_sample.py --download   # fetch it into data/tbbo/ (spends credits; resumes, never pays twice)
    What was bought (2026-12-26, before any TBBO data was seen; quoted $11.29): --windows-only --after 5, i.e. all 242 event windows, each from
    1 minute before to 5 minutes after the event; the 20 full sessions were left out to save credits, and --per-kind was not used.

Sample (development period only, the last 12 months: 2025-04-01 to 2026-03-24; degraded days excluded; front contract only):
  * 20 random full sessions, 8:30-15:00 CT: the everyday spread and what a market order costs at ordinary 5-minute closes
  * a window from 1 minute before to 10 minutes after every thrust bar and every opening-gap event (quant/events.py), where the backtests
    assume the same 1-tick slippage as anywhere else
  * 12:50-13:20 CT on every FOMC day: the statement
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import events as qe  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import research as rs  # noqa: E402
from quant import rules as qr  # noqa: E402
from quant import volmodel as vm  # noqa: E402

DATASET, SCHEMA = "GLBX.MDP3", "tbbo"
FIRST, LAST = pd.Timestamp("2025-04-01"), pd.Timestamp("2026-03-24")
N_DAYS, SEED = 20, 2027
SAMPLE = ROOT / "config" / "cost_sample.yaml"
OUT = ROOT / "data" / "tbbo"
CT = "America/Chicago"


def ct(day: pd.Timestamp, hhmm: str) -> pd.Timestamp:
    return pd.Timestamp(f"{day.date()} {hhmm}", tz=CT).tz_convert("UTC")


def build() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    days = bars.groupby("trading_day").agg(contract=("contract", "first"), bad=("degraded", "max"))
    ok = days[(days.index >= FIRST) & (days.index <= LAST) & ~days["bad"]]
    rng = np.random.default_rng(SEED)
    full = sorted(pd.Timestamp(d) for d in rng.choice(ok.index, N_DAYS, replace=False))
    f = rs.add_research_columns(qr.add_columns(qf.build_features(bars[bars["trading_day"] >= FIRST - pd.Timedelta(days=60)], cfg, 5), 5))
    ev = pd.concat([qe.EVENTS[n](f, cfg)[qe.COLS].assign(event=n) for n in ("thrust_bar", "opening_gap")])
    ev = ev[(ev["trading_day"] >= FIRST) & (ev["trading_day"] <= LAST) & ev["trading_day"].isin(ok.index)]
    windows = [{"kind": e.event, "day": str(e.trading_day.date()), "contract": ok.loc[e.trading_day, "contract"], "side": int(e.side),
                "decision": e.decision.isoformat(), "start": (e.decision - pd.Timedelta(minutes=1)).isoformat(),
                "end": (e.decision + pd.Timedelta(minutes=10)).isoformat()} for e in ev.itertuples()]
    fomc = sorted(d for d in vm.macro_days(ROOT / "config" / "news_events.yaml")["fomc"] if d in ok.index)
    windows += [{"kind": "fomc", "day": str(d.date()), "contract": ok.loc[d, "contract"], "side": 0, "decision": ct(d, "13:00").isoformat(),
                 "start": ct(d, "12:50").isoformat(), "end": ct(d, "13:20").isoformat()} for d in fomc]
    sessions = [{"kind": "full session", "day": str(d.date()), "contract": ok.loc[d, "contract"], "start": ct(d, "08:30").isoformat(),
                 "end": ct(d, "15:00").isoformat()} for d in full]
    SAMPLE.write_text(yaml.safe_dump({"note": "chosen by scripts/cost_sample.py --build before any TBBO data was seen; do not edit",
                                      "period": [str(FIRST.date()), str(LAST.date())], "seed": SEED, "sessions": sessions, "windows": windows}, sort_keys=False))
    kinds = pd.Series([w["kind"] for w in windows]).value_counts().to_dict()
    print(f"sample: {len(sessions)} full sessions, windows {kinds} -> {SAMPLE}")


WINDOWS_ONLY = False  # set by --windows-only: the event windows without the 20 full sessions
AFTER_MINUTES = None  # set by --after: cut every event window to [decision - 1 min, decision + this]
PER_KIND = None       # set by --per-kind: a random subset of at most this many windows of each kind (seeded, chosen before any data)


def pieces() -> list[dict]:
    s = yaml.safe_load(SAMPLE.read_text())
    ws = s["windows"]
    if AFTER_MINUTES is not None:
        ws = [{**w, "start": (pd.Timestamp(w["decision"]) - pd.Timedelta(minutes=1)).isoformat(),
               "end": (pd.Timestamp(w["decision"]) + pd.Timedelta(minutes=AFTER_MINUTES)).isoformat()} for w in ws]
    if PER_KIND is not None:
        rng = np.random.default_rng(SEED)
        keep = []
        for kind in sorted({w["kind"] for w in ws}):
            k = [w for w in ws if w["kind"] == kind]
            keep += [k[i] for i in sorted(rng.choice(len(k), min(PER_KIND, len(k)), replace=False))]
        ws = keep
    return ws if WINDOWS_ONLY else s["sessions"] + ws


def piece_file(p: dict) -> Path:
    return OUT / f"{p['contract']}_{pd.Timestamp(p['start']).strftime('%Y%m%dT%H%M')}_{pd.Timestamp(p['end']).strftime('%H%M')}.parquet"


def client():
    import databento as db
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    return db.Historical(os.environ["DATABENTO_API_KEY"])


MERGE_GAP = pd.Timedelta(0)  # Databento bills every request for at least ~1.6 MB ($0.042), so windows this close share one request


def merged(ps: list[dict]) -> list[dict]:
    """Requests for the same contract that overlap or are within MERGE_GAP of each other are fetched as one (cheaper: the per-request minimum)."""
    out = []
    for p in sorted(ps, key=lambda p: (p["contract"], p["start"])):
        if out and out[-1]["contract"] == p["contract"] and pd.Timestamp(p["start"]) <= pd.Timestamp(out[-1]["end"]) + MERGE_GAP:
            out[-1]["end"] = max(out[-1]["end"], p["end"])
        else:
            out.append({"contract": p["contract"], "start": p["start"], "end": p["end"]})
    return out


def quote() -> float:
    c = client()
    total = 0.0
    reqs = merged(pieces())
    for p in reqs:
        total += c.metadata.get_cost(dataset=DATASET, symbols=[p["contract"]], stype_in="raw_symbol", schema=SCHEMA, start=p["start"], end=p["end"])
    print(f"{len(reqs)} requests (after merging overlaps), total ${total:.2f}")
    return total


def download() -> None:
    c = client()
    OUT.mkdir(parents=True, exist_ok=True)
    reqs = merged(pieces())
    todo = [p for p in reqs if not piece_file(p).exists()]
    print(f"{len(reqs)} requests, {len(reqs) - len(todo)} already on disk")
    for p in todo:
        store = c.timeseries.get_range(dataset=DATASET, symbols=[p["contract"]], stype_in="raw_symbol", schema=SCHEMA, start=p["start"], end=p["end"])
        df = store.to_df(price_type="float", pretty_ts=True, map_symbols=True)
        path = piece_file(p)
        tmp = path.with_suffix(".tmp")
        df.to_parquet(tmp)
        tmp.replace(path)
    print(f"done: {len(list(OUT.glob('*.parquet')))} files in {OUT}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--quote", action="store_true")
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--windows-only", action="store_true", help="only the event windows (the choice made on 2026-12-26)")
    ap.add_argument("--after", type=int, default=None, help="minutes after each event to keep (bought: 5, the choice made on 2026-12-26)")
    ap.add_argument("--per-kind", type=int, default=None, help="at most this many windows of each kind, chosen at random (seeded)")
    a = ap.parse_args()
    global WINDOWS_ONLY, AFTER_MINUTES, PER_KIND
    WINDOWS_ONLY, AFTER_MINUTES, PER_KIND = a.windows_only, a.after, a.per_kind
    if a.build:
        if SAMPLE.exists():
            sys.exit(f"{SAMPLE} exists: the sample is frozen once built")
        build()
    if a.quote:
        quote()
    if a.download:
        download()


if __name__ == "__main__":
    main()
