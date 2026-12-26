# Overnight-range break

**Rejected** · MES futures · 1,582 trades, 1 contract · backtest

15m: first RTH close beyond the overnight high or low, in that direction. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- validation expectancy -1.61 pts is not positive
- validation 99.8% range of expectancy starts at -4.11 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$3,438 | 37.4% (breakeven 38.9%) | -$6,250 | 0.94 | -$2.17 (-0.04R); 95% range -$6.54 to +$2.24 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      131 |    36.6 |    -163.8 |        631.2 |       -63.8 |
| 2020   |      180 |    40   |    -430   |       1072.5 |      -265   |
| 2021   |      234 |    42.7 |     915   |        776.2 |      -127.5 |
| 2022   |      241 |    42.3 |    1770   |       1065   |      -173.8 |
| 2023   |      249 |    34.5 |   -1137.5 |       1698.8 |      -113.8 |
| 2024   |      255 |    34.5 |    -562.5 |       1143.8 |      -143.8 |
| 2025   |      240 |    34.6 |   -2293.8 |       2953.8 |      -497.5 |
| 2026   |       52 |    25   |   -1535   |       1742.5 |      -155   |
| Total  |     1582 |    37.4 |   -3437.5 |       6250   |      -497.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,582 over 83 months (19.1 a month) |
| Win rate vs breakeven | 37.42% vs 38.87% |
| Average win / loss | +$91 (+1.65R) / -$58 (-1.05R) |
| Largest win / loss | +$638 / -$498 |
| Average risk (stop distance) | $57 |
| Longest losing streak | 10 trades |
| Average hold | 92 minutes |
| Sharpe (trade / year) | -0.025 / -0.38 |
| Sortino (trade / year) | -0.041 / -0.62 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1035 |    953.75 |             0.92 |       0.39 |
| looked at once the rules were fixed (validation) |      547 |  -4391.25 |            -8.03 |       0.34 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$3,438 vs worst-case fills (slippage doubled) -$6,258.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
