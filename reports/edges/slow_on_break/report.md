# Overnight-range break

**Rejected** · MES futures · 1,576 trades, 1 contract · backtest

15m: first RTH close beyond the overnight high or low, in that direction. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- validation expectancy -1.61 pts is not positive
- validation 99.8% range of expectancy starts at -4.11 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$3,425 | 37.4% (breakeven 38.8%) | -$6,250 | 0.94 | -$2.17 (-0.04R); 95% range -$6.36 to +$1.93 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      130 |    36.9 |    -142.5 |        610   |       -63.8 |
| 2020   |      178 |    39.9 |    -425   |       1072.5 |      -265   |
| 2021   |      233 |    42.5 |     908.8 |        776.2 |      -127.5 |
| 2022   |      240 |    42.1 |    1748.8 |       1065   |      -173.8 |
| 2023   |      248 |    34.7 |   -1123.8 |       1698.8 |      -113.8 |
| 2024   |      255 |    34.5 |    -562.5 |       1143.8 |      -143.8 |
| 2025   |      240 |    34.6 |   -2293.8 |       2953.8 |      -497.5 |
| 2026   |       52 |    25   |   -1535   |       1742.5 |      -155   |
| Total  |     1576 |    37.4 |   -3425   |       6250   |      -497.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,576 over 83 months (19.0 a month) |
| Win rate vs breakeven | 37.37% vs 38.82% |
| Average win / loss | +$92 (+1.66R) / -$58 (-1.05R) |
| Largest win / loss | +$638 / -$498 |
| Average risk (stop distance) | $57 |
| Longest losing streak | 10 trades |
| Average hold | 93 minutes |
| Sharpe (trade / year) | -0.025 / -0.38 |
| Sortino (trade / year) | -0.041 / -0.61 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1029 |    966.25 |             0.94 |       0.39 |
| looked at once the rules were fixed (validation) |      547 |  -4391.25 |            -8.03 |       0.34 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$3,425 vs worst-case fills (slippage doubled) -$6,231.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
