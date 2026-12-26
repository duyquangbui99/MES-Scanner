# Opening-range breakout

**Rejected** · MES futures · 2,235 trades, 1 contract · backtest

First 5m close beyond the 8:30-9:00 CT range, in its direction. Stop 1.5 ATR, target 1R.

**Why it is rejected**
- discovery expectancy -0.84 pts is not positive
- validation expectancy -0.67 pts is not positive
- validation 99.8% range of expectancy starts at -1.77 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$8,756 | 46.4% (breakeven 51.2%) | -$8,871 | 0.83 | -$3.92 (-0.15R); 95% range -$5.91 to -$1.98 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      203 |    38.9 |   -1348.8 |       1348.8 |       -58.8 |
| 2020   |      328 |    40.9 |   -2273.8 |       2367.5 |      -160   |
| 2021   |      316 |    46.8 |    -940   |       1230   |       -82.5 |
| 2022   |      329 |    50.8 |    -652.5 |       1191.2 |      -158.8 |
| 2023   |      324 |    48.8 |   -1073.8 |       1383.8 |      -120   |
| 2024   |      343 |    46.9 |   -1263.8 |       1623.8 |      -187.5 |
| 2025   |      324 |    48.1 |    -963.8 |       1558.8 |      -226.2 |
| 2026   |       68 |    51.5 |    -240   |        540   |      -120   |
| Total  |     2235 |    46.4 |   -8756.2 |       8871.2 |      -226.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 2,235 over 83 months (26.9 a month) |
| Win rate vs breakeven | 46.44% vs 51.24% |
| Average win / loss | +$40 (+0.86R) / -$42 (-1.02R) |
| Largest win / loss | +$361 / -$226 |
| Average risk (stop distance) | $44 |
| Longest losing streak | 12 trades |
| Average hold | 25 minutes |
| Sharpe (trade / year) | -0.081 / -1.46 |
| Sortino (trade / year) | -0.108 / -1.95 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1500 |  -6288.75 |            -4.19 |       0.46 |
| looked at once the rules were fixed (validation) |      735 |  -2467.5  |            -3.36 |       0.48 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$8,756 vs worst-case fills (slippage doubled) -$13,625.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
