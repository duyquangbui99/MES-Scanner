# Failed opening-range break

**Rejected** · MES futures · 1,731 trades, 1 contract · backtest

A close outside the opening range that is back inside within two bars, faded. Stop 1.5 ATR, target 1R.

**Why it is rejected**
- discovery expectancy -1.16 pts is not positive
- validation expectancy -1.80 pts is not positive
- validation 99.8% range of expectancy starts at -3.27 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$11,856 | 44.3% (breakeven 52.6%) | -$11,856 | 0.72 | -$6.85 (-0.18R); 95% range -$9.25 to -$4.60 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      160 |    41.9 |    -846.2 |        953.8 |       -55   |
| 2020   |      259 |    47.9 |    -932.5 |       1108.8 |      -155   |
| 2021   |      234 |    44.4 |   -1367.5 |       1495   |      -103.8 |
| 2022   |      258 |    42.6 |   -2627.5 |       2830   |      -170   |
| 2023   |      251 |    47   |    -948.8 |       1403.8 |      -122.5 |
| 2024   |      267 |    37.8 |   -3270   |       3405   |       -97.5 |
| 2025   |      245 |    49.4 |    -788.8 |       1387.5 |      -478.8 |
| 2026   |       57 |    38.6 |   -1075   |       1200   |      -123.8 |
| Total  |     1731 |    44.3 |  -11856.2 |      11856.2 |      -478.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,731 over 83 months (20.9 a month) |
| Win rate vs breakeven | 44.31% vs 52.61% |
| Average win / loss | +$39 (+0.85R) / -$43 (-0.99R) |
| Largest win / loss | +$228 / -$479 |
| Average risk (stop distance) | $45 |
| Longest losing streak | 11 trades |
| Average hold | 28 minutes |
| Sharpe (trade / year) | -0.138 / -2.18 |
| Sortino (trade / year) | -0.174 / -2.77 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1162 |  -6722.5  |            -5.79 |       0.45 |
| looked at once the rules were fixed (validation) |      569 |  -5133.75 |            -9.02 |       0.43 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$11,856 vs worst-case fills (slippage doubled) -$15,284.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
