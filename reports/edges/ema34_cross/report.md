# 5m EMA 34 cross

**Rejected** · MES futures · 4,489 trades, 1 contract · backtest

A 5m close crosses the EMA 34 while it slopes the same way. Stop 1.5 ATR, target 2R, 60-minute hold.

**Why it is rejected**
- discovery expectancy -0.86 pts is not positive
- validation expectancy -1.17 pts is not positive
- validation 99.8% range of expectancy starts at -2.15 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$21,611 | 37.4% (breakeven 42.9%) | -$22,311 | 0.79 | -$4.81 (-0.18R); 95% range -$6.44 to -$3.22 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      442 |    33.7 |   -2112.5 |       2472.5 |       -60   |
| 2020   |      672 |    39.3 |   -1161.2 |       2085   |      -216.2 |
| 2021   |      653 |    38.1 |   -3062.5 |       3557.5 |       -97.5 |
| 2022   |      642 |    39.4 |   -2337.5 |       3826.2 |      -136.2 |
| 2023   |      629 |    36.7 |   -4437.5 |       4483.8 |      -121.2 |
| 2024   |      701 |    36.9 |   -3911.2 |       4006.2 |       -95   |
| 2025   |      604 |    37.3 |   -2171.2 |       4078.8 |      -487.5 |
| 2026   |      146 |    32.2 |   -2417.5 |       2921.2 |      -116.2 |
| Total  |     4489 |    37.4 |  -21611.2 |      22311.2 |      -487.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 4,489 over 83 months (54.1 a month) |
| Win rate vs breakeven | 37.36% vs 42.92% |
| Average win / loss | +$49 (+1.18R) / -$37 (-0.99R) |
| Largest win / loss | +$375 / -$488 |
| Average risk (stop distance) | $40 |
| Longest losing streak | 19 trades |
| Average hold | 35 minutes |
| Sharpe (trade / year) | -0.089 / -2.27 |
| Sortino (trade / year) | -0.135 / -3.44 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     3038 |  -13111.2 |            -4.32 |       0.38 |
| looked at once the rules were fixed (validation) |     1451 |   -8500   |            -5.86 |       0.37 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$21,611 vs worst-case fills (slippage doubled) -$31,406.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
