# Pre-registration v1: volatility expansion after a thrust bar or an opening gap

Written 2026-12-26, before any outcome in the data below was computed. The script `scripts/test_vol_expansion.py` implements exactly
this; its hash and this file's hash are logged (`--register`) before the test runs, and the test refuses to run if either changes.

## Why this hypothesis
It is the only behaviour that repeated in all three periods of the event research (`reports/research/summary.md`), found by looking at the MFE/MAE
table after the fact (so it was NOT a counted test). Estimated 30-minute range expansion versus matched random entries:

| | MES 2019-23 | MES 2024-26 | ES 2010-19 |
|---|---|---|---|
| thrust bar | +23% | +42% | +15% |
| opening gap | +15% | +14% | +16% |

This is volatility clustering. It says nothing about direction and is not an edge. The hypothesis is about RISK, and is tested as such.

## The hypothesis (one)
In the 60 minutes after a **thrust bar** or an **opening gap**, the price range is at least 10% larger than in the 60 minutes after a matched random
5-minute close.

## Definitions (frozen)
- Events: `thrust_bar` and `opening_gap` exactly as in `quant/events.py` (range >= 2 ATR of the bars before, volume >= 2x its same-time-of-day average,
  close in the top or bottom 20%; gap >= 0.3% from the previous RTH close at the 9:05 CT close). Decisions 8:30-14:00 CT, degraded days excluded.
- Window: MES, trading days **2026-03-25 to 2026-12-24** (the untouched holdout). Rolling baselines (relative volume and volatility, 20 sessions) may read
  earlier days; nothing later is read.
- Entry reference: the open of the 1-minute bar after the event candle closes.
- Range: highest high minus lowest low over the 60 one-minute bars from that open (equal to MFE_60 + MAE_60).
- Baseline: the average range for all 5-minute closes in the same period with the same half-hour of the day, the same volatility bucket
  (ATR / its 20-session same-slot average: <0.8, <1.25, else) and the same 15m trend sign (`quant/research.py`).
- Per event: R = range / baseline - 1. Primary statistic: the mean of R over all events of both types (each event weighted equally), with a 95% range from a
  bootstrap that resamples whole trading days (4,000 resamples, seed 1).

## Decision rule (all must hold for SUPPORTED)
1. at least 100 events in the window (the count is known in advance: 90 thrust bars + 104 gaps = 194),
2. pooled mean R >= +0.10,
3. the lower end of the 95% range > 0,
4. the mean R of each event type separately > 0.
If events < 100 the result is INCONCLUSIVE. Otherwise any failure means NOT SUPPORTED. One run on this window. No parameter, definition, window or
threshold is changed afterwards; a different idea is a new pre-registration with its own count.

## Reported but NOT decisive (descriptive)
- Per event type, and at a 30-minute horizon.
- Risk calibration, the way the hypothesis would be used: the share of events whose adverse excursion within 60 minutes reaches 1.5 ATR (a typical stop),
  against the matched baseline; and the share reaching 1.8 ATR (that stop widened 1.2x) against the baseline's share at 1.5 ATR.
  Prior estimate behind the 1.2: the mean 60-minute expansion in the three earlier periods was about +15-20%.

## What this does and does not claim
- Use if supported: after these events, widen ATR-based stops by about 1.2x and cut size by about 1/1.2, or skip entries whose fixed stop would be inside the
  expected range. Nothing here says any entry has an edge; no entry rule is tested for profit.
- Costs, the news calendar and the 5 earlier failed rules are irrelevant to this test and are not used in it.
- The MES holdout is spent by this test. Future final evaluations need data from after 2026-12-24 (new forward data, tested once, with its own pre-registration).
