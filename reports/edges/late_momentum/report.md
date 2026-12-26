# Late-day momentum

**Rejected** · MES futures · 1,673 trades, 1 contract · backtest

At 13:30 CT trade in the direction of the first 30 minutes' move. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -0.83 pts is not positive
- validation expectancy -1.23 pts is not positive
- validation 99.8% range of expectancy starts at -2.59 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$8,022 | 39.9% (breakeven 46.2%) | -$8,476 | 0.77 | -$4.79 (-0.18R); 95% range -$6.99 to -$2.53 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      159 |    37.7 |    -763.1 |        800   |       -63.8 |
| 2020   |      240 |    41.2 |     206.2 |        968.8 |      -151.2 |
| 2021   |      245 |    31.8 |   -2107.5 |       2116.2 |       -77.5 |
| 2022   |      246 |    43.5 |   -1182.5 |       1558.1 |      -138.8 |
| 2023   |      244 |    42.2 |    -872.5 |       1114.4 |       -86.2 |
| 2024   |      244 |    43   |   -1293.8 |       1555   |       -90   |
| 2025   |      241 |    39.4 |   -1803.8 |       1975.6 |      -387.5 |
| 2026   |       54 |    38.9 |    -205   |        356.9 |       -88.8 |
| Total  |     1673 |    39.9 |   -8021.9 |       8476.2 |      -387.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,673 over 83 months (20.2 a month) |
| Win rate vs breakeven | 39.93% vs 46.25% |
| Average win / loss | +$41 (+1.03R) / -$35 (-0.99R) |
| Largest win / loss | +$295 / -$388 |
| Average risk (stop distance) | $38 |
| Longest losing streak | 15 trades |
| Average hold | 35 minutes |
| Sharpe (trade / year) | -0.101 / -1.58 |
| Sortino (trade / year) | -0.143 / -2.24 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1134 |  -4719.38 |            -4.16 |       0.39 |
| looked at once the rules were fixed (validation) |      539 |  -3302.5  |            -6.13 |       0.41 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$8,022 vs worst-case fills (slippage doubled) -$11,255.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
