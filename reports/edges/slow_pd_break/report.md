# Previous-day high/low break

**Rejected** · MES futures · 1,450 trades, 1 contract · backtest

15m: first RTH close beyond the previous day's RTH high or low, in that direction. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -0.34 pts is not positive
- validation expectancy -1.74 pts is not positive
- validation 99.8% range of expectancy starts at -4.22 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$5,789 | 35.3% (breakeven 38.0%) | -$6,101 | 0.89 | -$3.99 (-0.09R); 95% range -$8.42 to +$0.42 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      133 |    31.6 |    -667.5 |        867.5 |       -75   |
| 2020   |      207 |    35.3 |   -1516.2 |       2102.5 |      -242.5 |
| 2021   |      207 |    41.1 |     693.8 |        743.8 |      -110   |
| 2022   |      214 |    39.3 |     721.2 |       1097.5 |      -155   |
| 2023   |      216 |    35.2 |    -897.5 |       2013.8 |      -140   |
| 2024   |      210 |    32.4 |   -1427.5 |       1556.2 |      -228.8 |
| 2025   |      211 |    33.6 |    -861.2 |       2572.5 |      -342.5 |
| 2026   |       52 |    25   |   -1833.8 |       2031.2 |      -142.5 |
| Total  |     1450 |    35.3 |   -5788.8 |       6101.2 |      -342.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,450 over 83 months (17.5 a month) |
| Win rate vs breakeven | 35.31% vs 38.03% |
| Average win / loss | +$91 (+1.70R) / -$56 (-1.06R) |
| Largest win / loss | +$869 / -$342 |
| Average risk (stop distance) | $55 |
| Longest losing streak | 14 trades |
| Average hold | 80 minutes |
| Sharpe (trade / year) | -0.047 / -0.69 |
| Sortino (trade / year) | -0.077 / -1.12 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      977 |  -1666.25 |            -1.71 |       0.37 |
| looked at once the rules were fixed (validation) |      473 |  -4122.5  |            -8.72 |       0.32 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$5,789 vs worst-case fills (slippage doubled) -$9,156.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
