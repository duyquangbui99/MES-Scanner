import pandas as pd
import pytest

from quant import features as qf
from quant import replay as rp
from quant import scanner as sc
from tests.test_features import sessions


@pytest.fixture(scope="module")
def setup(cfg):
    days = [d for d in pd.date_range("2026-01-05", periods=90) if d.weekday() < 5][:60]
    bars = sessions(days, seed=17, roll_at=20)
    return bars, days, sc.load_models()


def test_replayed_snapshots_equal_the_batch_research_frames(setup, cfg):
    bars, days, models = setup
    r = rp.replay_session(bars, days[56], cfg, models, rp.batch_frames(bars, cfg), history_sessions=50, every=4)
    assert r["checks"] >= 15 and r["with_forecast"] == r["checks"]
    assert r["mismatches"] == []


def test_the_harness_catches_a_value_shown_before_it_exists(setup, cfg, monkeypatch):
    """Plant look-ahead (remove the availability masks) and the replay must disagree with the batch before 9:00."""
    bars, days, models = setup
    monkeypatch.setattr(qf, "known_from", lambda f, minute, strictly_after=False: pd.Series(True, index=f.index))
    r = rp.replay_session(bars, days[56], cfg, models, rp.batch_frames(bars, cfg), history_sessions=50, every=1)
    fields = {m[1] for m in r["mismatches"]}
    assert {"or_high", "or_low"} & fields
    assert all(m[0].tz_convert("America/Chicago").hour * 60 + m[0].tz_convert("America/Chicago").minute < 9 * 60 for m in r["mismatches"] if m[1] in ("or_high", "or_low"))


def test_too_little_history_is_refused(setup, cfg):
    bars, days, models = setup
    with pytest.raises(ValueError):
        rp.replay_session(bars, days[10], cfg, models, rp.batch_frames(bars, cfg), history_sessions=50)


def test_a_half_day_replays_like_the_batch_and_needs_the_causal_range_fix(cfg, monkeypatch):
    days = [d for d in pd.date_range("2025-10-27", "2026-01-23") if d.weekday() < 5 and d not in (pd.Timestamp("2025-11-27"), pd.Timestamp("2025-12-25"), pd.Timestamp("2026-01-01"))]
    bars = sessions(days, seed=23)
    loc = bars.index.tz_convert("America/Chicago")
    mod = (loc.hour * 60 + loc.minute).to_numpy()
    halted = lambda d, halt: (bars["trading_day"] == pd.Timestamp(d)).to_numpy() & (mod >= halt) & (mod < 17 * 60)
    bars = bars[~(halted("2026-01-19", 720) | halted("2025-11-28", 735) | halted("2025-12-24", 735))]  # MLK and the two real half days
    models = sc.load_models()
    frames = rp.batch_frames(bars, cfg)
    day = pd.Timestamp("2026-01-19")
    r = rp.replay_session(bars, day, cfg, models, frames, history_sessions=50, every=3)
    assert r["checks"] >= 8 and r["mismatches"] == []
    monkeypatch.setattr(sc, "half_day_ranges", lambda cut, d: {"log_day_prev": float("nan"), "log_day_m5": float("nan"), "log_day_m20": float("nan")})
    broken = rp.replay_session(bars, day, cfg, models, frames, history_sessions=50, every=3)
    assert any("HAR-style" in str(m[2]) or "CatBoost" in m[1] or m[1] == "forecast models" for m in broken["mismatches"])
