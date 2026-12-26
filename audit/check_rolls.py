"""Audit 6: which roll rule keeps the traded contract liquid? Judged only on volume (never on trading results), development data only.

For each rule: on how many days the traded contract was NOT that day's volume leader, and its share of the day's volume on those days.

    uv run python audit/check_rolls.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import data as qd  # noqa: E402

END = {"MES": "2026-03-25", "ES": "2019-05-07"}  # the MES holdout is excluded


def main() -> None:
    for root in ("MES", "ES"):
        raw = qd.load_raw(ROOT / "data" / "raw", root)
        raw = raw[qd.is_outright(raw["symbol"], root) & (raw.index < END[root])].copy()
        raw["trading_day"] = qd.trading_day(raw.index)
        first = raw.index.min().year
        vol = raw.groupby(["trading_day", "symbol"])["v"].sum().unstack(fill_value=0)
        share = vol.div(vol.sum(axis=1), axis=0)
        print(f"\n{root}: {len(vol)} trading days")
        for name, fn in (("volume (previous session's leader)", qd.front_months), ("calendar (session after CME's roll date)", qd.calendar_front_months)):
            chosen, _ = fn(raw, first)
            s = share.reindex(chosen.index)
            mine = s.to_numpy()[np.arange(len(s)), s.columns.get_indexer(chosen)]
            lead = s.idxmax(axis=1) == chosen
            years = pd.Series(~lead.to_numpy(), index=chosen.index).groupby(chosen.index.year).sum()
            print(f"  {name:42s} days not the leader {int((~lead).sum()):3d} | its share on those days: median {np.median(mine[~lead.to_numpy()]):.0%}, "
                  f"min {mine[~lead.to_numpy()].min():.0%} | by year {years.to_dict()}")


if __name__ == "__main__":
    main()
