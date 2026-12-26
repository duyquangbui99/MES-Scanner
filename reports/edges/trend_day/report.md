# Trend-day join at 10:00

**Rejected** · MES futures · 767 trades, 1 contract · backtest

15m: at 10:00 CT price is beyond the opening range and on the same side of VWAP and the previous close. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -0.47 pts is not positive
- validation expectancy -1.15 pts is not positive
- validation 99.8% range of expectancy starts at -4.80 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$2,716 | 37.2% (breakeven 39.4%) | -$3,178 | 0.91 | -$3.54 (-0.04R); 95% range -$10.14 to +$3.01 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |       58 |    31   |    -415   |        415   |       -57.5 |
| 2020   |       94 |    41.5 |     -63.8 |        592.5 |      -191.2 |
| 2021   |      109 |    33.9 |   -1026.2 |       1333.8 |      -118.8 |
| 2022   |      118 |    37.3 |     393.8 |       1535   |      -157.5 |
| 2023   |      116 |    37.1 |     -47.5 |        800   |      -126.2 |
| 2024   |      128 |    43   |     648.8 |        892.5 |      -146.2 |
| 2025   |      116 |    37.1 |   -1302.5 |       2201.2 |      -643.8 |
| 2026   |       28 |    21.4 |    -903.8 |       1230   |      -231.2 |
| Total  |      767 |    37.2 |   -2716.2 |       3177.5 |      -643.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 767 over 83 months (9.2 a month) |
| Win rate vs breakeven | 37.16% vs 39.38% |
| Average win / loss | +$97 (+1.61R) / -$63 (-1.01R) |
| Largest win / loss | +$475 / -$644 |
| Average risk (stop distance) | $61 |
| Longest losing streak | 13 trades |
| Average hold | 129 minutes |
| Sharpe (trade / year) | -0.038 / -0.40 |
| Sortino (trade / year) | -0.058 / -0.61 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      495 |  -1158.75 |            -2.34 |       0.37 |
| looked at once the rules were fixed (validation) |      272 |  -1557.5  |            -5.73 |       0.38 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$2,716 vs worst-case fills (slippage doubled) -$4,411.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
