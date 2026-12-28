"""D5: the local dashboard. Local-only server, read-only status, labels, and the seal on accuracy and outcomes."""

import http.client
import json
import re
import sqlite3
import threading
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import live.shadow as lsh
from live.forecasts import RunInfo
from live.store import Store
from quant import health as hl
from quant import prereg as pr
from quant import scanner as sc
from scripts import dashboard as dash
from scripts import shadow_day as sd
from tests.test_features import sessions

ROOT = Path(__file__).resolve().parents[1]


# --- the server -------------------------------------------------------------------------------------------------------------


@pytest.fixture
def server():
    fake = {"generated": "2026-12-29T07:00:00", "problems": [], "note": "fake status"}
    srv = dash.serve(0, dash.Cache(lambda: fake))
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield srv
    srv.shutdown()
    srv.server_close()


def get(srv, path, host=None, method="GET"):
    port = srv.server_address[1]
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.putrequest(method, path, skip_host=True)
    c.putheader("Host", host or f"127.0.0.1:{port}")
    c.endheaders()
    r = c.getresponse()
    return r.status, r.read()


def test_it_listens_on_the_loopback_address_only(server):
    assert server.server_address[0] == "127.0.0.1"
    assert "--host" not in Path(dash.__file__).read_text()  # the address is fixed, not an option


def test_it_serves_the_page_and_the_status_and_nothing_else(server):
    code, body = get(server, "/")
    assert code == 200 and b"MES Shadow Scanner" in body
    code, body = get(server, "/api/status")
    assert code == 200 and json.loads(body)["note"] == "fake status"
    assert get(server, "/data/live/shadow.sqlite")[0] == 404
    assert get(server, "/api/status", method="POST")[0] == 501


def test_a_foreign_host_header_is_refused(server):
    assert get(server, "/api/status", host="evil.example:80")[0] == 403
    assert get(server, "/", host=f"localhost:{server.server_address[1]}")[0] == 200


def test_a_failing_status_is_shown_not_crashed():
    c = dash.Cache(lambda: 1 / 0)
    assert "ZeroDivisionError" in c.get()["error"] and c.get()["problems"]


# --- status from a real shadow log ------------------------------------------------------------------------------------------

DAYS = [d for d in pd.date_range("2026-01-05", periods=80) if d.weekday() < 5][:40]
INFO = RunInfo("next-morning replay", "databento download", "HAR-style", "provisional: not yet judged", "models", "test")


@pytest.fixture(scope="module")
def store(tmp_path_factory, cfg):
    mp = pytest.MonkeyPatch()
    every = lsh.decision_times
    mp.setattr(lsh, "decision_times", lambda day, c: every(day, c)[::8])
    bars = sessions(DAYS, seed=11)
    bars["v"] = bars["v"].astype("uint64")
    raw = bars.rename(columns={"contract": "symbol"})[["symbol", "o", "h", "l", "c", "v"]]
    table = pr.sessions_table(bars, after=DAYS[-2])
    path = tmp_path_factory.mktemp("shadow") / "shadow.sqlite"
    sd.run_pending(Store(path), bars, raw, table, set(), cfg, sc.load_models(), INFO)
    mp.undo()
    return path, table, bars


def test_the_latest_forecast_is_what_the_shadow_logged(store):
    path, _, bars = store
    x = hl.latest(path)
    f = x["forecast"]
    assert f["mode"] == "next-morning replay" and f["trading_day"] == str(DAYS[-1].date()) and f["policy"] == "HAR-style"
    db = sqlite3.connect(path)
    at = db.execute("SELECT MAX(at) FROM decisions WHERE ready = 1").fetchone()[0]
    for hz in f["horizons"]:
        p, lo, hi = db.execute("SELECT log_range, log_lo, log_hi FROM forecasts WHERE at = ? AND horizon = ? AND shown = 1", (at, hz["minutes"])).fetchone()
        assert (hz["range"], hz["low"], hz["high"]) == (round(np.exp(p), 2), round(np.exp(lo), 2), round(np.exp(hi), 2)) and hz["model"] == "HAR-style"
        assert hz["low"] < hz["range"] < hz["high"]
    assert f["regime"]["label"] in ("low", "normal", "high") and len(x["session"]) == 9 and all(r["ready"] for r in x["session"])
    p = hl.latest_price(path)
    assert p["price"] == bars["c"].iloc[-1] and p["from"] == "shadow log"


def test_shadow_health_counts(store):
    path, table, _ = store
    s = hl.shadow(table, path)
    assert s["finished"] == [str(DAYS[-1].date())] and s["pending"] == [] and s["decisions"] == 9 and s["refused"] == 0
    assert s["outcomes_by_status"] == {"ok": 27} and s["holes_open"] == 0 and s["modes"] == {"next-morning replay": 9}


def test_the_shadow_log_is_opened_read_only(store):
    db = hl._ro(store[0])
    with pytest.raises(sqlite3.OperationalError):
        db.execute("DELETE FROM decisions")


def keys(x):
    if isinstance(x, dict):
        return set(x) | set().union(*(keys(v) for v in x.values())) if x else set()
    if isinstance(x, list):
        return set().union(*(keys(v) for v in x)) if x else set()
    return set()


def test_no_outcome_or_accuracy_reaches_the_page(store):
    path, table, _ = store
    payload = {"latest": hl.latest(path), "shadow": hl.shadow(table, path)}
    assert not keys(payload) & {"range_pts", "log_range", "realized", "error", "skill", "coverage", "calibration", "rmse", "hit_rate"}
    src = Path(hl.__file__).read_text()
    reads = re.findall(r"FROM outcomes[^\"]*", src)
    assert reads == ["FROM outcomes GROUP BY status"]  # the only read of outcomes: a count by status
    page = (ROOT / "scripts" / "dashboard.html").read_text() + Path(dash.__file__).read_text() + src
    assert not re.search(r"\b(skill|coverage_80|calibration_slope|rmse|vm\.scores|vm\.skill)\s*\(", page)


def test_the_page_is_self_contained_and_gives_no_trade_instruction():
    page = (ROOT / "scripts" / "dashboard.html").read_text()
    assert not re.search(r"(src|href)=[\"']?https?://", page) and "@import" not in page
    for text in (page, Path(dash.__file__).read_text(), Path(hl.__file__).read_text()):
        assert not re.search(r"\b(BUY|SELL)\b", text) and not re.search(r"\b(place_order|submit_order|send_order)\b", text)
    assert "NEXT-MORNING REPLAY" in page and "REAL-TIME" in page  # both labels exist


def test_checkpoint_dates_follow_the_exchange_calendar():
    d = hl.checkpoint_dates(0, pd.Timestamp("2026-12-24"))
    assert d["interim-60"] < d["interim-125"] < d["result"]
    assert hl.checkpoint_dates(60, pd.Timestamp("2027-03-22"))["interim-60"] is None
