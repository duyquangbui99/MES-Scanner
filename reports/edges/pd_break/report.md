# Previous-day high/low break

**Rejected** · MES futures · 1,547 trades, 1 contract · backtest

First 5m close beyond the previous day's RTH high or low, in that direction. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -0.89 pts is not positive
- validation expectancy -0.90 pts is not positive
- validation 99.8% range of expectancy starts at -2.50 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$6,911 | 39.5% (breakeven 44.8%) | -$7,836 | 0.80 | -$4.47 (-0.16R); 95% range -$6.72 to -$2.04 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      141 |    37.6 |    -496.2 |        644.4 |       -53.8 |
| 2020   |      220 |    36.4 |   -1810.6 |       2011.2 |      -133.8 |
| 2021   |      220 |    45   |     141.2 |        641.9 |       -73.8 |
| 2022   |      227 |    40.1 |   -1531.2 |       2305   |      -107.5 |
| 2023   |      237 |    41.4 |    -949.4 |       1358.1 |      -101.2 |
| 2024   |      221 |    35.7 |   -1311.9 |       1526.2 |      -147.5 |
| 2025   |      227 |    36.6 |   -1694.4 |       2059.4 |      -165   |
| 2026   |       54 |    51.9 |     741.9 |        373.8 |      -107.5 |
| Total  |     1547 |    39.5 |   -6910.6 |       7835.6 |      -165   |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,547 over 83 months (18.6 a month) |
| Win rate vs breakeven | 39.50% vs 44.79% |
| Average win / loss | +$47 (+1.24R) / -$38 (-1.08R) |
| Largest win / loss | +$284 / -$165 |
| Average risk (stop distance) | $37 |
| Longest losing streak | 16 trades |
| Average hold | 21 minutes |
| Sharpe (trade / year) | -0.091 / -1.36 |
| Sortino (trade / year) | -0.131 / -1.97 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1045 |  -4646.25 |            -4.45 |       0.4  |
| looked at once the rules were fixed (validation) |      502 |  -2264.38 |            -4.51 |       0.38 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$6,911 vs worst-case fills (slippage doubled) -$10,100.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
