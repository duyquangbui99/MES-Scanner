# Live shadow scanner (Phase D): research only

The shadow scanner runs the frozen volatility forecasts on bars as they arrive, logs every forecast, and later scores it against what
happened. It never trades: no broker connection, no order code, no BUY or SELL text (`tests/test_live_feeds.py` checks the `live/` package
for all three). Its results are kept apart from pre-registration v3: it never writes `data/raw`, `models/` or `experiments/log.jsonl`, and
nothing it logs counts toward, or is used by, the pre-registered evaluation.

| Phase | What | Status |
|---|---|---|
| D0 | Pre-registration v3 (safeguards A1-A7), v2 withdrawn before any fresh data | Done, registered 26 Dec 2026 |
| D1 | Feed contract and the Replay feed with injected faults | Done |
| D2 | Ingestion: validation, dedupe, gaps and backfill, stale detection, contract roll, live bar store | Done |
| D3-D4 | Forecast log; realized 15/30/60-minute outcomes; next-morning shadow runner | Done |
| D5 | Local dashboard (127.0.0.1): forecasts, intervals, regime, data freshness, feed health, checkpoints; accuracy sealed | Done |
| D7 | Morning job (network wait, retries, download then shadow, idempotent), launchd schedule, `doctor` | Done |

There is no Discord step: alerts appear on the dashboard.

## D1: feeds (`live/feeds/`)

**Contract (`base.py`).** A feed yields finished 1-minute bars (`Bar`: UTC open time, contract, o h l c v, source, arrival time) and
connection events (`FeedEvent`: connected or disconnected). It delivers every outright contract it gets, not only the front month, because
the volume roll rule needs them all. It does not clean, dedupe or fill: ingestion does that once for every source. `problems(bar)` names
anything that makes a bar unusable: a bar received before it finished, a time not on the minute or not UTC, a spread or another root,
high/low not containing open/close, a missing or non-positive price, a missing, negative or fractional volume. `FeedStatus` keeps what the
runner needs: connected, last message, newest bar, bar count, reconnects, and lag (how far the newest bar's close is behind now).

**Replay feed (`replay.py`).** Plays stored bars as a live source would deliver them: each bar when it finishes (plus optional latency), on
a virtual clock (a session in milliseconds) or paced in real time. `Faults` injects, on purpose: identical duplicates, conflicting second
copies, dropped bars, late (out-of-order) bars, outages (bars lost, or resent on reconnect, optionally repeating the last minutes before the
drop) and stalls (connected but silent, then a burst).

**Checks.**
- `tests/test_live_feeds.py` has one test per fault, plus tests for the validator, the status and the two separation and safety guards.
- `scripts/replay_feed.py` replays the parity harness's 24 development sessions (roll days, half days, FOMC and others). Every one comes
  back with exactly the stored values (the feed carries volume as a float, the store as an integer: converting is ingestion's job).
- `--demo` injects every fault into one session and reports what arrived.
- Only development data (`data/clean`) is replayed. Fresh data after 2026-12-24 is not.

## D2: ingestion (`live/ingest.py`, `live/store.py`)

**Store.** The store is a SQLite file of the shadow scanner's own, kept apart from the research data. It holds:
- **bars:** one row per contract and minute, the first copy received, with its source, arrival time and a backfill flag;
- **conflicts:** later copies of a stored minute with different values;
- **rejects:** bars the validator refused, with the reasons;
- **events:** connections, gaps, backfills, stale and fresh;
- **holes:** front-month minutes that did not arrive in time, and how each was resolved.

**Ingestor.** It is seeded with the clean history up to its last session and every contract's raw bars for that session (the volume roll
needs them). It then works as follows:
- **Validate and dedupe.** Calendar spreads, which a parent-symbol feed always includes, are skipped and counted. Bars the validator
  refuses are kept for review and never used. A repeat is ignored. A copy with different values keeps the
  first and is logged. A late or out-of-order bar fills its minute.
- **Contract roll.** Each live day trades the latest-expiring contract among the history's last contract and every previous session's
  volume leader. That is the same running rule as `quant/data.front_months`. A roll starts a new segment.
- **Holes.** A front-month minute is a hole if it hasn't arrived 30 seconds after it finished. With a backfill source, each run of missing
  minutes is fetched once (with up to 3 tries). What comes back is stored and flagged as backfilled; a minute with nothing is a quiet minute,
  meaning no trades. Without a backfill, a hole inside RTH, or an overnight run of 5 minutes or more, is an unverified gap. A shorter
  overnight run is assumed quiet, as the research's data checks do. A late bar resolves its hole.
- **Stale.** The feed is stale only inside RTH: when it is disconnected, or when there has been no front-month bar for more than 2 minutes.
  Overnight silence is normal. A change between stale and fresh is logged once.
- **`frame(until)`.** Returns the history plus the live days in the research's exact layout and types, ready for `quant/scanner.py`.
- **`ready(at, now)`.** Lists what stops a forecast at `at` from being trusted: a stale feed, or any front-month minute before `at` that is
  neither stored nor resolved. That includes the last bar, if it hasn't arrived yet.

**Checks.**
- `tests/test_live_ingest.py` (17 tests): exact rebuild of the research bars, the roll, duplicates and conflicts, late bars, invalid bars,
  backfill, quiet minutes, holes without a backfill, failing backfills, a reconnect with resend and overlap, a lost outage, stale only in
  RTH, and the store surviving a restart.
- `scripts/ingest_rehearsal.py` replays the raw bars of the 24 parity sessions, every contract and spreads included, through the feed and
  the ingestor. It does this clean, and again with faults injected (duplicates, a conflict, dropped bars, late bars, an outage with resend
  and overlap, a lost outage, a stall) and a backfill. Each rebuilt session must equal the clean research bars exactly. It reads raw rows up
  to 2026-03-24 only. Result: all 48 replays are exact. In the fault runs, every injected conflict is logged and the first copy is kept.
  Real data produced 0 rejected bars, 0–670 spreads a day, and the old 15:15-15:30 CT pause (before mid-2021) resolves as quiet minutes.

**Real backfill source.** This is not built yet. The `Backfill` interface takes Databento historical (the daily job's vendor) when a live
feed is chosen. Its one requirement is to raise if the requested minutes aren't available yet, so that a missing minute is never mistaken
for a quiet one.

## D3-D4: forecasts and outcomes (`live/forecasts.py`, `live/outcomes.py`, `live/shadow.py`)

**How it runs: the next-morning shadow, with no data bought.** `scripts/shadow_day.py` takes each finished fresh session that the daily
download (`scripts/update_fresh_data.py`) has fetched and that isn't in the log yet. It replays the session's raw bars through the Replay
feed and the ingestor, with the download itself as the backfill source (a minute missing from the vendor's record is a minute without
trades). It makes a decision at every 5-minute close, 5 seconds after it, on what had arrived by then. The forecasts are the ones a live
scanner would have made, because the loop and the code are the same and only the clock is virtual. A live feed would plug into the same
`run_session`.

**Decision log.** Every decision time is logged once, including refused ones and their reasons. Each row holds:
- the trading day, when it was computed, the mode and the source;
- the contract, whether the data was ready, the data's age, and the backfilled bars so far;
- a hash of every bar the forecast saw, and the model inputs (never the targets);
- the market conditions, the scanner's notes, and the forecast policy;
- the hash of the registered model files, and the git commit (marked dirty if the working tree had changes).

Every model's forecast for 15, 30 and 60 minutes is stored with its 80% interval, and `shown` marks the policy's model. Running a day again
changes nothing. The runner refuses to start if any file registered by pre-registration v3 has changed.

**Outcomes.** Each outcome is the volatility model's own target: the high minus the low over the h minutes from the decision bar's open.
- It is computed only once real data covers the whole window. The research grid makes a missing minute flat, so a partial window would
  give a wrong range.
- A window whose minutes stay missing for 30 minutes is logged as invalid, not guessed. So is one the research has no outcome for.
- Each outcome records its quiet minutes and backfilled bars.

**Sealed until pre-registration v3 is judged.** Every fresh session the shadow scanner runs on is also one of the 250 sessions v3's decisive
test will use. The shadow code therefore stores outcomes but computes no accuracy, skill, coverage or calibration, and the runner prints
counts only. A test checks that `live/` contains no such computation. Showing accuracy is a decision for the dashboard (D5): it would be an
extra look at the decisive data, which v3 limits to its two interim looks.

**Checks.**
- `tests/test_live_shadow.py` (8 tests) covers:
  - logged forecasts and outcomes equal to the batch research, and the reproduction fields;
  - running a day again;
  - missing data, which logs the decision with its reasons and no forecast;
  - outcomes waiting for their window;
  - a window with missing minutes, which is marked invalid;
  - the sealing test.
- `scripts/shadow_day.py --rehearse` runs six development sessions through the loop: FOMC, a roll day, both kinds of half day, the day after
  a holiday session, and an ordinary day. Every logged forecast and outcome equals the research's batch values. On a roll's first day,
  neither the research nor the shadow has a forecast.

## D5: the local dashboard (`scripts/dashboard.py`, `scripts/dashboard.html`, `quant/health.py`)

    uv run python scripts/dashboard.py            # http://127.0.0.1:8765
    uv run python scripts/dashboard.py --store P  # another shadow log, e.g. a rehearsal on development data

**What it shows**, refreshed every minute:
- **Banner.** Whether the newest data is a *next-morning replay* (the session replayed from the downloaded file, with when it was
  computed) or *real-time*.
- **Market.** The latest front-month price with its bar time and source, and the volatility regime (ATR against its usual level at that
  time).
- **Expected range.** The newest forecast of the shown model for the next 15, 30 and 60 minutes, with its 80% interval and how it compares
  with the usual range at that time. The other frozen models are behind a fold labelled "not validated".
- **Data freshness and downloads.** The newest bar's age (judged as next-morning or real-time), how far the downloads reach, missing days,
  the last morning run (attempts, network wait), the schedule, and whether the vendor answers.
- **Missing candles and data quality.** Holes by status, holes still open, backfilled bars, conflicting copies, rejected bars, and stale
  episodes.
- **Shadow scanner health.** Sessions finished and pending, decisions with forecasts and refused (with reasons), and outcomes recorded,
  as counts by status only.
- **Checkpoints.** Complete fresh sessions against 60, 125 and 250, the date each would be reached if every exchange session counts, and
  whether its evaluation has been logged. Evaluation results are never shown.
- **The session's forecasts.** The shown model's 15/30/60-minute ranges at every decision time, or the refusal reason.
- **Integrity.** Whether the v3-registered files are unchanged, the model file hashes, and the evaluations logged (names only).

**Sealed.** The page never shows forecast accuracy, calibration, skill, coverage, a realized range, or a forecast next to what happened.
The only read of the outcomes table anywhere in the status code is a count by status, and a test enforces it.

**Safety.**
- The server binds 127.0.0.1. The address is fixed in code, not an option.
- It answers GET only, for the page and `/api/status`.
- It refuses requests whose Host header isn't the local address, which blocks DNS rebinding.
- It sends no-store and content-security headers.
- It is read-only: the shadow log is opened with SQLite's read-only mode.
- The page is self-contained, with no external scripts or fonts, and contains no trade instruction.

`scripts/doctor.py` now prints the same facts from `quant/health.py`.

**Checks.**
- `tests/test_dashboard.py` (10 tests) covers:
  - the server: loopback only, page and status only, foreign Host refused, an error shown rather than a blank page;
  - the shown forecast equals the logged one, the price comes from the log, the health counts, and the database is read-only;
  - no outcome or accuracy field anywhere in the page's data;
  - the page is self-contained with no trade instruction, and checkpoint dates follow the exchange calendar.
- Manual run on a rehearsal log (development session 2026-03-18): `lsof` shows it listening on 127.0.0.1 only; a foreign Host gets 403.
  The page's own JavaScript, run on the real status in Node, renders every section without errors.

## D7: the morning job and the doctor

**`scripts/daily_job.py`** is what launchd runs, at 6:30 with catch-up runs at 9:30, 13:30 and 19:30 (`scripts/schedule-fresh-data.sh`):
1. **Wait for the network.** It waits up to 30 minutes for the vendor's host to answer, checking every 15 seconds. The two failed mornings
   (27 and 28 Dec 2026) were the Mac waking before its network was up.
2. **Download the missing fresh days** (`scripts/update_fresh_data.py`). It retries after a network error (DNS, connection, timeout, the
   vendor's server errors) after 1, 5 and 15 minutes. It doesn't retry a refused request such as a bad key, or a refusal by the script
   itself (files overlap, or the cost is over $1).
3. **Run the shadow scanner** (`scripts/shadow_day.py`), only if the download succeeded. It processes every finished session it hasn't
   finished yet, oldest first, so missed mornings are caught up in one run.

The result goes to `data/daily_status.json`, and a lock stops two runs from overlapping. The job is idempotent, so retries and catch-up runs
never duplicate anything:
- a day file is written whole or not at all, and only missing days are fetched;
- a shadow session counts as done only once it has finished (table `shadow_days`). A run interrupted halfway is completed on the next run:
  decisions already logged are skipped, and the rest and the outcomes are added. The result is identical to an uninterrupted run (tested).

**`scripts/doctor.py`** reads only, and exits 1 if anything needs attention. It checks:
- the launchd job and its last exit code;
- the last morning run, and whether any run happened in the last 26 hours;
- day files: missing days before yesterday, overlapping files, and whether the vendor answers;
- complete fresh sessions for v3 and why other days don't count, plus exchange sessions with no data at all;
- evaluations run and milestones reached;
- whether every v3-registered file is unchanged;
- the shadow log: sessions finished and pending, refused decisions and their reasons, outcomes by status, conflicts, rejects and open holes.

The doctor shows counts only; it never shows accuracy.

**Checks.**
- `tests/test_daily_job.py` (7 tests) covers: the network wait, retries for network errors only, the shadow running only after a successful
  download, a refusing or crashing shadow being recorded, the lock, two missed sessions run in order while a still-running session waits,
  and an interrupted run being completed without duplicates.
- First run through launchd, 28 Dec 2026: it recovered the two days the failed mornings had missed (cost $0.00). No session was complete
  yet, so the shadow had nothing to run, and the doctor reported no problems.

## Real-time sources

**TradingView webhooks: not built.** Webhooks are technically workable, per TradingView's "How to configure webhook alerts" page:
- **Request:** POST only, to port 80 or 443, over IPv4.
- **Allowlist:** four published sender IPs.
- **Timeout:** 3 seconds for the whole request.
- **Retries:** only after a 5xx response, and not after a timeout.
- **Account:** two-factor authentication must be on.
- **Limit:** an alert that fires more than 15 times in 3 minutes is stopped (one bar a minute is within it).

The terms of use (section 3) are the problem. They license "charts, alerts, webhooks" for "exclusive display-only use", and they prohibit
"any form of non-display usage". That covers "algorithmic decision-making … or any machine-driven processes that do not involve the direct,
human-readable display of such data" and "any processing of TradingView's content". Feeding webhook bars into a forecasting model is
machine processing of that data. Section 12 adds a ban on extracting data by automated means outside official APIs. Using TradingView as
this scanner's data source would likely breach the terms. A TradingView adapter is therefore on hold until the owner decides otherwise.

**Databento Live.** This is the same vendor as the history, so it gives the best parity. It is a paid service: its price and the exchange's
licence terms for this use must be checked before anything is bought. Nothing is purchased without the owner's approval.

**No live feed: next-morning shadow.** The daily job already downloads each finished day. Replaying that day through the same pipeline gives
forecasts that are identical to live ones (the replay parity harness proves it), at no extra cost and with no licence question. It can't show
anything during the session, and it can't test real-time faults on a real connection: only the Replay feed's injected ones.
