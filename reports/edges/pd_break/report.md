# Previous-day high/low break

**Rejected** · MES futures · 1,539 trades, 1 contract · backtest

First 5m close beyond the previous day's RTH high or low, in that direction. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -1.00 pts is not positive
- validation expectancy -0.89 pts is not positive
- validation 99.8% range of expectancy starts at -2.46 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$7,410 | 39.2% (breakeven 44.9%) | -$8,276 | 0.79 | -$4.81 (-0.17R); 95% range -$7.09 to -$2.45 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      140 |    37.9 |    -496.2 |        639.4 |       -53.8 |
| 2020   |      218 |    35.8 |   -1849.4 |       2085.6 |      -133.8 |
| 2021   |      222 |    43.7 |     -21.2 |        668.1 |       -73.8 |
| 2022   |      225 |    39.1 |   -1827.5 |       2635   |      -107.5 |
| 2023   |      232 |    41.4 |    -976.9 |       1426.9 |      -101.2 |
| 2024   |      222 |    35.6 |   -1386.2 |       1606.9 |      -147.5 |
| 2025   |      227 |    37.4 |   -1505.6 |       1981.2 |      -165   |
| 2026   |       53 |    50.9 |     653.1 |        357.5 |       -95   |
| Total  |     1539 |    39.2 |   -7410   |       8276.2 |      -165   |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,539 over 83 months (18.5 a month) |
| Win rate vs breakeven | 39.18% vs 44.89% |
| Average win / loss | +$46 (+1.24R) / -$38 (-1.08R) |
| Largest win / loss | +$284 / -$165 |
| Average risk (stop distance) | $37 |
| Longest losing streak | 16 trades |
| Average hold | 21 minutes |
| Sharpe (trade / year) | -0.098 / -1.47 |
| Sortino (trade / year) | -0.141 / -2.11 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1037 |  -5171.25 |            -4.99 |       0.4  |
| looked at once the rules were fixed (validation) |      502 |  -2238.75 |            -4.46 |       0.38 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$7,410 vs worst-case fills (slippage doubled) -$10,496.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
