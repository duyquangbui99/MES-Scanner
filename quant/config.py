"""Loads config/baseline.yaml into a read-only namespace and fingerprints it for the experiment log."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import yaml

ROOT = Path(__file__).resolve().parents[1]


def minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def load(path: Path | str = ROOT / "config" / "baseline.yaml") -> SimpleNamespace:
    text = Path(path).read_text()
    raw = yaml.safe_load(text)
    cfg = json.loads(json.dumps(raw), object_hook=lambda d: SimpleNamespace(**d))
    s = cfg.session
    s.entry_from_min, s.entry_until_min, s.flat_by_min = minutes(s.entry_from), minutes(s.entry_until), minutes(s.flat_by)
    events = Path(cfg.news.events_file)
    events = events if events.is_absolute() else ROOT / events
    # the events file is part of the experiment: a different calendar is a different run
    cfg.sha = hashlib.sha256((text + (events.read_text() if events.exists() else "")).encode()).hexdigest()[:12]
    cfg.raw = raw
    return cfg
