# EMA 9/21 cross

**Rejected** · MES futures · 1,904 trades, 1 contract · backtest

15m EMA 9 crosses EMA 21, in the direction of the cross. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -1.11 pts is not positive
- validation expectancy -0.08 pts is not positive
- validation 99.8% range of expectancy starts at -2.27 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$7,319 | 37.6% (breakeven 40.2%) | -$8,892 | 0.90 | -$3.84 (-0.07R); 95% range -$8.01 to +$0.26 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      169 |    44.4 |     130   |        530   |       -85   |
| 2020   |      286 |    33.6 |   -3690   |       3761.2 |      -265   |
| 2021   |      246 |    39.4 |    -270   |       1257.5 |      -123.8 |
| 2022   |      286 |    36.4 |   -1432.5 |       3443.8 |      -176.2 |
| 2023   |      282 |    34.4 |   -1791.2 |       2058.8 |      -171.2 |
| 2024   |      308 |    40.6 |     570   |        901.2 |      -121.2 |
| 2025   |      277 |    38.6 |     411.2 |       2085   |      -342.5 |
| 2026   |       50 |    30   |   -1246.2 |       1346.2 |      -193.8 |
| Total  |     1904 |    37.6 |   -7318.8 |       8892.5 |      -342.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,904 over 83 months (22.9 a month) |
| Win rate vs breakeven | 37.61% vs 40.20% |
| Average win / loss | +$89 (+1.49R) / -$60 (-1.02R) |
| Largest win / loss | +$778 / -$342 |
| Average risk (stop distance) | $60 |
| Longest losing streak | 14 trades |
| Average hold | 98 minutes |
| Sharpe (trade / year) | -0.043 / -0.72 |
| Sortino (trade / year) | -0.070 / -1.16 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1269 |  -7053.75 |            -5.56 |       0.37 |
| looked at once the rules were fixed (validation) |      635 |   -265    |            -0.42 |       0.39 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$7,319 vs worst-case fills (slippage doubled) -$11,435.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
