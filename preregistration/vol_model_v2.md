# Pre-registration v2: frozen volatility forecasts on fresh MES data

> **WITHDRAWN on 2026-12-26, before any fresh data, and superseded by [`vol_model_v3.md`](vol_model_v3.md).** An audit of this
> pre-registration's safeguards found gaps (partial and degraded sessions counted, a second decisive run possible under another label, unlimited
> interim looks, an unfrozen degraded-day list, a half-day lookup that worked only in batch). No evaluation was ever run under v2 (0 complete
> fresh sessions existed); the withdrawal is logged as `prereg:vol_model_v2:withdrawn`. Hypotheses, thresholds and models carry over to v3
> unchanged. This notice is the only edit to this file, which is why its hash no longer matches v2's registration (and `scripts/test_vol_model.py`
> therefore refuses to run).

Written 2026-12-26, after the development study (`reports/volmodel/report.md`, MES 2019-05 to 2026-03-24, walk-forward 2021-2026) and BEFORE any
MES data after 2026-12-24 has been downloaded. `scripts/test_vol_model.py --freeze` trains the models, saves them in `models/vol_v2/`, and logs the
hashes of this file, the code, the configuration and the saved models. The evaluation refuses to run if any of them change, refuses a window it
has already judged, and never re-fits anything.

## What is frozen
- Features and target: `quant/volmodel.py` (forecasts at 5-minute closes 8:35-14:00 CT, earlier on half days; target = log of the next h minutes'
  range, h = 15, 30, 60). Data pipeline, calendar and roll rule as in this commit (MES: previous session's volume leader).
- Models, all trained on MES development data only (2019-05 to 2026-03-24), the last 20% of those days used for CatBoost early stopping and for
  the 80% interval's residual quantiles: CatBoost (fixed parameters in `quant/volmodel.py`), and three baselines: the time slot's average over the
  previous 20 sessions, ATR, and the HAR-style regression.
- The spent holdout (2026-03-25 to 2026-12-24) is NOT used for training or evaluation. Its bars are read only as history for features
  (rolling 20-session averages) at the start of the fresh window.

## Fresh data and the window
MES 1-minute bars downloaded after this registration, cleaned by the same code. **Decisive window: the first 250 trading sessions after
2026-12-24** (about the calendar year 2027). Interim reports at 60 and 125 sessions are descriptive only: they cannot end, change or re-run anything.

## The two hypotheses (decisive, at the 30-minute horizon; each at 97.5% so that both together hold at 95%)
- **H1, the forecast is usable:** CatBoost's squared-error skill against the time-of-day average is above zero (lower end of its 97.5% range,
  resampling whole weeks, above 0); its 80% interval covers between 75% and 85% of outcomes; its calibration slope (realized on forecast log range)
  is between 0.9 and 1.1.
- **H2, the model adds value over a simple one:** CatBoost's skill against the HAR-style model is above zero (lower end of its 97.5% range above 0).

Development estimates: H1 skill +0.55, coverage 0.80, slope 1.00 (expected to hold); H2 skill +0.037 [+0.019, +0.053] over five years, but within a
single year it ranged from +0.013 (not significant) to +0.057. **H2 is underpowered at 250 sessions** (roughly an even chance of passing even if
the development effect is real): a fail means "not shown", not "no value".

## What follows from the result
- H1 holds: the scanner may display the forecast range and its 80% interval. If H1 fails, it shows the HAR-style forecast or nothing.
- H2 holds: the scanner uses CatBoost. If H2 fails, it uses the HAR-style model (simpler, nearly as good, easier to keep identical live).
- Neither says anything about direction. No BUY or SELL signal follows from either.

## Reported but not decisive
15 and 60 minutes; skill against ATR; skill, coverage and bias by volatility regime, time of day and month; the calibration table; the interval
width in points.
