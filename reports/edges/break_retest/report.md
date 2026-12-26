# Break and retest

**Rejected** · MES futures · 2,359 trades, 1 contract · backtest

A close beyond the previous-day, overnight or opening-range high/low, then a retest within 12 bars that holds. Stop 1.5 ATR, target 2R, 60-minute hold.

**Why it is rejected**
- discovery expectancy -1.01 pts is not positive
- validation expectancy -0.85 pts is not positive
- validation 99.8% range of expectancy starts at -2.54 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$11,230 | 38.3% (breakeven 43.5%) | -$11,382 | 0.81 | -$4.76 (-0.16R); 95% range -$7.13 to -$2.01 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      212 |    32.1 |   -1293.8 |       1407.5 |       -51.2 |
| 2020   |      308 |    39.9 |   -1080   |       1167.5 |      -198.8 |
| 2021   |      350 |    36   |   -1526.2 |       1705   |       -93.8 |
| 2022   |      311 |    41.2 |   -2277.5 |       2961.2 |      -118.8 |
| 2023   |      369 |    38.5 |   -1632.5 |       2162.5 |      -106.2 |
| 2024   |      379 |    37.5 |   -1127.5 |       1681.2 |       -92.5 |
| 2025   |      346 |    39.3 |   -2251.2 |       2360   |      -286.2 |
| 2026   |       84 |    45.2 |     -41.2 |        842.5 |      -122.5 |
| Total  |     2359 |    38.3 |  -11230   |      11382.5 |      -286.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 2,359 over 83 months (28.4 a month) |
| Win rate vs breakeven | 38.28% vs 43.47% |
| Average win / loss | +$52 (+1.19R) / -$40 (-1.00R) |
| Largest win / loss | +$365 / -$286 |
| Average risk (stop distance) | $42 |
| Longest losing streak | 16 trades |
| Average hold | 34 minutes |
| Sharpe (trade / year) | -0.085 / -1.57 |
| Sortino (trade / year) | -0.127 / -2.36 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1550 |     -7810 |            -5.04 |       0.38 |
| looked at once the rules were fixed (validation) |      809 |     -3420 |            -4.23 |       0.39 |
| never seen (holdout)                             |        0 |         0 |           nan    |     nan    |

Normal fills -$11,230 vs worst-case fills (slippage doubled) -$16,405.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
