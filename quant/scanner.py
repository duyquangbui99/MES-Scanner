"""Scanner snapshot (Phase C, research only): what the scanner would report at a moment, from the 1-minute bars before it.

It reports, and only reports: the expected price range over the next 15, 30 and 60 minutes with an 80% interval, the current volatility regime,
how much to trust the forecast, the market's conditions, and whether a VALIDATED setup exists. It never issues BUY or SELL: a directional alert
needs a setup in config/validated_setups.yaml whose pre-registered out-of-sample test passed, and none has. It never places orders and has no
broker connection.

Parity: every number comes from the same code the research used (quant/features.py, quant/volmodel.py, the frozen models in models/vol_v2).
The volatility features are built by the registered `volmodel.build_vol_frame`, which also builds targets and so needs the next hour of bars;
the scanner gives it a flat placeholder hour after `at`. That cannot change the forecast because no feature reads the future (tests/test_volmodel.py
and tests/test_scanner.py cut the data and check), and the placeholder never reaches the report.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quant import calendar as cal
from quant import features as qf
from quant import research as rs
from quant import rules as qr
from quant import volmodel as vm

ROOT = Path(__file__).resolve().parents[1]
CT = "America/Chicago"
MODEL_DIR = ROOT / "models" / "vol_v2"
REGISTRY = ROOT / "config" / "validated_setups.yaml"
EVENTS = ROOT / "config" / "news_events.yaml"
LOG = ROOT / "experiments" / "log.jsonl"
STALE_MINUTES = 2
REGIME = {0: "low", 1: "normal", 2: "high"}


def load_models(model_dir: Path = MODEL_DIR) -> dict:
    """The frozen forecasts of pre-registration v2: {(horizon, model): (model, (interval low, interval high))}."""
    from catboost import CatBoostRegressor

    meta = json.loads((model_dir / "models.json").read_text())
    out = {}
    for h, by in meta["horizons"].items():
        for name, e in by.items():
            if "file" in e:
                m = vm.Boost(e["cols"])
                m.model = CatBoostRegressor()
                m.model.load_model(str(model_dir / e["file"]))
            else:
                m = vm.Linear(e["cols"])
                m.beta = np.array(e["beta"])
            out[(int(h), name)] = (m, tuple(e["interval"]))
    return out


def forecast_policy(log: Path = LOG) -> tuple[str, str]:
    """Which forecast the scanner shows, as pre-registration v2 decided: CatBoost only if both hypotheses passed; HAR-style otherwise."""
    rows = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    res = [r for r in rows if r["name"].startswith("prereg:vol_model_v2:result:")]
    if not res:
        return "HAR-style", "provisional: pre-registration v2 not yet judged (needs 250 fresh sessions)"
    v = res[-1]["results"]
    if v.get("H1 usable forecast") and v.get("H2 beats HAR-style"):
        return "CatBoost", "validated by pre-registration v2 (H1 and H2 passed)"
    if v.get("H1 usable forecast"):
        return "HAR-style", "pre-registration v2: forecasts usable, CatBoost did not beat HAR-style"
    return "HAR-style", "UNVALIDATED: pre-registration v2 found the forecast unusable; shown for research only"


def validated_setups(registry: Path = REGISTRY, log: Path = LOG) -> tuple[list[dict], list[str]]:
    """Setups allowed to raise directional alerts: status 'validated' AND a logged pre-registration result it names that passed.
    Returns (allowed, reasons each listed setup was refused)."""
    reg = (yaml.safe_load(registry.read_text()) or {}).get("setups") or [] if registry.exists() else []
    rows = {r["name"]: r for r in ((json.loads(l) for l in log.read_text().splitlines()) if log.exists() else [])}
    ok, refused = [], []
    for s in reg:
        ev = rows.get(s.get("evidence", ""))
        if s.get("status") != "validated":
            refused.append(f"{s.get('name')}: status is {s.get('status')!r}, not 'validated'")
        elif ev is None:
            refused.append(f"{s.get('name')}: its evidence {s.get('evidence')!r} is not in the experiment log")
        elif ev["results"].get("verdict") not in ("SUPPORTED", "PASSED"):
            refused.append(f"{s.get('name')}: its pre-registered test did not pass")
        else:
            ok.append(s)
    return ok, refused


def _with_placeholder_hour(cut: pd.DataFrame, at: pd.Timestamp) -> pd.DataFrame:
    last = cut.iloc[-1]
    idx = pd.date_range(at, periods=vm.HORIZONS[-1] + 1, freq="1min")
    pad = pd.DataFrame({"o": last["c"], "h": last["c"], "l": last["c"], "c": last["c"], "v": 1.0, "contract": last["contract"],
                        "segment": last["segment"], "trading_day": last["trading_day"], "degraded": False}, index=idx)
    pad.index.name = cut.index.name
    return pd.concat([cut, pad[cut.columns.intersection(pad.columns)]])


def forecast_values(r: pd.DataFrame, models: dict) -> dict:
    """Unrounded forecasts from one row of the volatility frame: {(horizon, model): (log range, interval low, interval high)}. A linear
    model with a missing input is left out; CatBoost handles missing inputs itself."""
    out = {}
    for (h, name), (m, (qlo, qhi)) in models.items():
        if isinstance(m, vm.Linear) and r[m.cols].isna().any(axis=1).iloc[0]:
            continue
        p = float(m.predict(r)[0])
        out[(h, name)] = (p, p + qlo, p + qhi)
    return out


def condition_values(row5: pd.Series) -> dict:
    """Unrounded market conditions from one row of the 5-minute research frame."""
    na = lambda x: None if pd.isna(x) else float(x)
    atr = na(row5["atr"])
    return {"price": float(row5["c"]), "contract": str(row5["contract"]), "atr": atr, "vwap": na(row5["vwap"]),
            **{k: na(row5[k]) for k in ("pdh", "pdl", "onh", "onl", "or_high", "or_low")},
            "gap_pct": None if pd.isna(row5["gap"]) else float(row5["gap"] / row5["prev_rth_close"] * 100),
            "trend": None if pd.isna(row5["ema_slope3"]) else int(np.sign(row5["ema_slope3"])), "rel_vol": na(row5["rel_vol"]),
            "atr_rel": na(row5["atr_rel"]), "vol_bucket": int(row5["vol_bucket"]), "degraded_day": bool(row5["degraded_day"])}


def half_day_ranges(cut: pd.DataFrame, day: pd.Timestamp) -> dict:
    """The previous-sessions range features for an early-close day, computed from finished sessions only.

    volmodel.session_ranges gives a half day the values of the NEXT full session's row, which in batch exists (later data) but live does not,
    so a live frame would have them blank (found by the replay harness). The values themselves are past data: the last full session's range and
    the mean of the last 5 (at least 4) and 20 (at least 15) full sessions before the day. volmodel.py is frozen by pre-registration v2, so the
    scanner computes them here; scripts/replay_parity.py checks they equal the batch values."""
    mod = qf.minute_of_day(cut.index)
    rth = cut[(mod >= qf.RTH_OPEN) & (mod < qf.RTH_CLOSE) & (cut["trading_day"] < day).to_numpy()]
    d = rth.groupby("trading_day").agg(h=("h", "max"), l=("l", "min"))
    full = (d["h"] - d["l"])[~cal.early_close(d.index)]
    mean = lambda k, need: float(full.tail(k).mean()) if len(full) >= need else np.nan
    return {"log_day_prev": float(vm._log(full.iloc[-1])) if len(full) else np.nan,
            "log_day_m5": float(vm._log(mean(5, 4))) if len(full) >= 4 else np.nan,
            "log_day_m20": float(vm._log(mean(20, 15))) if len(full) >= 15 else np.nan}


def snapshot_values(bars: pd.DataFrame, at: pd.Timestamp, cfg, models: dict) -> tuple[dict, dict | None, list[str]]:
    """The unrounded numbers behind a snapshot, from the bars before `at` only: (forecasts, conditions, notes)."""
    cut = bars[bars.index < at]
    day = cut["trading_day"].iloc[-1]
    mod = int(qf.minute_of_day(pd.DatetimeIndex([at]))[0])
    f5 = rs.add_research_columns(qr.add_columns(qf.build_features(cut, cfg, 5), 5))
    now = f5[f5["avail"] == at]
    cond = condition_values(now.iloc[-1]) if len(now) else None
    fc, notes = {}, []
    if not (vm.FIRST_DECISION <= mod < int(cal.entry_until_minute([day], cfg.session.entry_until_min, cfg.session.flat_by_min)[0])):
        notes.append("outside the forecast model's hours (8:35 CT to an hour before flat-by): no forecast")
    else:
        frame = vm.build_vol_frame(_with_placeholder_hour(cut, at), cfg, EVENTS)
        r = frame[frame["avail"] == at]
        if not r.empty and cal.early_close([day])[0]:
            r = r.assign(**half_day_ranges(cut, day))
        if not r.empty:
            fc = forecast_values(r, models)
        elif cond is not None and cond["degraded_day"]:
            notes.append("the data vendor marks this day as degraded: no forecast")
        else:
            notes.append("the forecast's inputs are not all known yet (a new contract or too little history)")
    return fc, cond, notes


def snapshot(bars: pd.DataFrame, at, cfg, models: dict | None = None) -> dict:
    """Everything the scanner would show at `at` (rounded down to a 5-minute close), computed from the bars before it only."""
    at = pd.Timestamp(at)
    at = (at.tz_localize(CT) if at.tz is None else at).tz_convert("UTC").floor("5min")
    cut = bars[bars.index < at]
    if cut.empty:
        raise ValueError("no data before the requested time")
    models = models or load_models()
    day = cut["trading_day"].iloc[-1]
    mod = int(qf.minute_of_day(pd.DatetimeIndex([at]))[0])
    halt = int(cal.halt_minute([day])[0])
    age = (at - cut.index[-1]).total_seconds() / 60 - 1  # minutes since the last bar closed
    fc, cond, notes = snapshot_values(bars, at, cfg, models)
    policy, why = forecast_policy()

    forecast = {}
    for h in vm.HORIZONS:
        pts = {name: {"range": round(float(np.exp(p)), 2), "low": round(float(np.exp(lo)), 2), "high": round(float(np.exp(hi)), 2)}
               for (hh, name), (p, lo, hi) in fc.items() if hh == h}
        if policy in pts:
            usual = pts.get("time-of-day average", {}).get("range")
            forecast[f"{h}m"] = {**pts[policy], "model": policy, "usual for this time": usual,
                                 "vs usual": round(pts[policy]["range"] / usual, 2) if usual else None,
                                 "research comparison": {k: v["range"] for k, v in pts.items() if k != policy}}
    conditions = {}
    if cond is not None:
        r2 = lambda x: None if x is None else round(x, 2)
        conditions = {"price": cond["price"], "contract": cond["contract"], "atr_5m": r2(cond["atr"]), "vwap": r2(cond["vwap"]),
                      "from_vwap_atr": r2((cond["price"] - cond["vwap"]) / cond["atr"]) if cond["atr"] and cond["vwap"] is not None else None,
                      "levels": {k: cond[k] for k in ("pdh", "pdl", "onh", "onl", "or_high", "or_low")}, "gap_pct": r2(cond["gap_pct"]),
                      "trend_15m": {1: "rising", -1: "falling", 0: "flat"}.get(cond["trend"], "unknown"), "relative_volume": r2(cond["rel_vol"])}
    macro = vm.macro_days(EVENTS)
    today = [k.upper() for k in ("fomc", "cpi", "nfp") if day in macro[k]]
    if "FOMC" in today and policy != "CatBoost" and vm.FOMC_MINUTE - vm.HORIZONS[-1] <= mod < vm.FOMC_MINUTE and forecast:
        notes.append(f"FOMC statement at 13:00 CT falls inside the forecast window; the {policy} forecast does not account for it "
                     "(only the research CatBoost model has the calendar)")
    regime = REGIME.get(cond["vol_bucket"], "unknown") if cond is not None else "unknown"
    allowed, refused = validated_setups()
    return {
        "at": at.tz_convert(CT).strftime("%Y-%m-%d %H:%M %Z"), "trading_day": str(day.date()),
        "session": {"minutes_to_halt": halt - mod, "early_close": bool(halt < qf.RTH_CLOSE), "halt": f"{halt // 60}:{halt % 60:02d} CT"},
        "data": {"last_bar_age_minutes": round(age, 1), "stale": bool(age > STALE_MINUTES)},
        "expected_range": forecast, "forecast_model": {"model": policy, "status": why},
        "volatility_regime": {"label": regime, "atr_vs_usual": None if cond is None or cond["atr_rel"] is None else round(cond["atr_rel"], 2)},
        "conditions": conditions, "macro_today": today,
        "setups": {"validated": [s["name"] for s in allowed], "refused": refused,
                   "directional_alerts": "enabled for the validated setups only" if allowed else "disabled: no setup has independently validated directional expectancy"},
        "notes": notes + (["DATA STALE: the last bar is more than 2 minutes old; do not trust this snapshot"] if age > STALE_MINUTES else []),
    }


def render(s: dict) -> str:
    """Plain text for a terminal or a notification: information only, never an instruction to trade."""
    L = [f"MES scanner snapshot {s['at']} (trading day {s['trading_day']})"]
    for n in s["notes"]:
        L.append(f"! {n}")
    for h, f in s["expected_range"].items():
        other = ", ".join(f"{k} {v}" for k, v in f["research comparison"].items() if k != "time-of-day average")
        L.append(f"Expected range next {h}: {f['range']} pts (80%: {f['low']}-{f['high']}), {f['vs usual']}x the usual for this time [{f['model']}]"
                 + (f"; research: {other}" if other else ""))
    L.append(f"Forecast model: {s['forecast_model']['model']} ({s['forecast_model']['status']})")
    L.append(f"Volatility regime: {s['volatility_regime']['label']} (ATR {s['volatility_regime']['atr_vs_usual']}x its usual for this time)")
    c = s["conditions"]
    if c:
        L.append(f"Price {c['price']} {c['contract']}, {c['from_vwap_atr']} ATR from VWAP {c['vwap']}, 15m trend {c['trend_15m']}, volume {c['relative_volume']}x usual, gap {c['gap_pct']}%")
        L.append("Levels: " + ", ".join(f"{k} {v}" for k, v in c["levels"].items() if v is not None))
    L.append(f"Session: halts {s['session']['halt']} ({s['session']['minutes_to_halt']} min){', EARLY CLOSE' if s['session']['early_close'] else ''}"
             + (f"; scheduled today: {', '.join(s['macro_today'])}" if s["macro_today"] else ""))
    L.append(f"Setups: {s['setups']['directional_alerts']}")
    return "\n".join(L)
