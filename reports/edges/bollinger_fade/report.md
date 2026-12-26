# Bollinger band fade

**Rejected** · MES futures · 6,661 trades, 1 contract · backtest

First 5m close outside the 20-bar 2-sigma band, faded to the mean. Stop 1.5 ATR, target 1R.

**Why it is rejected**
- discovery expectancy -1.18 pts is not positive
- validation expectancy -1.20 pts is not positive
- validation 99.8% range of expectancy starts at -1.91 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$39,496 | 44.4% (breakeven 52.6%) | -$39,679 | 0.72 | -$5.93 (-0.19R); 95% range -$6.98 to -$4.88 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      663 |    43.4 |   -3172.5 |       3185   |       -63.8 |
| 2020   |     1039 |    47.1 |   -4257.5 |       4321.2 |      -171.2 |
| 2021   |      958 |    41.5 |   -6237.5 |       6302.5 |       -95   |
| 2022   |     1005 |    44.6 |   -8195   |       8467.5 |      -155   |
| 2023   |      936 |    42.4 |   -5271.2 |       5312.5 |       -90   |
| 2024   |      949 |    44.7 |   -5008.8 |       5281.2 |      -171.2 |
| 2025   |      895 |    46.5 |   -6221.2 |       6405   |      -367.5 |
| 2026   |      216 |    45.8 |   -1132.5 |       1655   |      -111.2 |
| Total  |     6661 |    44.4 |  -39496.2 |      39678.8 |      -367.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 6,661 over 83 months (80.3 a month) |
| Win rate vs breakeven | 44.42% vs 52.57% |
| Average win / loss | +$35 (+0.86R) / -$38 (-1.03R) |
| Largest win / loss | +$246 / -$368 |
| Average risk (stop distance) | $39 |
| Longest losing streak | 13 trades |
| Average hold | 24 minutes |
| Sharpe (trade / year) | -0.137 / -4.25 |
| Sortino (trade / year) | -0.175 / -5.46 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4601 |  -27133.8 |             -5.9 |       0.44 |
| looked at once the rules were fixed (validation) |     2060 |  -12362.5 |             -6   |       0.46 |
| never seen (holdout)                             |        0 |       0   |            nan   |     nan    |

Normal fills -$39,496 vs worst-case fills (slippage doubled) -$53,051.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
