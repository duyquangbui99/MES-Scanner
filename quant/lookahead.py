"""Look-ahead and live-parity check by truncation (used by tests/test_truncation.py and audit/check_lookahead.py).

Every feature column and every signal computed on data cut at time T must equal, for everything visible by T, the same thing computed on the
full history. A live scanner at T only ever has the cut data, so a difference is either look-ahead in the batch frame or a parity break.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from quant import events as qe
from quant import features as qf
from quant import research as rs
from quant import rules as qr
from quant import setups as qs
from quant import user_rules as ur

CT = "America/Chicago"


def frames(bars: pd.DataFrame, cfg) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The 5-minute research frame (every column any rule or event reads) and the 15-minute rule frame."""
    f5 = rs.add_research_columns(qr.add_columns(qf.build_features(bars, cfg, 5), 5))
    f15 = qr.add_columns(qf.build_features(bars, cfg, 15), 15)
    return f5, f15


def detectors() -> dict:
    """name -> (function(frame, cfg), bar size) for every signal source in the repository."""
    out = {f"event:{k}": (v, 5) for k, v in qe.EVENTS.items()}
    out |= {f"user:{k}": (v, 5) for k, v in ur.RULES.items()}
    out["baseline:setups"] = (lambda f, cfg: qs.find_signals(f, cfg), 5)
    for n, rs_ in qr.ROUNDS.items():
        for r in rs_:
            if not getattr(r, "direct", False):
                out[f"round{n}:{r.__name__}"] = ((lambda f, cfg, r=r: qr.signals(f, cfg, r)), qr.FRAME_MINUTES[n])
    return out


def compare(full: pd.DataFrame, part: pd.DataFrame, cut: pd.Timestamp) -> dict[str, tuple[int, float, str]]:
    """Columns whose visible rows (avail <= cut) differ: name -> (rows differing, largest numeric difference, first differing row)."""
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
            bad[col] = (int(diff.sum()), size, diff[diff].index[0][0].tz_convert(CT).strftime("%m-%d %H:%M"))
    return bad


def signal_keys(s: pd.DataFrame, cut: pd.Timestamp) -> set:
    if s is None or len(s) == 0:
        return set()
    lvl = s["level"].astype(str) if "level" in s else pd.Series([""] * len(s))
    return {k for k in zip(s["decision"], s["side"], lvl) if k[0] <= cut}


def cut_time(day: pd.Timestamp, label: str) -> pd.Timestamp:
    """'17:30-prev' is the evening before (inside the same trading day); 'HH:MM' is on the day itself, Chicago time."""
    if label == "17:30-prev":
        return (day - pd.Timedelta(days=1)).replace(hour=17, minute=30).tz_localize(CT).tz_convert("UTC")
    hh, mm = map(int, label.split(":"))
    return day.replace(hour=hh, minute=mm).tz_localize(CT).tz_convert("UTC")


def check(bars: pd.DataFrame, cfg, day: pd.Timestamp, cuts: list[str]) -> tuple[dict, dict]:
    """Run the truncation check for one day. Returns ({(frame, column): [hits]}, {detector: [(cut, missing, extra)]}); both empty = clean."""
    full5, full15 = frames(bars, cfg)
    dets = detectors()
    full_sig = {n: fn(full15 if tf == 15 else full5, cfg) for n, (fn, tf) in dets.items()}
    feature_hits, signal_hits = {}, {}
    for label in cuts:
        t = cut_time(day, label)
        p5, p15 = frames(bars[bars.index < t], cfg)
        for name, (fa, pa) in {"5m": (full5, p5), "15m": (full15, p15)}.items():
            for col, v in compare(fa, pa, t).items():
                feature_hits.setdefault((name, col), []).append((label, *v))
        for n, (fn, tf) in dets.items():
            a, b = signal_keys(full_sig[n], t), signal_keys(fn(p15 if tf == 15 else p5, cfg), t)
            if a != b:
                signal_hits.setdefault(n, []).append((label, len(a - b), len(b - a)))
    return feature_hits, signal_hits
