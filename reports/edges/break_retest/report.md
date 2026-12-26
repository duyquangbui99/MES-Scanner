# Break and retest

**Rejected** · MES futures · 2,366 trades, 1 contract · backtest

A close beyond the previous-day, overnight or opening-range high/low, then a retest within 12 bars that holds. Stop 1.5 ATR, target 2R, 60-minute hold.

**Why it is rejected**
- discovery expectancy -1.00 pts is not positive
- validation expectancy -0.84 pts is not positive
- validation 99.8% range of expectancy starts at -2.44 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$11,160 | 38.4% (breakeven 43.5%) | -$11,312 | 0.81 | -$4.72 (-0.16R); 95% range -$7.13 to -$2.18 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      214 |    32.2 |   -1293.8 |       1407.5 |       -51.2 |
| 2020   |      307 |    39.7 |   -1076.2 |       1208.8 |      -198.8 |
| 2021   |      349 |    36.4 |   -1408.8 |       1622.5 |       -93.8 |
| 2022   |      311 |    41.2 |   -2247.5 |       2931.2 |      -118.8 |
| 2023   |      373 |    38.3 |   -1722.5 |       2282.5 |      -106.2 |
| 2024   |      379 |    37.5 |   -1067.5 |       1671.2 |       -92.5 |
| 2025   |      349 |    39.8 |   -2302.5 |       2318.8 |      -286.2 |
| 2026   |       84 |    45.2 |     -41.2 |        842.5 |      -122.5 |
| Total  |     2366 |    38.4 |  -11160   |      11312.5 |      -286.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 2,366 over 83 months (28.5 a month) |
| Win rate vs breakeven | 38.38% vs 43.54% |
| Average win / loss | +$52 (+1.19R) / -$40 (-1.00R) |
| Largest win / loss | +$365 / -$286 |
| Average risk (stop distance) | $42 |
| Longest losing streak | 16 trades |
| Average hold | 34 minutes |
| Sharpe (trade / year) | -0.084 / -1.56 |
| Sortino (trade / year) | -0.126 / -2.34 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1554 |  -7748.75 |            -4.99 |       0.38 |
| looked at once the rules were fixed (validation) |      812 |  -3411.25 |            -4.2  |       0.39 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$11,160 vs worst-case fills (slippage doubled) -$16,431.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
