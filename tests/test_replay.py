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


def v2_session_ranges(bars):
    """Pre-registration v2's session_ranges: a half day took the NEXT full session's row (identical in batch, missing live)."""
    import numpy as np
    from quant import calendar as cal
    mod = qf.minute_of_day(bars.index)
    rth = bars[(mod >= qf.RTH_OPEN) & (mod < qf.RTH_CLOSE)]
    d = rth.groupby("trading_day").agg(h=("h", "max"), l=("l", "min"))
    full = (d["h"] - d["l"])[~cal.early_close(d.index)]
    prev = pd.DataFrame({"day_prev": full.shift(), "day_m5": full.rolling(5, min_periods=4).mean().shift(), "day_m20": full.rolling(20, min_periods=15).mean().shift()})
    days = pd.Index(sorted(bars["trading_day"].unique()))
    pos = prev.index.searchsorted(days, side="left")
    ok = pos < len(prev)
    out = pd.DataFrame(np.nan, index=days, columns=prev.columns)
    out.loc[days[ok]] = prev.to_numpy()[pos[ok]]
    return out


def test_a_half_day_replays_like_the_batch_and_the_v2_lookup_would_not(cfg, monkeypatch):
    days = [d for d in pd.date_range("2025-10-27", "2026-01-23") if d.weekday() < 5 and d not in (pd.Timestamp("2025-11-27"), pd.Timestamp("2025-12-25"), pd.Timestamp("2026-01-01"))]
    bars = sessions(days, seed=23)
    loc = bars.index.tz_convert("America/Chicago")
    mod = (loc.hour * 60 + loc.minute).to_numpy()
    halted = lambda d, halt: (bars["trading_day"] == pd.Timestamp(d)).to_numpy() & (mod >= halt) & (mod < 17 * 60)
    bars = bars[~(halted("2026-01-19", 720) | halted("2025-11-28", 735) | halted("2025-12-24", 735))]  # MLK and the two real half days
    models = sc.load_models()
    day = pd.Timestamp("2026-01-19")
    r = rp.replay_session(bars, day, cfg, models, rp.batch_frames(bars, cfg), history_sessions=50, every=3)
    assert r["checks"] >= 8 and r["mismatches"] == []
    from quant import volmodel as vm
    monkeypatch.setattr(vm, "session_ranges", v2_session_ranges)  # put the v2 look-up back: live and batch must disagree
    broken = rp.replay_session(bars, day, cfg, models, rp.batch_frames(bars, cfg), history_sessions=50, every=3)
    assert broken["mismatches"]
