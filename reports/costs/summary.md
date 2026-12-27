# Real MES costs: what the TBBO sample shows (26 December 2026)

Sample: every trade with the book before it, in a window from 1 minute before to 5 minutes after each of 242 events from April 2025 to March 2026
(122 thrust bars, 113 opening gaps at 9:05 CT, 7 FOMC statements); bought for $11.29 of Databento credits. Full tables: `report.md`.
Method: `quant/costs.py` (tested on hand-built tapes), run by `scripts/measure_costs.py`. 1 tick = 0.25 points = $1.25.

## Findings

| Question | Answer |
|---|---|
| Spread at thrust bars and opening gaps | 1 tick in 96-100% of events, the same as a minute earlier |
| Spread at the FOMC statement | Median 7 ticks at 13:00 (1 tick a minute before) |
| Market order vs the backtests' fill (next minute's open + 1 tick), 0-5 s delay | Equal or slightly better: -0.6 to 0.0 ticks at thrust bars and gaps. The backtests were not optimistic here |
| Same with a 30 s delay | Thrust bars +0.2, gaps +0.7 ticks worse on average, ranges include zero; 10% of the time 17-20 ticks worse |
| At the FOMC statement | 2-5 ticks worse than assumed at 0-1 s |
| Drift during the delay, in the event's direction | None measurable at the event moment (thrust bars +0.3 / +0.6 / +0.7 ticks at 1 / 5 / 30 s, all ranges include zero) |
| Stop slippage beyond the stop | Mean 0.0-0.2 ticks at thrust bars and gaps (median 0); up to 0.6 at FOMC. The backtests assumed 1 |

## What it means

1. **The backtests' cost model was realistic to conservative** for MES at these moments: entries cost about what was assumed with a fast order,
   and stops slipped less. Fills were if anything up to about 1.3 ticks (0.3 points) cheaper per round trip than assumed.
2. **No earlier result changes.** Every rule tested was about zero before costs and -0.4 to -1.1 points after them; 0.3 points of saved cost
   does not make any of them profitable, and the out-of-sample verdicts stand.
3. **Delay matters more than spread.** At 30 seconds the average is still small, but the tail is wide (a tenth of entries 4-5 points worse).
   Anything that alerts a human by phone should be costed with that tail; an automated path should be timed.
4. **Avoid the FOMC minute.** Spreads widen about sevenfold; the news filter in the baseline config already blocks entries from 15 minutes before
   to 30 minutes after.

## Limits

- The book is seen only at trades (TBBO); one contract; delays assumed, not measured; limit-order queue position unknown.
- No ordinary full sessions were bought, so "ordinary time" is approximated by the minute before each event. For ordinary moments the backtests'
  assumption is, if anything, more conservative still (spreads were 1 tick there too).
