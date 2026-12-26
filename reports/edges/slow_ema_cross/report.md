# EMA 9/21 cross

**Rejected** · MES futures · 1,913 trades, 1 contract · backtest

15m EMA 9 crosses EMA 21, in the direction of the cross. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -1.12 pts is not positive
- validation expectancy -0.10 pts is not positive
- validation 99.8% range of expectancy starts at -2.16 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$7,431 | 37.5% (breakeven 40.1%) | -$8,981 | 0.90 | -$3.88 (-0.08R); 95% range -$8.08 to +$0.05 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      169 |    44.4 |     130   |        530   |       -85   |
| 2020   |      288 |    33.3 |   -3740   |       3811.2 |      -265   |
| 2021   |      246 |    39.4 |    -270   |       1257.5 |      -123.8 |
| 2022   |      287 |    36.2 |   -1447.5 |       3458.8 |      -176.2 |
| 2023   |      283 |    34.3 |   -1795   |       2058.8 |      -171.2 |
| 2024   |      310 |    40.3 |     550   |        921.2 |      -121.2 |
| 2025   |      280 |    38.6 |     387.5 |       2085   |      -342.5 |
| 2026   |       50 |    30   |   -1246.2 |       1346.2 |      -193.8 |
| Total  |     1913 |    37.5 |   -7431.2 |       8981.2 |      -342.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,913 over 83 months (23.0 a month) |
| Win rate vs breakeven | 37.48% vs 40.11% |
| Average win / loss | +$89 (+1.49R) / -$59 (-1.02R) |
| Largest win / loss | +$778 / -$342 |
| Average risk (stop distance) | $60 |
| Longest losing streak | 14 trades |
| Average hold | 97 minutes |
| Sharpe (trade / year) | -0.044 / -0.73 |
| Sortino (trade / year) | -0.071 / -1.18 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1273 |  -7122.5  |            -5.6  |       0.37 |
| looked at once the rules were fixed (validation) |      640 |   -308.75 |            -0.48 |       0.39 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$7,431 vs worst-case fills (slippage doubled) -$11,568.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
