# 5m EMA 34 cross

**Rejected** · MES futures · 4,459 trades, 1 contract · backtest

A 5m close crosses the EMA 34 while it slopes the same way. Stop 1.5 ATR, target 2R, 60-minute hold.

**Why it is rejected**
- discovery expectancy -0.86 pts is not positive
- validation expectancy -1.17 pts is not positive
- validation 99.8% range of expectancy starts at -2.16 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$21,398 | 37.5% (breakeven 43.0%) | -$22,098 | 0.79 | -$4.80 (-0.17R); 95% range -$6.38 to -$3.23 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      441 |    33.8 |   -2105   |       2465   |       -60   |
| 2020   |      668 |    39.5 |   -1145   |       2085   |      -216.2 |
| 2021   |      650 |    38   |   -3066.2 |       3547.5 |       -97.5 |
| 2022   |      634 |    39.7 |   -2257.5 |       3746.2 |      -136.2 |
| 2023   |      621 |    37.2 |   -4352.5 |       4398.8 |      -121.2 |
| 2024   |      700 |    37   |   -3900   |       3995   |       -95   |
| 2025   |      599 |    37.2 |   -2153.8 |       4067.5 |      -487.5 |
| 2026   |      146 |    32.2 |   -2417.5 |       2921.2 |      -116.2 |
| Total  |     4459 |    37.5 |  -21397.5 |      22097.5 |      -487.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 4,459 over 83 months (53.7 a month) |
| Win rate vs breakeven | 37.50% vs 43.02% |
| Average win / loss | +$50 (+1.18R) / -$37 (-0.99R) |
| Largest win / loss | +$375 / -$488 |
| Average risk (stop distance) | $40 |
| Longest losing streak | 19 trades |
| Average hold | 36 minutes |
| Sharpe (trade / year) | -0.088 / -2.25 |
| Sortino (trade / year) | -0.134 / -3.41 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     3014 | -12926.2  |            -4.29 |       0.38 |
| looked at once the rules were fixed (validation) |     1445 |  -8471.25 |            -5.86 |       0.37 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$21,398 vs worst-case fills (slippage doubled) -$31,135.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
