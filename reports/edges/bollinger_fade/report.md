# Bollinger band fade

**Rejected** · MES futures · 6,696 trades, 1 contract · backtest

First 5m close outside the 20-bar 2-sigma band, faded to the mean. Stop 1.5 ATR, target 1R.

**Why it is rejected**
- discovery expectancy -1.17 pts is not positive
- validation expectancy -1.19 pts is not positive
- validation 99.8% range of expectancy starts at -1.83 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$39,519 | 44.4% (breakeven 52.5%) | -$39,701 | 0.72 | -$5.90 (-0.19R); 95% range -$6.96 to -$4.85 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      668 |    43.1 |   -3225   |       3237.5 |       -63.8 |
| 2020   |     1046 |    47   |   -4301.2 |       4348.8 |      -171.2 |
| 2021   |      964 |    41.6 |   -6200   |       6265   |       -95   |
| 2022   |     1008 |    44.7 |   -8155   |       8436.2 |      -155   |
| 2023   |      941 |    42.3 |   -5281.2 |       5322.5 |       -90   |
| 2024   |      955 |    44.6 |   -5072.5 |       5310   |      -171.2 |
| 2025   |      898 |    46.5 |   -6151.2 |       6335   |      -367.5 |
| 2026   |      216 |    45.8 |   -1132.5 |       1655   |      -111.2 |
| Total  |     6696 |    44.4 |  -39518.8 |      39701.2 |      -367.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 6,696 over 83 months (80.7 a month) |
| Win rate vs breakeven | 44.40% vs 52.53% |
| Average win / loss | +$34 (+0.86R) / -$38 (-1.03R) |
| Largest win / loss | +$246 / -$368 |
| Average risk (stop distance) | $39 |
| Longest losing streak | 13 trades |
| Average hold | 23 minutes |
| Sharpe (trade / year) | -0.136 / -4.25 |
| Sortino (trade / year) | -0.175 / -5.46 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4627 |  -27162.5 |            -5.87 |       0.44 |
| looked at once the rules were fixed (validation) |     2069 |  -12356.2 |            -5.97 |       0.46 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$39,519 vs worst-case fills (slippage doubled) -$53,146.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
