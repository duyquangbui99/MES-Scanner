# EMA 9/21 cross

**Rejected** · MES futures · 5,181 trades, 1 contract · backtest

5m EMA 9 crosses EMA 21, in the direction of the cross. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -1.05 pts is not positive
- validation expectancy -0.88 pts is not positive
- validation 99.8% range of expectancy starts at -1.72 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$25,760 | 40.0% (breakeven 46.0%) | -$26,247 | 0.78 | -$4.97 (-0.17R); 95% range -$6.27 to -$3.68 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      517 |    34.2 |   -3277.5 |       3455   |       -61.2 |
| 2020   |      787 |    41.6 |   -3493.8 |       3679.4 |      -183.8 |
| 2021   |      751 |    39   |   -3605   |       3768.1 |       -91.2 |
| 2022   |      775 |    40.8 |   -4879.4 |       5538.8 |      -158.8 |
| 2023   |      739 |    39.9 |   -3418.1 |       3534.4 |       -95   |
| 2024   |      736 |    40.8 |   -2898.8 |       3670   |       -96.2 |
| 2025   |      713 |    41.8 |   -2520   |       3131.2 |      -467.5 |
| 2026   |      163 |    39.3 |   -1667.5 |       2154.4 |      -107.5 |
| Total  |     5181 |    40   |  -25760   |      26246.9 |      -467.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 5,181 over 83 months (62.4 a month) |
| Win rate vs breakeven | 39.95% vs 45.99% |
| Average win / loss | +$45 (+1.06R) / -$38 (-0.99R) |
| Largest win / loss | +$382 / -$468 |
| Average risk (stop distance) | $40 |
| Longest losing streak | 19 trades |
| Average hold | 33 minutes |
| Sharpe (trade / year) | -0.098 / -2.69 |
| Sortino (trade / year) | -0.139 / -3.81 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     3569 | -18673.8  |            -5.23 |       0.39 |
| looked at once the rules were fixed (validation) |     1612 |  -7086.25 |            -4.4  |       0.41 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$25,760 vs worst-case fills (slippage doubled) -$37,201.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
