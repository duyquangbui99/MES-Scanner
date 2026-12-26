# One-hour breakout

**Rejected** · MES futures · 8,768 trades, 1 contract · backtest

Close beyond the previous 12 bars' high or low, with the 15m EMA slope. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -0.92 pts is not positive
- validation expectancy -0.85 pts is not positive
- validation 99.8% range of expectancy starts at -1.54 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$39,366 | 41.6% (breakeven 47.1%) | -$39,760 | 0.80 | -$4.49 (-0.13R); 95% range -$5.68 to -$3.41 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      737 |    36.4 |   -3353.8 |       3442.5 |       -65   |
| 2020   |     1333 |    39.4 |   -7359.4 |       7736.2 |      -166.2 |
| 2021   |     1262 |    40.8 |   -6324.4 |       6865.6 |      -106.2 |
| 2022   |     1366 |    43.4 |   -6685   |       6808.8 |      -158.8 |
| 2023   |     1225 |    43.8 |   -3587.5 |       3679.4 |      -126.2 |
| 2024   |     1291 |    42.4 |   -4087.5 |       4621.2 |      -136.2 |
| 2025   |     1284 |    43   |   -6265   |       7162.5 |      -387.5 |
| 2026   |      270 |    41.5 |   -1703.1 |       2204.4 |      -121.2 |
| Total  |     8768 |    41.6 |  -39365.6 |      39760   |      -387.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 8,768 over 83 months (105.6 a month) |
| Win rate vs breakeven | 41.63% vs 47.08% |
| Average win / loss | +$44 (+1.05R) / -$39 (-0.98R) |
| Largest win / loss | +$290 / -$388 |
| Average risk (stop distance) | $41 |
| Longest losing streak | 16 trades |
| Average hold | 33 minutes |
| Sharpe (trade / year) | -0.089 / -3.19 |
| Sortino (trade / year) | -0.125 / -4.48 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     5923 |  -27310   |            -4.61 |       0.41 |
| looked at once the rules were fixed (validation) |     2845 |  -12055.6 |            -4.24 |       0.43 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$39,366 vs worst-case fills (slippage doubled) -$60,075.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
