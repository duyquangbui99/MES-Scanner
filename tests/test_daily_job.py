"""D7: the morning job (network wait, retries, order of steps, lock) and the shadow scanner's recovery of missed or interrupted sessions."""

import fcntl

import pandas as pd
import pytest

import live.shadow as lsh
from live.forecasts import ForecastLog, RunInfo
from live.outcomes import table as outcome_table
from live.shadow import finished_days
from live.store import Store
from quant import prereg as pr
from quant import scanner as sc
from scripts import daily_job as dj
from scripts import shadow_day as sd
from tests.test_features import sessions


class Clock:
    def __init__(self):
        self.slept = []

    def __call__(self, s):
        self.slept.append(s)


def test_it_waits_for_the_network_after_a_wake():
    answers = iter([False, False, False, True])
    clock = Clock()
    assert dj.wait_for_network(lambda: next(answers), clock, limit=600, step=15) == 45 and clock.slept == [15, 15, 15]
    assert dj.wait_for_network(lambda: False, Clock(), limit=60, step=15) is None


def test_network_errors_are_retried_and_other_errors_are_not():
    from databento.common.error import BentoClientError, BentoError

    calls = iter([ConnectionError("dns"), BentoError("Read timed out"), 0])

    def flaky():
        x = next(calls)
        if isinstance(x, Exception):
            raise x
        return x

    clock = Clock()
    assert dj.with_retries(flaky, sleep=clock, log=lambda m: None) == (0, 3, None) and clock.slept == [60, 300]

    def bad_key():
        raise BentoClientError(http_status=401, message="bad key")

    code, attempts, err = dj.with_retries(bad_key, sleep=Clock(), log=lambda m: None)
    assert (code, attempts) == (1, 1) and "bad key" in err

    def down():
        raise TimeoutError("no answer")

    clock = Clock()
    assert dj.with_retries(down, sleep=clock, log=lambda m: None)[:2] == (1, 4) and clock.slept == [60, 300, 900]


def test_the_shadow_runs_only_after_a_successful_download():
    ran = []
    st = dj.run(lambda: ran.append("download") or 0, lambda: ran.append("shadow") or 0, up=lambda: True, sleep=Clock(), log=lambda m: None)
    assert st["ok"] and ran == ["download", "shadow"]
    ran.clear()
    st = dj.run(lambda: ran.append("download") or 2, lambda: ran.append("shadow") or 0, up=lambda: True, sleep=Clock(), log=lambda m: None)
    assert not st["ok"] and st["failed"] == "download" and ran == ["download"]
    ran.clear()
    st = dj.run(lambda: ran.append("download") or 0, lambda: ran.append("shadow") or 0, up=lambda: False, sleep=Clock(), log=lambda m: None)
    assert st["failed"] == "network" and ran == []


def test_a_refusing_or_crashing_shadow_is_recorded():
    def refuses():
        raise SystemExit("files registered by pre-registration v3 changed: ['quant/volmodel.py']")

    st = dj.run(lambda: 0, refuses, up=lambda: True, sleep=Clock(), log=lambda m: None)
    assert st["failed"] == "shadow" and "volmodel" in st["shadow"]["error"]
    st = dj.run(lambda: 0, lambda: 1 / 0, up=lambda: True, sleep=Clock(), log=lambda m: None)
    assert st["failed"] == "shadow" and "ZeroDivisionError" in st["shadow"]["error"]


def test_a_second_run_while_one_is_in_progress_does_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(dj, "LOCK", tmp_path / "daily.lock")
    monkeypatch.setattr(dj, "STATUS", tmp_path / "status.json")
    monkeypatch.setattr(dj, "run", lambda *a, **k: pytest.fail("must not run while locked"))
    with open(dj.LOCK, "w") as held:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert dj.main() == 0
    assert not dj.STATUS.exists()


# --- recovery of missed and interrupted sessions ------------------------------------------------------------------------------

DAYS = [d for d in pd.date_range("2026-01-05", periods=80) if d.weekday() < 5][:41]
FRESH = DAYS[37]  # sessions after it play the fresh ones
INFO = RunInfo("next-morning replay", "replay", "HAR-style", "provisional", "models", "test")


@pytest.fixture(scope="module")
def market():
    bars = sessions(DAYS, seed=11)
    bars["v"] = bars["v"].astype("uint64")
    raw = bars.rename(columns={"contract": "symbol"})[["symbol", "o", "h", "l", "c", "v"]]
    last = pd.Timestamp(f"{DAYS[-1].date()} 10:00", tz="America/Chicago").tz_convert("UTC")
    raw, bars = raw[raw.index < last], bars[bars.index < last]  # the last session is still running: not over, not run
    return bars, raw, pr.sessions_table(bars, after=FRESH)


@pytest.fixture(scope="module")
def models():
    return sc.load_models()


@pytest.fixture
def sparse(monkeypatch):
    every = lsh.decision_times
    monkeypatch.setattr(lsh, "decision_times", lambda day, cfg: every(day, cfg)[::8])  # 9 decisions a session, to keep the test quick


def snapshot(store):
    log = ForecastLog(store)
    return log.decisions().drop(columns="computed"), log.forecasts()


def test_missed_sessions_are_all_run_in_order_and_a_running_one_waits(market, cfg, models, sparse):
    bars, raw, table = market
    store = Store()
    assert [d.date() for d in sd.pending(store, table)] == [DAYS[38].date(), DAYS[39].date()]  # two missed mornings; DAYS[40] not over
    done = sd.run_pending(store, bars, raw, table, set(), cfg, models, INFO)
    assert [d for d, _ in done] == DAYS[38:40] and finished_days(store) == {str(DAYS[38].date()), str(DAYS[39].date())}
    assert sd.pending(store, table) == [] and sd.run_pending(store, bars, raw, table, set(), cfg, models, INFO) == []


def test_an_interrupted_run_is_completed_without_duplicates(market, cfg, models, sparse, monkeypatch):
    bars, raw, table = market
    clean = Store()
    sd.run_pending(clean, bars, raw, table, set(), cfg, models, INFO)
    want = snapshot(clean)

    store = Store()
    real, calls = lsh.decide, []

    def dies(*a, **k):
        calls.append(1)
        if len(calls) == 13:  # the 4th decision of the second session
            raise KeyboardInterrupt("power cut")
        return real(*a, **k)

    monkeypatch.setattr(lsh, "decide", dies)
    with pytest.raises(KeyboardInterrupt):
        sd.run_pending(store, bars, raw, table, set(), cfg, models, INFO)
    assert finished_days(store) == {str(DAYS[38].date())}
    monkeypatch.setattr(lsh, "decide", real)
    sd.run_pending(store, bars, raw, table, set(), cfg, models, INFO)
    got = snapshot(store)
    pd.testing.assert_frame_equal(got[0], want[0])
    pd.testing.assert_frame_equal(got[1], want[1])
    ing_out = store.db.execute("SELECT at, horizon, status, range_pts FROM outcomes ORDER BY at, horizon").fetchall()
    assert ing_out == clean.db.execute("SELECT at, horizon, status, range_pts FROM outcomes ORDER BY at, horizon").fetchall()
    assert len(ing_out) == 3 * len(want[0]) and finished_days(store) == finished_days(clean)
