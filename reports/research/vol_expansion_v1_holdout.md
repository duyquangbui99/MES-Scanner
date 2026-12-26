# Pre-registration v1, run on window 'holdout' (2026-03-25 to 2026-12-24)

Spec: `preregistration/vol_expansion_v1.md`, registered hashes verified. Events: 194 (90 thrust bars, 104 opening gaps; 18 more dropped earlier for missing conditions). Candidate random entries in the window: 12,517.

## Result: SUPPORTED

- pooled 60-minute range vs matched baseline: **+21.4%** (95% range +6.2% to +36.5%, p = 0.0020) over 194 events
- thrust_bar: +39.2% (95% range +11.9% to +66.0%) over 90 events
- opening_gap: +6.0% (95% range -3.0% to +16.0%) over 104 events

| decision check | holds |
|---|---|
| at least 100 events | yes |
| pooled mean >= +10% | yes |
| 95% range above zero | yes |
| each event type > 0 | yes |

## Descriptive (not decisive)
- 30-minute range expansion: +19.6% (95% range +6.6% to +33.1%)
- 60-minute range expansion: +21.4% (95% range +6.2% to +36.5%)

| measure                                                              |   events |   matched baseline |   difference |
|:---------------------------------------------------------------------|---------:|-------------------:|-------------:|
| stop at 1.5 ATR touched within 60 min                                |    0.495 |              0.489 |        0.006 |
| stop widened 1.2x (1.8 ATR) touched, against the baseline at 1.5 ATR |    0.448 |              0.489 |       -0.04  |

A matched baseline is the average over random 5-minute closes in the same window with the same half-hour, volatility bucket and 15m trend sign.