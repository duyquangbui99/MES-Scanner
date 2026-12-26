# EMA 9/21 cross

**Rejected** · MES futures · 5,155 trades, 1 contract · backtest

5m EMA 9 crosses EMA 21, in the direction of the cross. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -1.04 pts is not positive
- validation expectancy -0.88 pts is not positive
- validation 99.8% range of expectancy starts at -1.66 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$25,546 | 40.1% (breakeven 46.1%) | -$26,032 | 0.78 | -$4.96 (-0.17R); 95% range -$6.29 to -$3.68 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      512 |    34.4 |   -3256.2 |       3433.8 |       -61.2 |
| 2020   |      784 |    41.6 |   -3503.8 |       3661.9 |      -183.8 |
| 2021   |      748 |    39.2 |   -3456.2 |       3768.1 |       -91.2 |
| 2022   |      773 |    40.9 |   -4875.6 |       5535   |      -158.8 |
| 2023   |      734 |    40.1 |   -3381.9 |       3498.1 |       -95   |
| 2024   |      733 |    40.9 |   -2873.8 |       3658.8 |       -96.2 |
| 2025   |      709 |    41.7 |   -2535.6 |       3098.8 |      -467.5 |
| 2026   |      162 |    39.5 |   -1662.5 |       2149.4 |      -107.5 |
| Total  |     5155 |    40.1 |  -25545.6 |      26032.5 |      -467.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 5,155 over 83 months (62.1 a month) |
| Win rate vs breakeven | 40.06% vs 46.05% |
| Average win / loss | +$45 (+1.06R) / -$38 (-0.99R) |
| Largest win / loss | +$382 / -$468 |
| Average risk (stop distance) | $41 |
| Longest losing streak | 19 trades |
| Average hold | 33 minutes |
| Sharpe (trade / year) | -0.098 / -2.67 |
| Sortino (trade / year) | -0.138 / -3.78 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     3551 | -18473.8  |            -5.2  |       0.4  |
| looked at once the rules were fixed (validation) |     1604 |  -7071.88 |            -4.41 |       0.41 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$25,546 vs worst-case fills (slippage doubled) -$36,942.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
