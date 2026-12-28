# MES scanner: design (Phase C)

Status, 26 December 2026: the reporting logic exists and is tested on history (`quant/scanner.py`, `scripts/scanner_snapshot.py`); the replay
parity harness passes; fresh data for pre-registration v3 is collected daily (v2 was withdrawn before any fresh data, see
`preregistration/vol_model_v3.md`). There is no live feed, no notification, no dashboard and no order path. This document fixes what the scanner may say, what has to be proven before each
part is switched on, and what a live version must reproduce.

## Hard limits

1. **No BUY or SELL** unless a setup is listed in `config/validated_setups.yaml` with status `validated` and its `evidence` names a passed
   pre-registered out-of-sample test in `experiments/log.jsonl`. The scanner checks this itself (`validated_setups`). Today the list is empty:
   every rule and event tested so far failed out of sample.
2. **No order execution and no broker connection.** Not now, and not as a later phase of this project.
3. **Information, not instruction.** Every output describes the market; none tells anyone to trade.

## What it reports

| Output | Content | Source | Status |
|---|---|---|---|
| Expected range | Next 15, 30 and 60 minutes' high-low range in points, with an 80% interval, and how it compares with the usual range at this time | frozen models (`models/vol_v2`), features from `quant/volmodel.py` | Development: well calibrated, ~50% better than the time-of-day average. Display is provisional until pre-registration v3 is judged (H1) |
| Forecast model | HAR-style regression, or CatBoost if pre-registration v3's H2 passes | `forecast_policy` reads only the logged decisive result (`prereg:vol_model_v3:result`; interims never switch it) | HAR-style (provisional) |
| Volatility regime | Low / normal / high: 5-minute ATR against its usual level at this time over the previous 20 sessions | `features`, `research.add_research_columns` | Descriptive |
| Uncertainty | The 80% interval; the model status; data staleness (last bar more than 2 minutes old); missing inputs; hours outside the model's range (it is trained on 8:35 CT to an hour before flat-by) | `snapshot` | Built |
| Market conditions | Price and contract, distance from session VWAP in ATRs, previous-day and overnight high/low, the opening range (from 9:00), the gap, 15m trend direction, relative volume | the research feature code, availability-masked | Descriptive |
| Session | Minutes to the halt, early-close days (exchange calendar), scheduled FOMC / CPI / jobs releases today | `quant/calendar.py`, `config/news_events.yaml` | Built. Warns when FOMC falls inside the forecast window and the HAR-style model is in use (it has no calendar input) |
| Validated setups | Names of validated setups, refused registry entries with reasons, and whether directional alerts are enabled | `validated_setups` | Disabled: none validated |

## Gates: what must be proven before each capability is switched on

| Capability | Gate |
|---|---|
| Show the expected range to anyone but the researcher | Pre-registration v3 H1 passes on the first 250 complete fresh sessions after 2026-12-24 (skill over the time-of-day average, 80% coverage 75-85%, calibration slope 0.9-1.1) |
| Use CatBoost instead of the HAR-style model | Pre-registration v3 H2 passes |
| Any live display | The parity harness passes on at least 20 replayed sessions (**passed**: 24 sessions, 0 mismatches), and the live feed matches the historical vendor's bars for price, volume and timestamps (not done: no live feed chosen) |
| Directional alerts for a setup | That setup's own pre-registered test passes on fresh data, net of costs MEASURED from trades data (not the 1-tick assumption), and it is entered in the registry |
| Notifications (Discord or other) | All of the above that apply; text comes only from `render`, which never contains a trade instruction |

## Architecture of a live version (not built)

```
1-minute bars (one vendor, finished bars only)
  -> bar store (append-only; same cleaning, roll rule per instrument, degraded-day handling)
  -> feature engine: the research code (quant/features.py, rules.add_columns, research.add_research_columns, volmodel), run on the stored
     history up to now
  -> forecaster: the frozen models named by forecast_policy()
  -> snapshot() -> render() -> outputs (terminal first; a dashboard or notifications only after the gates)
  -> log every snapshot with the code and model hashes, for later comparison with what happened
```

- **Feed.** See `docs/live_shadow.md`. The history is Databento CME Globex data, and a live feed from the same vendor gives the best parity.
  TradingView webhooks are technically possible, but its terms limit alert and webhook data to display only, which rules out feeding a model.
- **Recompute vs incremental.** `snapshot()` recomputes every feature from the full stored history (2-3 seconds). That is fine for a 5-minute
  cadence and guarantees parity. An incremental engine is an optimization that must pass the same parity harness before replacing it.

## Parity requirements (what live must reproduce exactly)

1. **No look-ahead by construction.** `tests/test_truncation.py` and `tests/test_volmodel.py` cut the data and require identical features
   and signals; `tests/test_scanner.py` requires identical snapshots with or without later data. Any new feature must pass them.
2. **History.** At least 21 sessions of per-time-slot volume and ATR (including the previous contract) for relative volume and volatility;
   2 days for ATR and EMAs (`audit/check_warmup.py`).
3. **Contract roll.** MES: the previous session's volume leader; ES: the session after CME's roll date (`quant/data.DEFAULT_ROLL`). Indicators
   restart at the roll, as in the backtest. A back-adjusted continuous feed would not match.
4. **Calendar.** Early-close halts and entry cut-offs from `quant/calendar.py`. Days the calendar does not know are treated as normal and flagged.
5. **Finished bars only.** A bar still forming is never used.
6. **Same models.** The scanner loads `models/vol_v2`; their hashes are registered (pre-registration v3, the same files v2 registered) and must match.

**Parity harness (built, `quant/replay.py`, `scripts/replay_parity.py`):** replays stored 1-minute bars one at a time into an engine that keeps
only the 50 sessions before the day, and at every 5-minute close in the forecast hours compares every unrounded value behind the snapshot
(twelve forecasts with intervals, price, ATR, VWAP, six levels, gap, trend, relative volume, volatility) with the research's batch frames.
Result on 26 Dec 2026 (`reports/replay/parity.md`): **1,491 snapshots over 24 sessions, 0 mismatched values**, 0.17 s per snapshot; the sessions
include two roll days, both kinds of half day, two FOMC days, CPI and jobs-report days, both daylight-saving Mondays and a high-volatility day.
`tests/test_replay.py` proves it fails when look-ahead or the half-day fix below is removed.

It found one real break: on a half day, `volmodel.session_ranges` took the previous-sessions range features from the NEXT full session's row,
which exists in batch but not live, so a live scanner had them blank and its forecasts differed. The batch values were correct (past data only).
Pre-registration v3 folded the fix into `volmodel.py` (each day reads the last full session strictly before it); the new code gives bit-identical
values on all 1,779 development days and a bit-identical feature frame, so the v2 models are unchanged. The scanner's temporary workaround
(`scanner.half_day_ranges`) is gone.

## Fresh data for pre-registration v3 (running)

`scripts/update_fresh_data.py`, run each morning by `scripts/daily_job.py` (launchd, `scripts/schedule-fresh-data.sh`: 6:30 plus catch-up
runs, waiting for the network and retrying network errors; see `docs/live_shadow.md`), downloads each complete UTC day of MES
bars after 2026-12-24 as its own file in `data/raw` (it refuses if any files would overlap), refreshes the vendor's degraded-day list, and writes
the count of complete fresh sessions to `data/fresh_status.json`, with the reason each other day does not count (`quant/prereg.py`: the
session's RTH is over in the data, at least 90% of its RTH minutes are present, and it is not degraded; the evaluator uses the same function).
It never evaluates: at 60, 125 and 250 sessions it prints the command to run, and
running it stays a deliberate step. Do not use `scripts/fetch_databento.py` for dates after 2026-12-24 (its year files would overlap the day files).

## Failure modes and what the scanner does

| Situation | Behaviour |
|---|---|
| Last bar more than 2 minutes old | Flags DATA STALE; the snapshot must not be trusted |
| Vendor marks the day degraded | No forecast, says why |
| Before 8:35 CT or within an hour of flat-by | No forecast (outside the model's range), conditions still shown |
| First sessions of a new contract or too little history | No forecast, says the inputs are not known yet |
| Half day | Earlier halt and cut-offs from the calendar, flagged as an early close |
| FOMC within the next hour and the HAR-style model in use | Warns that the forecast ignores the statement; shows CatBoost's number as research |
| Forecasts drift | To build: rolling 80% coverage and skill against the time-of-day average on live data, with a warning outside 70-90% coverage |

## What is deliberately missing

Order entry, position tracking, broker APIs, sizing advice, BUY/SELL text, and any setup without a passed pre-registration.
