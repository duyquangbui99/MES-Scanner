"""Measure real MES trading costs at the event moments the backtests priced at 1 tick (quant/costs.py on the TBBO sample in data/tbbo).

    uv run python scripts/measure_costs.py

Sample: config/cost_sample.yaml, as bought (scripts/cost_sample.py --windows-only --after 5): 242 events, Apr 2025 - Mar 2026, each window from
1 minute before to 5 minutes after. Every event is measured at its moment t, and also at t - 1 minute, the nearest thing to an ordinary moment
this sample has (no full sessions were bought). Writes reports/costs/report.md, measurements.csv and summary.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import costs as qc  # noqa: E402

TBBO = ROOT / "data" / "tbbo"
OUT = ROOT / "reports" / "costs"
KIND = {"thrust_bar": "thrust bar", "opening_gap": "opening gap (9:05)", "fomc": "FOMC statement (13:00)"}


def boot_mean(x: np.ndarray, reps: int = 4000, seed: int = 5) -> tuple[float, float]:
    x = x[~np.isnan(x)]
    if len(x) < 2:
        return np.nan, np.nan
    m = x[np.random.default_rng(seed).integers(len(x), size=(reps, len(x)))].mean(axis=1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def main() -> None:
    files = sorted(TBBO.glob("*.parquet"))
    raw = pd.concat(pd.read_parquet(f) for f in files)
    raw = raw.drop_duplicates(subset=["ts_event", "sequence", "symbol"])
    tapes = {c: qc.tape(g) for c, g in raw.groupby("symbol")}
    windows = yaml.safe_load((ROOT / "config" / "cost_sample.yaml").read_text())["windows"]
    rows, missing = [], 0
    for w in windows:
        tp = tapes.get(w["contract"])
        t = pd.Timestamp(w["decision"])
        end = t + pd.Timedelta(minutes=5)  # the window as bought: 1 minute before to 5 minutes after
        if tp is None or qc.entry(tp, t, 1, 0, end) is None:
            missing += 1
            continue
        rows += [{**r, "moment": "event"} for r in qc.measure(tp, t, int(w["side"]), w["kind"], end)]
        rows += [{**r, "moment": "1 minute before"} for r in qc.measure(tp, t - pd.Timedelta(minutes=1), int(w["side"]), w["kind"], end)]
    m = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    m.to_csv(OUT / "measurements.csv", index=False)

    def table(df, col):
        out = []
        for (kind, moment, L), g in df.groupby(["kind", "moment", "latency_s"]):
            x = g[col].to_numpy(float)
            lo, hi = boot_mean(x)
            out.append({"event": KIND[kind], "moment": moment, "delay (s)": L, "n": len(x), "mean": round(float(np.nanmean(x)), 2), "95% range": f"{lo:.2f} to {hi:.2f}",
                        "median": float(np.nanmedian(x)), "90th pct": float(np.nanpercentile(x, 90))})
        return pd.DataFrame(out).set_index(["event", "moment", "delay (s)"])

    spread = m[m["latency_s"] == 0].groupby(["kind", "moment"])["spread_ticks"].agg(n="size", median="median", mean="mean", one_tick=lambda s: (s == 1).mean(),
                                                                                       p90=lambda s: s.quantile(0.9))
    spread.index = spread.index.set_levels([[KIND[k] for k in spread.index.levels[0]], spread.index.levels[1]])
    stops = []
    for (kind, moment), g in m[m["latency_s"] == 0].groupby(["kind", "moment"]):
        for s in qc.STOP_POINTS:
            x = g[f"stop_{s}_ticks"].to_numpy(float)
            hit = x[~np.isnan(x)]
            lo, hi = boot_mean(hit)
            stops.append({"event": KIND[kind], "moment": moment, "stop (points)": s, "hit before the window ends": f"{len(hit)} of {len(x)}",
                          "mean slippage (ticks)": round(float(hit.mean()), 2) if len(hit) else np.nan, "95% range": f"{lo:.2f} to {hi:.2f}" if len(hit) > 1 else "",
                          "median": float(np.median(hit)) if len(hit) else np.nan, "90th pct": float(np.percentile(hit, 90)) if len(hit) else np.nan})
    ev = m[m["moment"] == "event"]
    summary = {
        "events_measured": int(m[(m["moment"] == "event") & (m["latency_s"] == 0)][["at", "kind"]].drop_duplicates().shape[0]), "events_without_data": missing,
        "entry_extra_vs_backtest_ticks": {f"{L}s": round(float(ev[ev["latency_s"] == L]["extra_vs_backtest_ticks"].mean()), 2) for L in qc.LATENCIES},
        "entry_cost_vs_mid_ticks": {f"{L}s": round(float(ev[ev["latency_s"] == L]["cost_vs_mid_ticks"].mean()), 2) for L in qc.LATENCIES},
        "stop_slippage_ticks": {f"{s}pt": round(float(np.nanmean(ev[ev["latency_s"] == 0][f"stop_{s}_ticks"])), 2) for s in qc.STOP_POINTS},
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    L = ["# Real MES trading costs at the event moments (TBBO, Apr 2025 - Mar 2026)", "",
         f"{summary['events_measured']} events measured ({missing} without data). Ticks of 0.25 points; 1 tick = $1.25 on MES. Each event is measured at its "
         "5-minute close t and, for comparison, one minute earlier. A market order sent L seconds after t meets the book quoted before the first trade at "
         "or after t + L. The backtests assume: entry at the next minute's open + 1 tick, stop 1 tick beyond its level.", "",
         "## Quoted spread when the order arrives (ticks)", spread.round(2).to_markdown(), "",
         "## Entry: ticks WORSE than the backtest's assumed fill (open + 1 tick); positive = the backtest was optimistic",
         table(m, "extra_vs_backtest_ticks").to_markdown(), "",
         "## Entry: ticks paid against the mid-price at the signal (implementation shortfall)", table(m, "cost_vs_mid_ticks").to_markdown(), "",
         "## Drift during the delay, in the event's direction (ticks; positive = price moved the event's way before the order filled)",
         table(m[m["latency_s"] > 0], "drift_ticks").to_markdown(), "",
         "## Stop slippage (ticks beyond the stop, filled at the book just after the trigger); the backtest assumes 1",
         pd.DataFrame(stops).set_index(["event", "moment", "stop (points)"]).to_markdown(), "",
         "## Limits",
         "- TBBO records the book only at trades; quote changes between trades are not seen. The book a market order meets is the one quoted before the next trade.",
         "- One contract: MES top-of-book size is not the binding constraint at this size. Larger orders would pay more.",
         "- Delay is assumed (0, 1, 5, 30 s), not measured. A webhook-to-broker path should be timed before choosing one.",
         "- Limit-order targets cannot be tested without queue position; the backtests' 'trade a tick through' rule is unchanged.",
         "- No ordinary full sessions were bought: 'one minute before' each event is the comparison, and it is not an ordinary moment either "
         "(for thrust bars it is inside the thrust bar).", ""]
    (OUT / "report.md").write_text("\n".join(L))
    print("\n".join(L))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
