# Reference: dansteeltrading.com/edge (read 2026-12-25)

A summary of structure and published numbers, in our own words. The strategies' entry/exit rules are NOT disclosed on the
page: only the product, risk, results and disclosures. Page is in Vietnamese with an English toggle.

## What the index page is
"Each edge is a rule-based setup we test on historical data, then track live. Results shown are backtests unless noted."
Seven cards, each: name, status badge, one-line description with the fixed risk figures, three headline numbers (P/L, win rate,
max drawdown), a small caption (backtest years, size, stop, average loss, worst loss), a hypothetical-performance notice, link to detail.

| Edge | Market / product | Status | Backtest | P/L | Win | Max DD |
|---|---|---|---|---|---|---|
| IC Alert | SPX index options | Live from 2026-12-07 | 2022-26, 1 contract | +$34,271 | 75.8% | -$6,652 |
| Pulse Swing | large-cap stocks, multi-day | forward test | 2017-26, $1,000/position | +$16,071 | 64.8% | -$2,063 |
| Anchor Put | SPX intraday options, no stop | forward test | 2021-26 | +$43,495 | 68.7% | -$8,494 |
| Volt Condor | TSLA options | forward log | 2020-26 | +$10,958 | 81.9% | -$628 |
| Morning Vector | SPX 0DTE debit spreads, intraday | forward test | 2020-26, 351 trades | +$13,692 | 39.6% | -$2,059 |
| Cadence Pair | monthly ETF pair | paper log | 2002-26 | +$245,028 | 64.7% | -$12,470 |
| Gap Signal | SPX overnight spreads (1DTE), no stop | forward test | 2026 only, "descriptive", 218 nights | +$12,094 | 83.9% | -$7,736 |

None is a futures strategy. Statuses ladder: backtest -> paper log / forward log -> forward test -> live.

## What each detail page contains (the part worth copying)
1. Header: edge name, market, sample size and years, "backtest" vs "descriptive" tag.
2. Fixed-size framing: everything for ONE contract (or fixed $ per position), with expected stop, average and maximum risk, average and worst loss.
3. Three headline stats with the trade count beside each.
4. Cumulative P/L curve with a vertical "Live" marker where live tracking began, and a live-results strip (closed trades, W/L, P/L since the start date).
5. Drawdown-from-peak chart with the deepest point.
6. Per-year table: trades, win %, P/L, max DD, worst trade.
7. Backtest summary table: trades and per month; total P/L after estimated fees; win rate next to the BREAKEVEN win rate; average win/loss in $ and % of risk;
   largest win/loss; profit factor; expectancy per trade in $ and % of risk; max drawdown; longest losing streak; average hold time;
   Sharpe and Sortino per trade and per year.
8. Data allocation and fill sensitivity: share of P/L from data used to BUILD the rules / looked at a 2nd time / never seen; total P/L at normal fills vs worst-case fills.
9. "How it works", "What to expect" (e.g. many small losses offset by bigger wins; losers can cluster).
10. Product details: structure, multiplier and settlement, account type needed, sizing and risk per trade, how to enter from an alert.
11. Disclosures: CFTC Rule 4.41 hypothetical-performance warning; part of the data was used to select rules; fees, slippage and fills differ in live trading; not an investment advisor.

## Things the page does that matter for us
- Shows the breakeven win rate beside the actual one (Gap Signal: 83.9% win vs 81.1% breakeven, profit factor 1.22).
- Discloses when 100% of the data was used to build the rule and that the 95% interval of expectancy includes zero
  (Gap Signal: -$50 to +$155 per trade). This is the honest part to copy.
- High win rates come with large losers and no stops (Gap Signal avg win +$364, avg loss -$1,556): the same shape as our `scalp_demo`.
- The lowest win rate (Morning Vector, 39.6%) has the best-looking risk shape: fixed small stop, winners 2.2x the losers, profit factor 1.45.
