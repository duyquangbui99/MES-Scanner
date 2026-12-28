import json
from pathlib import Path

import pandas as pd
import pytest

from quant import data as qd
from quant import scanner as sc
from tests.test_features import sessions

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def synth():
    days = [d for d in pd.date_range("2026-01-05", periods=80) if d.weekday() < 5][:40]
    return sessions(days, seed=11), days


@pytest.fixture(scope="module")
def models():
    return sc.load_models()


def test_a_snapshot_is_identical_with_or_without_later_data(synth, cfg, models):
    bars, days = synth
    at = pd.Timestamp(f"{days[35].date()} 10:30", tz="America/Chicago")
    full = sc.snapshot(bars, at, cfg, models)
    cut = sc.snapshot(bars[bars.index < at.tz_convert("UTC")], at, cfg, models)
    assert full == cut
    assert set(full["expected_range"]) == {"15m", "30m", "60m"}
    r = full["expected_range"]["30m"]
    assert r["low"] < r["range"] < r["high"] and full["forecast_model"]["model"] == "HAR-style"


@pytest.mark.skipif(not (ROOT / "data" / "clean" / "MES_1m.parquet").exists(), reason="cleaned MES data not present")
def test_a_real_snapshot_has_every_section_and_no_trade_instruction(cfg, models):
    bars = qd.load_clean(ROOT / "data" / "clean", "MES")[0]
    s = sc.snapshot(bars[bars["trading_day"] >= "2025-12-01"], "2026-03-20 10:30", cfg, models)
    for k in ("expected_range", "volatility_regime", "conditions", "setups", "forecast_model", "session", "data"):
        assert s[k] is not None
    text = sc.render(s)
    assert "BUY" not in text.upper() and "SELL" not in text.upper()
    assert "disabled" in s["setups"]["directional_alerts"]


def test_outside_the_model_hours_there_is_no_forecast(synth, cfg, models):
    bars, days = synth
    s = sc.snapshot(bars, pd.Timestamp(f"{days[35].date()} 14:20", tz="America/Chicago"), cfg, models)
    assert s["expected_range"] == {} and any("outside" in n for n in s["notes"])


def test_only_a_setup_with_a_passed_logged_preregistration_can_alert(tmp_path):
    reg, log = tmp_path / "setups.yaml", tmp_path / "log.jsonl"
    reg.write_text("setups:\n  - {name: a, status: validated, evidence: 'prereg:a:result:f'}\n  - {name: b, status: candidate, evidence: 'prereg:b:result:f'}\n"
                   "  - {name: c, status: validated, evidence: 'prereg:c:result:f'}\n  - {name: d, status: validated, evidence: 'missing'}\n")
    log.write_text("\n".join(json.dumps({"name": n, "results": {"verdict": v}}) for n, v in (("prereg:a:result:f", "SUPPORTED"), ("prereg:c:result:f", "NOT SUPPORTED"))))
    ok, refused = sc.validated_setups(reg, log)
    assert [s["name"] for s in ok] == ["a"] and len(refused) == 3
    assert sc.validated_setups(tmp_path / "none.yaml", log) == ([], [])


def test_the_forecast_model_follows_the_preregistration(tmp_path):
    log = tmp_path / "log.jsonl"
    assert sc.forecast_policy(log)[0] == "HAR-style" and "provisional" in sc.forecast_policy(log)[1]
    entry = lambda h1, h2: json.dumps({"name": "prereg:vol_model_v3:result", "results": {"H1 usable forecast": h1, "H2 beats HAR-style": h2}})
    log.write_text(json.dumps({"name": "prereg:vol_model_v3:interim-125", "results": {"H1 usable forecast": True, "H2 beats HAR-style": True}}))
    assert sc.forecast_policy(log)[0] == "HAR-style"      # an interim look never switches the model
    log.write_text(entry(True, True))
    assert sc.forecast_policy(log)[0] == "CatBoost"
    log.write_text(entry(True, False))
    assert sc.forecast_policy(log)[0] == "HAR-style"
    log.write_text(entry(False, False))
    assert "UNVALIDATED" in sc.forecast_policy(log)[1]


def test_the_registry_shipped_with_the_repo_validates_nothing():
    ok, refused = sc.validated_setups()
    assert ok == [] and refused == []
