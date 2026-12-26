"""Audit 1: look-ahead and live parity, on real data (development MES only; the holdout is never read).

Truncation test: features and signals computed on data cut at time T must equal, for everything visible by T, the same values computed on the
full history. A live scanner at time T only ever has the truncated data, so this is also the historical-vs-live parity test.

    uv run python audit/check_lookahead.py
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
from quant import events as qe  # noqa: E402
from quant import features as qf  # noqa: E402
from quant import research as rs  # noqa: E402
from quant import rules as qr  # noqa: E402
from quant import setups as qs  # noqa: E402
from quant import user_rules as ur  # noqa: E402

CT = "America/Chicago"
DAYS = ["2025-06-11", "2024-03-14", "2021-11-23"]  # an ordinary day, the day after a roll week day, a pre-holiday day
CUTS = ["17:30-prev", "07:00", "08:40", "09:10", "11:00", "14:30"]


def frames(bars, cfg):
    f5 = rs.add_research_columns(qr.add_columns(qf.build_features(bars, cfg, 5), 5))
    f15 = qr.add_columns(qf.build_features(bars, cfg, 15), 15)
    return f5, f15


def detectors():
    out = {f"event:{k}": v for k, v in qe.EVENTS.items()}
    out |= {f"user:{k}": v for k, v in ur.RULES.items()}
    out["baseline:setups"] = lambda f, cfg: qs.find_signals(f, cfg)
    for n, rs_ in qr.ROUNDS.items():
        for r in rs_:
            if not getattr(r, "direct", False):
                out[f"round{n}:{r.__name__}"] = (r, qr.FRAME_MINUTES[n])
    return out


def compare(full: pd.DataFrame, part: pd.DataFrame, cut: pd.Timestamp) -> dict[str, tuple[int, float, str]]:
    a = full[full["avail"] <= cut].set_index("avail", append=True)
    b = part[part["avail"] <= cut].set_index("avail", append=True)
    bad = {}
    if len(a) != len(b):
        bad["(row count)"] = (abs(len(a) - len(b)), np.nan, "")
    a, b = a.align(b, join="inner", axis=0)
    for col in a.columns:
        x, y = a[col], b[col]
        if not (pd.api.types.is_numeric_dtype(x) or pd.api.types.is_bool_dtype(x)):
            diff = ~((x == y) | (x.isna() & y.isna()))
            size = np.nan
        else:
            xv, yv = x.astype(float).to_numpy(), y.astype(float).to_numpy()
            diff = pd.Series(~(np.isclose(xv, yv, rtol=0, atol=1e-9) | (np.isnan(xv) & np.isnan(yv))), index=x.index)
            size = float(np.nanmax(np.abs(xv - yv))) if diff.any() else 0.0
        if diff.any():
            first = diff[diff].index[0][0].tz_convert(CT).strftime("%m-%d %H:%M")
            bad[col] = (int(diff.sum()), size, first)
    return bad


def signal_key(s: pd.DataFrame) -> set:
    if s is None or len(s) == 0:
        return set()
    lvl = s["level"] if "level" in s else ""
    return set(zip(s["decision"], s["side"], lvl if isinstance(lvl, pd.Series) else [lvl] * len(s)))


def main() -> None:
    cfg = qc.load(ROOT / "config" / "baseline_points.yaml")
    bars_all = qd.load_clean(ROOT / "data" / "clean", "MES")[0]  # development data only
    dets = detectors()
    feature_leaks, signal_leaks = {}, {}
    for day in DAYS:
        d = pd.Timestamp(day)
        bars = bars_all[(bars_all["trading_day"] > d - pd.Timedelta(days=70)) & (bars_all["trading_day"] <= d + pd.Timedelta(days=1))]
        full5, full15 = frames(bars, cfg)
        full_sig = {}
        for name, det in dets.items():
            fn, tf = det if isinstance(det, tuple) else (det, 5)
            full_sig[name] = det(full5, cfg) if not isinstance(det, tuple) else qr.signals(full15 if tf == 15 else full5, cfg, fn)
        for cut in CUTS:
            if cut == "17:30-prev":
                t = (d - pd.Timedelta(days=1)).replace(hour=17, minute=30).tz_localize(CT).tz_convert("UTC")
            else:
                hh, mm = map(int, cut.split(":"))
                t = d.replace(hour=hh, minute=mm).tz_localize(CT).tz_convert("UTC")
            part_bars = bars[bars.index < t]
            p5, p15 = frames(part_bars, cfg)
            for label, (fa, pa) in {"5m": (full5, p5), "15m": (full15, p15)}.items():
                for col, v in compare(fa, pa, t).items():
                    feature_leaks.setdefault((label, col), []).append((day, cut, *v))
            for name, det in dets.items():
                fn, tf = det if isinstance(det, tuple) else (det, 5)
                ps = det(p5, cfg) if not isinstance(det, tuple) else qr.signals(p15 if tf == 15 else p5, cfg, fn)
                fs = full_sig[name]
                a = {k for k in signal_key(fs) if k[0] <= t}
                b = {k for k in signal_key(ps) if k[0] <= t}
                if a != b:
                    signal_leaks.setdefault(name, []).append((day, cut, len(a - b), len(b - a)))
    print("== feature columns that change when later data is removed (visible rows only) ==")
    if not feature_leaks:
        print("none")
    for (frame, col), hits in sorted(feature_leaks.items()):
        cuts = sorted({h[1] for h in hits})
        print(f"{frame:3s} {col:16s} rows differing {sum(h[2] for h in hits):5d}  max |diff| {max(h[3] for h in hits if not np.isnan(h[3])) if any(not np.isnan(h[3]) for h in hits) else float('nan'):10.4f}  at cuts {cuts}")
    print("\n== signal detectors whose past signals change when later data is removed ==")
    print("none" if not signal_leaks else "\n".join(f"{k}: {v}" for k, v in signal_leaks.items()))
    print(f"\n{len(dets)} detectors x {len(DAYS)} days x {len(CUTS)} cuts checked")


if __name__ == "__main__":
    main()
