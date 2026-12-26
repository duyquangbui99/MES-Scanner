# Overnight-range break

**Rejected** · MES futures · 1,697 trades, 1 contract · backtest

First RTH 5m close beyond the overnight high or low, in that direction. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -0.56 pts is not positive
- validation expectancy -0.81 pts is not positive
- validation 99.8% range of expectancy starts at -2.35 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$5,487 | 42.3% (breakeven 45.9%) | -$5,710 | 0.86 | -$3.23 (-0.10R); 95% range -$5.80 to -$0.70 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      141 |    44   |    -130   |        306.9 |       -57.5 |
| 2020   |      197 |    39.1 |   -1225   |       1413.8 |      -166.2 |
| 2021   |      253 |    39.9 |    -955   |       1287.5 |       -83.8 |
| 2022   |      260 |    43.1 |    -670   |       1243.8 |      -140   |
| 2023   |      258 |    45   |    -120   |        872.5 |       -81.2 |
| 2024   |      273 |    39.6 |    -686.2 |       1286.9 |       -85   |
| 2025   |      258 |    45.7 |   -1077.5 |       2195.6 |      -367.5 |
| 2026   |       57 |    40.4 |    -623.1 |        835   |      -122.5 |
| Total  |     1697 |    42.3 |   -5486.9 |       5710   |      -367.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,697 over 83 months (20.4 a month) |
| Win rate vs breakeven | 42.25% vs 45.92% |
| Average win / loss | +$48 (+1.18R) / -$40 (-1.04R) |
| Largest win / loss | +$266 / -$368 |
| Average risk (stop distance) | $41 |
| Longest losing streak | 15 trades |
| Average hold | 26 minutes |
| Sharpe (trade / year) | -0.062 / -0.98 |
| Sortino (trade / year) | -0.088 / -1.38 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1109 |  -3100    |            -2.8  |       0.42 |
| looked at once the rules were fixed (validation) |      588 |  -2386.88 |            -4.06 |       0.42 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$5,487 vs worst-case fills (slippage doubled) -$9,412.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
