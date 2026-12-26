"""Build an edge report for every entry in config/edges.yaml: reports/edges/<slug>/{report.md, curve.png, stats.json} and reports/edges/index.md.

    uv run python scripts/build_edges.py

Development data only (never the holdout). Simulates each edge's signals as isolated 1-contract trades at normal fills and at
doubled slippage. Reads and writes nothing in experiments/log.jsonl: it re-reports earlier experiments, it does not run new ones.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import backtest as bt  # noqa: E402
from quant import config as qc  # noqa: E402
from quant import data as qd  # noqa: E402
from quant import edge_report as er  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import rules as qr  # noqa: E402
from quant import setups as qs  # noqa: E402


def main() -> None:
    cfg = qc.load()
    reg = yaml.safe_load((ROOT / "config" / "edges.yaml").read_text())
    split = er.Split(pd.Timestamp(reg["split"]["discovery_end"]), pd.Timestamp(reg["split"]["validation_end"]))
    pv = cfg.instrument.point_value
    bars, _ = qd.load_clean(ROOT / "data" / "clean", cfg.instrument.name)
    assert bars["trading_day"].max() <= split.validation_end, "the development data must end where the validation period ends"
    tape = bt.Tape.from_bars(bars)
    frames: dict[int, pd.DataFrame] = {}  # one feature frame per bar size, built once

    def frame(tf: int) -> pd.DataFrame:
        if tf not in frames:
            frames[tf] = qr.add_columns(qf.build_features(bars, cfg, tf), tf)
        return frames[tf]

    base = qs.find_signals(frame(5), cfg)
    rules = {r.__name__: r for rs in qr.ROUNDS.values() for r in rs}
    tf_of = {r.__name__: qr.FRAME_MINUTES[n] for n, rs in qr.ROUNDS.items() for r in rs}
    n_tried = len(reg["edges"])
    out_root = ROOT / "reports" / "edges"
    cards = []
    for e in reg["edges"]:
        rule = rules.get(e.get("rule"))
        if rule is not None and getattr(rule, "direct", False):
            normal = rule(bars, cfg)
            worst = normal.assign(pnl_pts=normal["pnl_pts"] - 2 * cfg.costs.slippage_ticks * cfg.instrument.tick)  # one more tick each way
        else:
            s = base[base["setup"] == e["slug"]] if e["source"] == "baseline" else qr.signals(frame(tf_of[e["rule"]]), cfg, rule)
            normal = bt.simulate_all(tape, s.reset_index(drop=True), cfg)
            worst = bt.simulate_all(tape, s.reset_index(drop=True), cfg, slip_mult=2.0)
        status, fails = er.verdict(normal, split, n_tried=n_tried)
        h = er.headline(normal, pv)
        live = pd.Timestamp(e["live_start"]) if e.get("live_start") else None
        note = f"Live since {live.date()}." if live else "Live tracking: not started. No live trades yet."
        d = out_root / e["slug"]
        d.mkdir(parents=True, exist_ok=True)
        er.curve_png(normal, pv, split, d / "curve.png", e["name"], live)
        (d / "report.md").write_text(er.render(e["name"], e["description"], e["market"], h, er.per_year(normal, pv), er.allocation(normal, pv, split),
                                               status, fails, h["total_usd"], float(worst["pnl_pts"].sum() * pv), split, e["stage"], note))
        (d / "stats.json").write_text(json.dumps({"status": status, "fails": fails, **h}, indent=1, default=float))
        cards.append({"edge": e["name"], "status": status, "trades": h["trades"], "P/L": er.money(h["total_usd"]), "win": f"{h['win_rate']:.1%}",
                      "breakeven": f"{h['breakeven_win_rate']:.1%}", "max DD": er.money(-h["max_drawdown_usd"]), "PF": round(h["profit_factor"], 2),
                      "exp/trade": er.money(h["expectancy_usd"]), "report": f"[open]({e['slug']}/report.md)"})
        print(f"{status:9s} {e['slug']:15s} {h['trades']:>6,} trades  win {h['win_rate']:.1%} (breakeven {h['breakeven_win_rate']:.1%})  {er.money(h['total_usd']):>10s}  PF {h['profit_factor']:.2f}"
              + (f"  | {fails[0]}" if fails else ""))
    index = ["# Edges", "", f"MES futures, 1 contract, net of costs. Development data 2019-05 to {split.validation_end.date()}; holdout untouched. "
             f"Each edge is Rejected unless it clears every check in `quant/edge_report.py: verdict`; the validation test tightens with the {n_tried} rules tried.", "",
             pd.DataFrame(cards).to_markdown(index=False), ""]
    (out_root / "index.md").write_text("\n".join(index))
    print(f"\nwrote {len(cards)} reports to {out_root}")


if __name__ == "__main__":
    main()
