"""Audit 2: data integrity on MES development data and ES 2010-19 (the MES holdout is never read).

Grid back-fill exposure, timestamp convention, session edges, early closes, contract rolls and the size of a minute's range (cost realism).

    uv run python audit/check_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import research as rs  # noqa: E402
from quant import rules as qr  # noqa: E402

CT = "America/Chicago"


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    for ds in ("MES", "ES"):
        bars = qd.load_clean(ROOT / "data" / "clean", ds)[0]
        print(f"\n================ {ds}: {bars['trading_day'].min().date()} -> {bars['trading_day'].max().date()} ================")
        local = bars.index.tz_convert(CT)
        mod = local.hour * 60 + local.minute

        # --- timestamps: Databento stamps a bar with its OPEN time; the 5 PM CT session open then has a bar stamped 17:00
        first = pd.Series(mod, index=bars.index).groupby(bars["trading_day"].to_numpy()).first()
        print(f"sessions whose first bar is stamped exactly 17:00 CT: {(first == 1020).mean():.1%}; 17:01: {(first == 1021).mean():.1%}; other: {(~first.isin([1020, 1021])).mean():.1%}")
        rth = pd.Series(mod, index=bars.index)[(mod >= 510) & (mod < 900)].groupby(bars["trading_day"].to_numpy()[(mod >= 510) & (mod < 900)]).first()
        print(f"days whose first RTH bar is stamped 8:30 CT: {(rth == 510).mean():.1%}")
        brk = (mod >= 960) & (mod < 1020)
        print(f"bars in the 4-5 PM CT maintenance hour: {int(brk.sum())} ({sorted(set(local[brk].year))[:6]})")

        # --- grid back-fill and forward-fill exposure
        sel = (mod >= rs.DAY_OPEN) & (mod < rs.DAY_OPEN + rs.DAY_LEN)
        slot = pd.Series(np.asarray(mod)[sel] - rs.DAY_OPEN, index=bars.index[sel])
        g = slot.groupby(bars["trading_day"].to_numpy()[sel])
        first_slot, last_slot, present = g.min(), g.max(), g.size()
        lead = first_slot[first_slot > 0]
        print(f"grid days {len(first_slot)}: days with missing minutes at 8:30 that bfill fills FROM THE FUTURE: {len(lead)} (slots filled: {int(lead.sum())}, worst {int(lead.max()) if len(lead) else 0} min)")
        early = last_slot[last_slot < 390]  # last real minute before 15:00 CT: an early close (or a halt)
        print(f"early-close days (no trade from 15:00 CT; the grid carries the last price flat to 16:00): {len(early)}")
        print("   e.g. " + ", ".join(f"{d.date()} (last {rs.DAY_OPEN // 60 + (rs.DAY_OPEN % 60 + int(s)) // 60}:{(rs.DAY_OPEN % 60 + int(s)) % 60:02d})" for d, s in early.head(6).items()))
        print(f"real 1-minute bars per grid slot 8:30-15:00: {(present.clip(upper=450) / 450).mean():.1%} of the 8:30-16:00 grid on average")

        f = rs.add_research_columns(qr.add_columns(qf.build_features(bars, cfg, 5), 5))
        rows = rs.decision_rows(f, cfg)
        d_ix = pd.Index(first_slot.index)
        m = rows["decision_mod"].to_numpy() - rs.DAY_OPEN
        fs = first_slot.reindex(rows["trading_day"]).to_numpy()
        ls = last_slot.reindex(rows["trading_day"]).to_numpy()
        print(f"candidate entries (8:30-14:00 decisions): {len(rows):,}; entry price taken from the FUTURE by bfill: {int((m < fs).sum())}; "
              f"60-minute window running past the day's last trade (flat-filled): {int((m + 60 > ls).sum())} ({(m + 60 > ls).mean():.2%})")

        # --- rolls: was the chosen contract the day's volume leader?
        raw = qd.load_raw(ROOT / "data" / "raw", ds)
        raw = raw[qd.is_outright(raw["symbol"], ds)]
        raw = raw[raw.index <= bars.index.max()]
        raw["trading_day"] = qd.trading_day(raw.index)
        vol = raw.groupby(["trading_day", "symbol"])["v"].sum().unstack(fill_value=0)
        chosen = bars.groupby("trading_day")["contract"].first()
        vol = vol.reindex(chosen.index)
        leader = vol.idxmax(axis=1)
        share = vol.to_numpy()[np.arange(len(vol)), vol.columns.get_indexer(chosen)] / vol.sum(axis=1).to_numpy()
        not_lead = (leader != chosen)
        print(f"rolls: {bars['segment'].nunique() - 1}; days where the chosen contract was not that day's volume leader: {int(not_lead.sum())} "
              f"(its volume share on those days: median {np.median(share[not_lead.to_numpy()]):.0%}, min {share[not_lead.to_numpy()].min():.0%})")
        seg_by_day = bars.groupby("trading_day")["segment"].nunique()
        print(f"trading days that contain two contracts (a roll mid-session): {int((seg_by_day > 1).sum())}")

        # --- cost realism: how big is one minute?
        rng1 = (bars["h"] - bars["l"])[(mod >= 510) & (mod < 840)]
        print(f"1-minute range 8:30-14:00, in ticks: median {np.median(rng1) / 0.25:.0f}, 90th pct {np.percentile(rng1, 90) / 0.25:.0f}")
        evf = ROOT / "reports" / "research" / f"events_{ds}.parquet"
        if evf.exists():
            ev = pd.read_parquet(evf)
            grid = rs.Grid(bars)
            dd = grid.day_index(ev["trading_day"])
            mm = ev["decision_mod"].to_numpy() - rs.DAY_OPEN
            ok = dd >= 0
            first_min = (grid.H[dd[ok], mm[ok]] - grid.L[dd[ok], mm[ok]]) / 0.25
            for name in ("thrust_bar", "opening_gap", "sweep_reversal"):
                sel_e = (ev["event"].to_numpy()[ok] == name)
                print(f"   range of the entry minute after {name}: median {np.median(first_min[sel_e]):.0f} ticks, 90th pct {np.percentile(first_min[sel_e], 90):.0f}")


if __name__ == "__main__":
    main()
