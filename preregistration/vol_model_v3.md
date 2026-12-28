# Pre-registration v3: frozen volatility forecasts on fresh MES data

Written 2026-12-26, BEFORE the first fresh MES session (the first one after 2026-12-24 is Monday 2026-12-28, which opens Sunday 2026-12-27 at
17:00 CT). Supersedes [`vol_model_v2.md`](vol_model_v2.md), withdrawn the same day before any evaluation. `scripts/test_vol_model_v3.py --register`
logs the withdrawal of v2 and the hashes of this file, the code, the configuration and the model files; it refuses if any complete fresh session
already exists. Every evaluation refuses to run if a registered file changed.

## Unchanged from v2

- **Hypotheses, thresholds and evaluation criteria** (30-minute horizon, each at 97.5% so that both together hold at 95%):
  - **H1, the forecast is usable:** CatBoost's squared-error skill against the time-of-day average has the lower end of its 97.5% range (whole
    weeks resampled) above zero; its 80% interval covers between 75% and 85% of outcomes; its calibration slope is between 0.9 and 1.1.
  - **H2, the model adds value over a simple one:** CatBoost's skill against the HAR-style model has the lower end of its 97.5% range above zero.
- **Models:** the files in `models/vol_v2/` (CatBoost for 15, 30 and 60 minutes and the three baselines), trained on MES development data
  2019-05 to 2026-03-24, byte-identical to those v2 registered. Not re-trained.
- **Features and target:** `quant/volmodel.py`; forecasts at 5-minute closes 8:35-14:00 CT (earlier on half days); target = log of the next
  h minutes' range. Data pipeline, calendar and roll rule as in this commit (MES: previous session's volume leader).
- **Data:** MES 1-minute bars downloaded after 2026-12-24 (`scripts/update_fresh_data.py`), cleaned by the same code. The spent holdout
  (2026-03-25 to 2026-12-24) is used only as feature history, never for training or evaluation.
- **What follows from the result:** H1 holds: the scanner may display the forecast range and its 80% interval. H2 holds: it uses CatBoost;
  otherwise the HAR-style model. Neither says anything about direction; no BUY or SELL signal follows.
- **Power:** H2 is underpowered at 250 sessions (roughly an even chance even if the development effect, +0.037 skill, is real). A fail means
  "not shown", not "no value".

## Changed from v2: the safeguards only (audit findings A1-A7)

| | v2 | v3 |
|---|---|---|
| A1 What counts as a session | any trading day with any bar, so the first hour of the next session (in every daily download) counted | a **complete session**: the data reaches past its RTH end (15:00 CT, or the halt of a half day) |
| A2 Degraded days | counted in the window, their forecasts dropped | not counted |
| A6 Mid-session outage | counted | not counted unless at least 90% of its RTH minutes have a bar (every development day since 2019 is at 92.4% or more; since 2022 at 99.5% or more) |
| A3 Repeated decisive run | refused only under the same `--window` label | the decisive result is `prereg:vol_model_v3:result`, once; after it nothing more may be evaluated under v3 |
| A4 Interim looks | any number, on all sessions so far | exactly two, **interim-60** and **interim-125**, each once, on exactly the first 60 / 125 complete sessions; descriptive only, they cannot end, change or re-run anything |
| A5 Degraded-day list | refreshed daily | the vendor's list as fetched at each evaluation is stored with its result (days and hash) |
| A7 Half-day range features | taken from the next full session's row (present in batch, missing live) | taken from the last full session before the day. **Bit-identical in batch**: the full development volatility frame (110,197 rows) and `session_ranges` on all 1,779 days are equal to v2's, so the registered models are unaffected |

The decisive window is **the first 250 complete fresh sessions**, as defined above, counted by `quant/prereg.py` (the same function the daily
status uses).

## Reported but not decisive
As v2: 15 and 60 minutes; skill against ATR; skill, coverage and bias by volatility regime, time of day and month; the calibration table; the
interval width in points. The live shadow scanner's own logs and dashboard are separate research and never enter this evaluation.
