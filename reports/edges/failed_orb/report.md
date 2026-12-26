# Failed opening-range break

**Rejected** · MES futures · 1,251 trades, 1 contract · backtest

A close outside the opening range that is back inside within two bars, faded. Stop 1.5 ATR, target 1R.

**Why it is rejected**
- discovery expectancy -1.44 pts is not positive
- validation expectancy -1.65 pts is not positive
- validation 99.8% range of expectancy starts at -3.47 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$9,452 | 43.2% (breakeven 52.2%) | -$9,455 | 0.69 | -$7.56 (-0.20R); 95% range -$10.16 to -$4.71 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      114 |    43.9 |    -496.2 |        603.8 |       -55   |
| 2020   |      164 |    42.1 |   -1006.2 |       1220   |      -152.5 |
| 2021   |      161 |    43.5 |    -943.8 |       1073.8 |       -78.8 |
| 2022   |      204 |    40.2 |   -2860   |       3053.8 |      -170   |
| 2023   |      183 |    45.4 |    -641.2 |       1002.5 |       -81.2 |
| 2024   |      212 |    38.7 |   -2490   |       2580   |       -96.2 |
| 2025   |      170 |    50.6 |    -367.5 |       1330   |      -478.8 |
| 2026   |       43 |    41.9 |    -647.5 |       1086.2 |      -110   |
| Total  |     1251 |    43.2 |   -9452.5 |       9455   |      -478.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,251 over 83 months (15.1 a month) |
| Win rate vs breakeven | 43.17% vs 52.22% |
| Average win / loss | +$40 (+0.85R) / -$44 (-0.99R) |
| Largest win / loss | +$228 / -$479 |
| Average risk (stop distance) | $45 |
| Longest losing streak | 9 trades |
| Average hold | 28 minutes |
| Sharpe (trade / year) | -0.150 / -2.02 |
| Sortino (trade / year) | -0.188 / -2.54 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      826 |   -5947.5 |            -7.2  |       0.43 |
| looked at once the rules were fixed (validation) |      425 |   -3505   |            -8.25 |       0.44 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$9,452 vs worst-case fills (slippage doubled) -$11,879.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
