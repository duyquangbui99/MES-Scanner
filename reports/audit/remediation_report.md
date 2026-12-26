# Audit remediation (Phase A)

26 December 2026. Baseline: git tag `pre-remediation` (commit 6863452, the version audited in `audit_report.md` and the one that produced
pre-registration v1). Work: branch `audit-remediation`. Every number below comes from the scripts in `audit/` (outputs in
`reports/audit/post_remediation/`) and `audit/compare_results.py` (full before/after tables in `remediation_changes_tables.md`).

## What changed, finding by finding

| # | Finding | Fix | Verified by |
|---|---|---|---|
| 1 | Research grid back-filled opening minutes from later prices | No back-fill. Each day records its first traded minute and its halt; a window that starts earlier or ends later is dropped (`Grid.valid`) | `tests/test_research.py` (grid tests); audit: 0 rows priced from the future |
| 2 | Day-level values on rows before they exist | `features.known_from`: overnight high/low from 8:30, opening range and 9:00 close from 9:00, gap and day open once the 8:30 bar has opened | `tests/test_truncation.py`: every feature and all 43 signal sources, 6 cut times, synthetic data every run and a real MES day when present. Removing the masks makes it fail |
| 3 | `prev_rth_close` blank before 8:30 in live-like data | Looked up by trading day, not via today's RTH bars | same test (asserts it is set all night) |
| 4 | No exchange calendar | `quant/calendar.py`: which days close early from the published CME calendar; when they halt from the exchange's two kinds of short session (12:00 CT holiday sessions, 10:30 CT before 2012-09; 12:15 CT stock-market half days), one documented override | Matches all 61 MES and 62 ES early closes in the data to the minute (ES: 4 with one bar in the halt minute); `tests/test_calendar.py` |
| 4 | (applied) | Research windows end before the halt; backtest entries stop and positions go flat earlier on half days; previous-day levels skip half sessions | calendar and truncation tests |
| 5 | Roll lag | Measured instead of assumed (`audit/check_rolls.py`, volume only): rule chosen per instrument, see below | `tests/test_data.py` (both rules) |
| 8 | Random baseline | The event's own bars are excluded from its baseline; matching on relative-ATR deciles (three buckets where a decile has under 30 entries) | `tests/test_research.py` (planted volatility drift: the decile baseline absorbs it, three buckets invent an effect) |
| 9 | Bootstrap independence | Ranges and p-values resample whole weeks | placebo on real data: 3-9% false positives at p < 0.05 (mean about 6%; `ret_30` at 9% in discovery is still slightly liberal) |

Tests: 107 before, 122 after, all passing.

### Rollover: the measurement changed the fix
Volume crossover happens in the **session after** CME's published roll date: every ES roll, and every MES roll until mid-2022. Since late 2022
MES volume crosses a session later still. So:

| Rule | ES: days not the volume leader (its share) | MES: days not the volume leader (its share) |
|---|---|---|
| Previous session's volume leader (old rule) | 36 (median 33%, min 17%) | 28 (median 35%, min 18%) |
| Session after CME's roll date | **2 (49%)** | 15 (median 11%, **min 4%**) |

ES now rolls by the calendar. MES keeps the volume rule: a day late in a contract with a third of the volume is better than a day early in one
with 4-11%. The audit's finding 5 is therefore resolved as "measured and accepted" for MES. MES data are byte-identical to before; ES was re-cut.

## Bugs found during the remediation

1. **Opening-range rules counted the previous evening (actual bug, now fixed).** `orb`, `slow_orb` and `failed_orb` took the day's *first* close
   beyond the opening range, but the trading day starts at 5 PM the evening before, and the old frame showed the opening range on those evening
   rows. When an evening close happened to sit beyond the (not yet formed) range, it became the "first breakout"; the entry window then dropped
   it, and the real breakout after 9:00 was never taken. About half of the breakout signals were lost this way (`orb`: 1,153 trades before,
   2,235 after). The availability masks fix it.
   The truncation test cannot catch this kind of bug (by 9:05 both prices are in the past); comparing results before and after did.
2. **A regression I introduced and fixed:** `break_retest` read each level from the first RTH row, where the opening range is now blank (correctly),
   so it lost its opening-range levels. Levels are now read once they exist.

## Changes to published results

No verdict changed: all 32 catalog edges are still Rejected, no search rule qualifies, none of the four ES confirmations passes, no research event
is tradable, and the five trader rules still lose. What moved:

| Result | Before | After | Why |
|---|---|---|---|
| `slow_orb` (15m opening-range breakout), MES discovery | +0.68 pts/trade, 1,105 trades | **-0.43**, 2,089 trades | opening-range bug: the only positive discovery result among the 15m rules was an artifact |
| `orb` (5m), MES | -0.58 / -0.14 (disc/val), 1,153 trades | -0.84 / -0.67, 2,235 trades | same bug |
| `slow_orb`, ES 2010-19 | -0.40, 1,493 trades | -0.45, 2,608 trades | same bug |
| `gap_go`, MES | +1.55 / +0.87 | +1.53 / +1.08 | half-session levels; still too few validation trades to pass |
| Trader rule 5 (previous-day break and retest), MES | -0.97 pts/trade | -1.09 | previous-day levels skip half sessions |
| Other four trader rules | -0.40 to -0.85 | -0.41 to -0.85 | within 0.02 pts |
| Baseline backtest (all setups / taken) | -1.087 / -1.005 | -1.073 / -1.015 | calendar cut-offs |
| Event research: behaviours discovered / replicated / confirmed | 1 / 0 / 0 | **3 / 0 / 0** | new baseline (event excluded, ATR deciles, weekly resampling) |
| Event research: tradable results positive in all three periods | 0 / 88 | 0 / 88 | |
| Daily study | unchanged | unchanged | MES data identical; module unaffected |

Median change of a research effect: 0.006 points. The ten largest moves are all in the opening-range and previous-day events, as expected from
the bug and the half-session rule.

**Pre-registration v1 cannot be re-run**: the holdout is spent and the script refuses a second run on it, and its registered code hashes now differ
from the working tree. The registered code is preserved at the `pre-remediation` tag. On non-holdout data, with the corrected code, the audit's
reading stands: after a thrust bar the range is +12.9% (MES) and +11.1% (ES) larger than a standard volatility model predicts; on gap days, +1%.

## Data and the experiment ledger

- The spent MES holdout file is untouched (same hash). The corrected pipeline wrote its re-cut copy to `data/holdout/MES_1m_v2.parquet`, which
  nothing reads. The pre-remediation clean data are kept in `data/clean_pre_remediation/`.
- The vendor data have **no bars for ten holiday sessions between November 2012 and February 2014**, raw download included. Either CME held no
  session or the data are missing; it cannot be told offline and affects nothing (those days simply do not exist in the data).
- The ledger grew from 587 to 1,675 entries. The additions are re-analyses of the same hypotheses, not new ones: two research passes (code
  `f7bb036719`, superseded and noted in the log, and the final `5bd907adb0`), plus reruns of the ES confirmations, the trader rules and the baseline.
  For multiple-testing purposes, count unique hypothesis names, not log lines.
