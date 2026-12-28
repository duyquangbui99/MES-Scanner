"""D3-D4: the forecast log and the outcomes, through the whole shadow loop (Replay feed -> ingestor -> snapshot -> log -> outcomes)."""

import asyncio
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from live.feeds import Faults, ReplayFeed
from live.forecasts import ForecastLog, RunInfo, decision_times
from live.ingest import FrameBackfill, Ingestor
from live.outcomes import table as outcome_table
from live.shadow import run_session
from live.store import Store
from quant import data as qd
from quant import replay as rp
from quant import scanner as sc
from tests.test_features import sessions

CT = "America/Chicago"
M = pd.Timedelta(minutes=1)
DAYS = [d for d in pd.date_range("2026-01-05", periods=80) if d.weekday() < 5][:40]
LIVE = DAYS[-1]
INFO = RunInfo("next-morning replay", "replay", "HAR-style", "provisional", "models", "test")


@pytest.fixture(scope="module")
def market():
    bars = sessions(DAYS, seed=11)
    bars["v"] = bars["v"].astype("uint64")
    raw = bars.rename(columns={"contract": "symbol"})[["symbol", "o", "h", "l", "c", "v"]]
    return bars, raw


@pytest.fixture(scope="module")
def models():
    return sc.load_models()


def shadow(market, cfg, models, faults=None, until=None, backfill=True, store=None):
    bars, raw = market
    hist = bars[bars["trading_day"] < LIVE]
    seed = raw[qd.trading_day(raw.index) == DAYS[-2]]
    live = raw[qd.trading_day(raw.index) == LIVE]
    if until is not None:
        live = live[live.index < until]
    ing = Ingestor(store or Store(), hist, seed, backfill=FrameBackfill(live) if backfill else None)
    log = ForecastLog(ing.store)
    counts = asyncio.run(run_session(ReplayFeed(live, faults), ing, log, LIVE, cfg, models, INFO, sc.EVENTS))
    return ing, log, counts


@pytest.fixture(scope="module")
def full_day(market, cfg, models):
    return shadow(market, cfg, models)


@pytest.fixture(scope="module")
def batch(market, cfg):
    return rp.batch_frames(market[0], cfg)


def test_every_decision_time_is_logged_with_forecasts_equal_to_the_batch_research(full_day, batch, models):
    ing, log, counts = full_day
    dec, fc = log.decisions(), log.forecasts()
    assert counts["decisions"] == {"logged": len(dec)} and len(dec) == 65 and dec["ready"].all()
    _, vf = batch
    for at, g in fc.groupby("at"):
        want = sc.forecast_values(vf.loc[[at]], models)
        got = {(h, m): (p, lo, hi) for h, m, p, lo, hi in zip(g["horizon"], g["model"], g["log_range"], g["log_lo"], g["log_hi"])}
        assert set(got) == set(want)
        assert all(np.allclose(got[k], want[k], rtol=1e-9, atol=1e-9) for k in want)
    assert set(fc.loc[fc["shown"] == 1, "model"]) == {"HAR-style"}


def test_a_decision_records_how_to_reproduce_it(full_day, models, market, cfg):
    ing, log, _ = full_day
    d = log.decisions().iloc[10]
    assert d["at"] == decision_times(LIVE, cfg)[10]
    feats = json.loads(d["features"])
    assert {c for m, _ in models.values() for c in m.cols} <= set(feats) and not any(k.startswith(("y_", "range_")) for k in feats)
    assert d["contract"] == "MESH6" and d["mode"] == "next-morning replay" and d["data_age_s"] == pytest.approx(5.0)
    assert re.fullmatch(r"[0-9a-f]{16}", d["bars_hash"]) and json.loads(d["conditions"])["contract"] == "MESH6"
    from live.forecasts import bars_hash
    assert d["bars_hash"] == bars_hash(market[0][market[0].index < d["at"]].iloc[-len(ing.frame(until=d["at"])):])


def test_outcomes_equal_the_research_targets(full_day, batch):
    ing, log, counts = full_day
    out = outcome_table(ing)
    _, vf = batch
    ok = out[out["status"] == "ok"]
    assert len(ok) == 65 * 3 and counts["outcomes"] == {"ok": 195}
    for at, h, y, r in zip(ok["at"], ok["horizon"], ok["log_range"], ok["range_pts"]):
        assert y == pytest.approx(vf.loc[at, f"y_{h}"], abs=1e-12) and r == pytest.approx(vf.loc[at, f"range_{h}"], abs=1e-12)
    assert (ok["quiet_minutes"] == 0).all() and (ok["backfilled"] == 0).all()


def test_running_a_day_again_changes_nothing(market, cfg, models, tmp_path):
    path = tmp_path / "shadow.sqlite"
    until = pd.Timestamp(f"{LIVE.date()} 09:40", tz=CT).tz_convert("UTC")
    ing, log, _ = shadow(market, cfg, models, until=until, store=Store(path))
    before = (log.decisions().drop(columns="computed"), log.forecasts(), outcome_table(ing).drop(columns="computed"))
    ing2, log2, counts = shadow(market, cfg, models, until=until, store=Store(path))
    assert set(counts["decisions"]) == {"already logged"} and counts["outcomes"] == {}
    pd.testing.assert_frame_equal(log2.decisions().drop(columns="computed"), before[0])
    pd.testing.assert_frame_equal(log2.forecasts(), before[1])
    pd.testing.assert_frame_equal(outcome_table(ing2).drop(columns="computed"), before[2])


def test_missing_data_logs_the_decision_with_reasons_and_no_forecast(market, cfg, models):
    gone = pd.Timestamp(f"{LIVE.date()} 09:03", tz=CT).tz_convert("UTC")
    until = pd.Timestamp(f"{LIVE.date()} 09:20", tz=CT).tz_convert("UTC")
    ing, log, _ = shadow(market, cfg, models, faults=Faults(drop={gone}), until=until, backfill=False)
    dec = log.decisions().set_index("at")
    first = pd.Timestamp(f"{LIVE.date()} 08:35", tz=CT).tz_convert("UTC")
    blocked = pd.Timestamp(f"{LIVE.date()} 09:05", tz=CT).tz_convert("UTC")
    assert dec.loc[first, "ready"] == 1 and dec.loc[blocked, "ready"] == 0 and "missing" in dec.loc[blocked, "reasons"]
    assert blocked not in set(log.forecasts()["at"])
    after = dec.loc[dec.index > until]  # the feed ended at 09:20: later decisions are logged as not ready (bars never came)
    assert len(after) and not after["ready"].any()


def test_outcomes_wait_for_their_window_to_close_in_the_data(market, cfg, models):
    until = pd.Timestamp(f"{LIVE.date()} 09:40", tz=CT).tz_convert("UTC")
    ing, log, _ = shadow(market, cfg, models, until=until)
    out = outcome_table(ing).set_index(["at", "horizon"])
    at = pd.Timestamp(f"{LIVE.date()} 09:05", tz=CT).tz_convert("UTC")
    assert (at, 15) in out.index and (at, 30) in out.index and (at, 60) not in out.index  # 09:35 and 09:40 have closed, 10:05 has not
    assert set(out["status"]) == {"ok"}


def test_a_window_with_minutes_that_never_come_is_invalid_not_guessed(market, cfg, models):
    gone = pd.Timestamp(f"{LIVE.date()} 10:20", tz=CT).tz_convert("UTC")
    ing, log, _ = shadow(market, cfg, models, faults=Faults(drop={gone}), backfill=False)
    out = outcome_table(ing).set_index(["at", "horizon"])
    at = pd.Timestamp(f"{LIVE.date()} 10:10", tz=CT).tz_convert("UTC")
    assert out.loc[(at, 15), "status"] == "invalid" and "missing" in out.loc[(at, 15), "detail"]
    assert out.loc[(pd.Timestamp(f"{LIVE.date()} 10:00", tz=CT).tz_convert("UTC"), 15), "status"] == "ok"  # its window ends at 10:15


def test_the_shadow_code_computes_no_accuracy_summary():
    """Sealed until pre-registration v3 is judged: nothing in live/ scores forecasts against outcomes."""
    src = "\n".join(p.read_text() for p in (Path(__file__).resolve().parents[1] / "live").rglob("*.py"))
    assert not re.search(r"\b(skill|coverage_80|calibration_slope|rmse|vm\.scores|vm\.skill|mean_squared_error)\s*\(", src)
