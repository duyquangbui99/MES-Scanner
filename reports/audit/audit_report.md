# MES Scanner: independent audit

26 December 2026. Scope: the whole repository as it stands (data pipeline, features, setups and rules, backtest engine, event research engine,
daily study, statistics, pre-registration v1). No entry rule was added or tuned, no live code was written, and no production module was changed:
every check lives in `audit/` and reads only MES development data (2019-05 to 2026-03-24) and ES 2010-06 to 2019-05.

Reproduce: `uv run python audit/check_lookahead.py`, `audit/check_data.py`, `audit/check_stats.py`, `audit/vol_predictability.py`, `audit/check_warmup.py`.

## Summary

| # | Finding | Kind | Effect on published results | Fix |
|---|---|---|---|---|
| 1 | Research grid back-fills missing opening minutes from later prices | Bug | None measured: every day in both datasets has an 8:30 bar | Remove `bfill`; mark such slots invalid |
| 2 | Day-level values written onto rows before they exist (overnight high/low, opening range, gap, 9:00 close) | Latent leak | None: 43 detectors, no past signal changes | Mask each column until it is known |
| 3 | `prev_rth_close` and `gap` blank in live-like data before 8:30 although knowable | Live parity bug | None today; would break any pre-8:30 rule | Compute from the previous day only |
| 4 | Early-close and holiday sessions treated as normal days | Bug / bias | 0.6-0.7% of research windows partly flat; half sessions used as "previous day" | Exchange calendar; drop windows crossing the close |
| 5 | Roll day: the contract switch lags the volume by one day | Bias | 1 day per roll traded in the minority contract (17-35% of volume) | Calendar roll date, or accept |
| 6 | Slippage of 1 tick with zero latency | Optimistic cost | Understates cost exactly where events happen (entry minute spans 13-16 ticks) | Measure from trades data |
| 7 | Degraded days excluded with the vendor's after-the-fact flag | Mild selection on hindsight | About 25 days | Keep, but note; or include and flag |
| 8 | Random baseline: coarse volatility matching; 30% of the pool are events | Bias toward zero (dilution) and toward "expansion" (coarse match) | Thrust-bar expansion overstated by about a quarter | Exclude event bars; continuous volatility adjustment |
| 9 | Bootstrap slightly liberal in smaller samples | Calibration | Placebo false positives 1-9% for a nominal 5% | Block bootstrap by week; report placebo rates |
| 10 | 587 experiments logged; FDR only within families | Multiple testing | Any single positive needs fresh data | Keep the ledger; project-wide accounting |
| 11 | The MES holdout was used once (pre-registration v1) | Status | No untouched data left in the repository | Collect data after 2026-12-24 |
| 12 | v1 "SUPPORTED" mixes two different effects | Interpretation | Gap part is ordinary day volatility; thrust part is real | Read v1 as "thrust bars only" |

Confirmed correct: bar timestamps, daylight saving, the trading-day boundary, roll segmentation, the exit and fill logic, walk-forward purging in
the daily study, the false-discovery and bootstrap code, and every signal detector against look-ahead.

## 1. Look-ahead and future-data leakage

**Method.** A truncation test on real data (`audit/check_lookahead.py`): every feature and every signal is computed once on the full history and
once on data cut at a time T; everything visible by T must be identical. A live scanner only ever has the cut data, so this is also the parity test.
Three days (ordinary, roll period, pre-holiday) x six cut times (17:30 the evening before, 07:00, 08:40, 09:10, 11:00, 14:30) x all columns of the
5-minute and 15-minute frames x 43 signal detectors (8 research events, 5 trader rules, the 2 baseline setups, 30 search rules).

**Signals: clean.** No detector's past signals change when later data is removed. No backtest, rule search or research result used future data.

**Features: seven columns hold values before they exist** (finding 2). In the full-history frame they are filled for the whole trading day:

| Column | Where | Known from | Largest difference seen |
|---|---|---|---|
| `onh`, `onl` (overnight high/low) | `quant/features.py:96-98` via `day_levels` | 8:30 CT | 32.25 points |
| `or_high`, `or_low` (opening range) | `quant/rules.py:29-30` | 9:00 CT | 25.0 points |
| `gap` | `quant/rules.py:59` | 8:30 CT | value vs blank |
| `ret_first30` | `quant/rules.py:72` | 9:00 CT | value vs blank |
| `day_open` (inside `gap_go`, `first_hour_momentum`) | `quant/rules.py:247, 386` | 8:30 CT | not a stored column |

Every current consumer checks the time before using them (RTH-only bars, `open_mod >= 9:00`, the 9:00 and 13:30 checks), which is why no signal
changed. They are hazards: the next rule or any model that reads these columns on an earlier row will leak silently. Fix: blank each column on
rows before its availability time, so the batch frame equals the live frame by construction, and keep the truncation test in the test suite.

**Finding 3, the reverse problem.** `prev_rth_close` (and hence `gap`) is blank in the cut data before the day's first RTH bar, because it is
looked up from a table that only lists days with RTH bars. Yesterday's close is known all night, so a live scanner would get a blank where the
backtest has a value. No current consumer runs before 9:00. Fix: map the previous day's close by date, not via today's RTH bars.

## 2. The research grid's back-fill (finding 1)

`quant/research.py:74`: `pd.DataFrame(arrays["c"]).ffill(axis=1).bfill(axis=1)`. Forward-filling a minute with no trades at the previous close is
correct. Back-filling is not: if a day's first minutes had no trades, they would take the first LATER close, and an entry at 8:30 would be priced
from the future.

Measured exposure (`audit/check_data.py`): **zero**. Every one of the 1,776 MES and 2,280 ES days has an 8:30 bar, so no entry or window ever used
a back-filled price. Still a bug; remove `bfill` and treat any slot before the first trade as invalid.

A related bias the forward-fill creates (finding 4): on **61 MES and 62 ES early-close days** (holiday Mondays and half days, closing between
10:29 and 12:14 CT), the grid carries the last price flat to 16:00. **0.69% (MES) and 0.55% (ES)** of research windows run into that flat stretch,
understating their range and returns. Both events and the random baseline are affected, so the bias is small. The same half sessions also serve as
the "previous day" for the next day's levels. There is no exchange holiday calendar in the repository.

## 3. Session boundaries, rollover, timestamps and costs

- **Timestamps: correct.** 99.9% (MES) and 99.5% (ES) of sessions start with a bar stamped exactly 17:00 CT, and every day's first RTH bar is
  stamped 8:30. That confirms Databento's bar-open convention, which the whole code base assumes.
- **Daylight saving and the trading day: correct** (unit tests cover both changes). No trading day mixes two contracts.
- **Maintenance hour:** ES 2010-15 has 24,618 bars between 16:00 and 17:00 CT (the older trading schedule). They sit outside every window used and
  do not affect results.
- **Rollover (finding 5).** The front month is chosen from the previous day's volume, which is reproducible live. On the first day after volume
  moves to the new contract, the system is still on the old one: this happened on **every roll (28 of 28 MES, 36 of 36 ES)**, with the traded
  contract holding a median 33-35% (minimum 17%) of that day's volume. Prices are fine; relative volume and slippage are slightly off on those days.
  Trades and research windows never span a roll; ATR, EMAs and levels restart at each roll.
- **Costs (finding 6).** Commission of $2.50 a round trip is realistic. Slippage of 1 tick each way, with the fill at the next minute's open, is
  optimistic where it matters. The 1-minute range during RTH is a median 8 ticks on MES (3 on ES), but the entry minute after a thrust bar spans a
  median 16 ticks (90th percentile 37), after a gap 13. A webhook or manual entry arrives seconds late. OHLCV data cannot measure spread or queue
  position; only trades or order-book data can. Every "net" result in the repository is therefore a best case. Targets that must trade 1 tick
  through, and stops filled at the worse of the stop and the open, are conservative and correct.
- **Degraded days (finding 7)** are dropped using the vendor's whole-day flag, which is only known afterwards. About 25 days are affected; the
  bias is mild, but a live system cannot do the same.

## 4. Historical vs live feature parity

There is no live code yet, so parity is about what the live code must reproduce:

- **The truncation test is the parity test.** The current feature code passes it except for findings 2 and 3.
- **Warm-up** (`audit/check_warmup.py`): ATR, the 15m and 5m EMAs, RSI(2) and VWAP equal the backtest's values once the live process has loaded
  **2 days** of history (1 day: within 0.002 points). Relative volume and relative volatility need **at least 21 sessions** of history for every
  5-minute slot (with fewer, they are blank or off by up to 100%), and that history must include the previous contract, as the backtest's does.
- **Rolls.** The live process must switch contract on the same rule and reset indicators at the same moment. A back-adjusted feed (TradingView's
  default continuous contract) would not match.
- **Bars.** The backtest only ever sees finished 1-minute bars. A live process must never compute from a bar still forming, and the TradingView
  feed must be compared with Databento bars for price, volume and timestamp before anything is trusted (a Phase 3 item still open).

## 5. Statistical methodology and the random baseline

- **Calibration on real data** (`audit/check_stats.py`): 150 sets of 600 random pseudo-events each, tested like real events. False-positive rates
  at p < 0.05: 1-7% in the discovery period, 4-9% in validation (nominal 5%; standard error about 2 points). Acceptable, slightly liberal in the
  smaller sample (finding 9). The day-clustered bootstrap does not allow for volatility clustering across days, which matters for volatility metrics.
- **Strata are well populated:** every event's matched baseline rests on at least 30 random entries (median 644-3,045).
- **Pool contamination (finding 8):** 30-32% of the random-entry pool are themselves events. That pulls measured effects toward zero (conservative
  for discoveries, but it also makes "no effect" slightly too easy to conclude).
- **Coarse volatility matching (finding 8):** matching on three ATR buckets leaves events more volatile than their baseline. With ATR deciles
  instead, the thrust-bar expansion falls from +20% to +15% (MES 2019-23), +31% to +25% (MES 2024-26), +11% to +9% (ES). The gap's does not change.
- **Multiple testing (finding 10):** the log holds 587 experiments (530 research tests, 38 rule tests, 10 trader-rule runs, 4 confirmations, the
  rest baselines and the pre-registration). Benjamini-Hochberg was applied within each family of 88 tests, not across the project. With this many
  looks, a single positive result anywhere is expected by chance; only fresh, pre-registered data can confirm one.
- **The holdout (finding 11)** was opened twice: once to count events (no outcomes computed) and once for the single guarded v1 run. It is spent.
  ES and the MES development data have been used repeatedly. **No untouched data remains in the repository**; the next is MES after 2026-12-24.

**Re-reading pre-registration v1 (finding 12),** using non-holdout data only, so the holdout result itself stands as recorded:

| | Expansion vs 3-bucket baseline | A random bar on the same day | Left unexplained by a standard volatility model (section 6) |
|---|---|---|---|
| Thrust bar, MES 2019-23 | +20% | +2% | +13% (all MES test years) |
| Thrust bar, MES 2024-26 | +31% | +24% | |
| Thrust bar, ES 2010-19 | +11% | +8% | +11% |
| Opening gap, MES 2019-23 | +15% | +14% | +1% |
| Opening gap, ES 2010-19 | +17% | +13% | +1% |

The opening gap's "expansion" is not about the gap minute: any bar on a gap day shows it, and an ordinary model with the overnight range explains
it. The thrust bar carries genuine extra information, about +11-13% more range than a standard model predicts, on both instruments. v1 passed
largely on the strength of the thrust bars.

## 6. Can volatility and regime be predicted better than simple historical baselines?

Walk-forward by calendar year, each year predicted only from earlier years (`audit/vol_predictability.py`). Skill = reduction in squared error of
the log range against the baseline, with a 95% range from resampling days.

**Intraday (next 60 minutes' range after a 5-minute close, 8:35-14:00 CT):**

| Model | MES skill vs baseline | ES skill vs baseline |
|---|---|---|
| Baseline: the same time slot's average over the previous 20 sessions | 0 | 0 |
| + current 5-minute ATR | +41% [+38%, +44%] | +33% [+31%, +36%] |
| + last hour's range, yesterday's and the overnight range, relative volume, time of day | **+49%** [+47%, +52%] | **+44%** [+42%, +46%] |
| + gap size, gap-day and thrust-bar flags | +49% | +44% |

**Daily (8:30-15:00 range, using only what is known at 8:30):** a 20-day average explains R² 0.27-0.29. Yesterday, 5-day and 20-day ranges
(a HAR model) improve on it by 17-18%; adding the overnight range and gap, by **26%** [+20%, +30%] on both instruments.

**Regime type: not predictable.** The day's trend efficiency (|close - open| / range) from 8:30 information has skill -0.3% (MES) and +0.2% (ES)
against its historical mean; a classifier for trend days (efficiency >= 0.5) scores AUC 0.52-0.53, barely above chance.

So **how much the market will move is highly predictable; which way, and whether it will trend, is not** with this data. This is consistent with
every directional test in the repository.

## Recommended next steps

1. **Put the repository under git before changing anything.** There is no version control; v1's registered hashes refer to the files as they are
   now, and fixing findings 1-3 would otherwise destroy the exact code that produced it.
2. **Fix findings 1-4**, and turn the truncation test into a permanent unit test so any new feature is checked for look-ahead automatically.
3. **Measure costs** from Databento trades (or top-of-book) data for a sample of MES days, especially around thrust bars and the open (price quote
   first). Replace the flat 1-tick assumption with measured costs by condition.
4. **Improve the baseline method** before any new research: exclude event bars from the random pool, adjust for volatility continuously (a
   regression on log ATR and the section-6 predictors) instead of three buckets, and bootstrap by week for volatility metrics.
5. **Use what is predictable for risk, not for direction.** The section-6 model is a ready volatility forecast: it could set stop distances and
   position size, or skip trades whose expected range is small relative to cost. Any such use is a new pre-registration, tested on data after
   2026-12-24 as it arrives.
6. **Build a parity harness before Phase 3:** replay stored 1-minute bars one at a time through the future live code and require equality with
   the batch frame; keep at least 21 sessions of per-slot history; same roll rule; compare TradingView bars with Databento.
7. **Keep to the plan's gates:** no live scanner and no ML model until a candidate shows out-of-sample profit after realistic costs on data it was
   never chosen on. None has.
