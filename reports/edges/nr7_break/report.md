# NR7 break

**Rejected** · MES futures · 12,232 trades, 1 contract · backtest

Previous bar the narrowest of 7; this bar closes beyond its high or low. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -1.06 pts is not positive
- validation expectancy -1.23 pts is not positive
- validation 99.8% range of expectancy starts at -1.96 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$68,083 | 39.8% (breakeven 47.0%) | -$68,271 | 0.75 | -$5.57 (-0.18R); 95% range -$6.50 to -$4.62 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |     1366 |    33.3 |   -8164.4 |       8221.9 |       -61.2 |
| 2020   |     1805 |    38.8 |  -10538.8 |      10730.6 |      -221.2 |
| 2021   |     1891 |    38.7 |  -11036.2 |      11344.4 |      -103.8 |
| 2022   |     1681 |    42.4 |   -8419.4 |       9167.5 |      -136.2 |
| 2023   |     1693 |    42.2 |   -6548.8 |       7403.1 |      -122.5 |
| 2024   |     1684 |    39.4 |  -10643.1 |      11718.8 |      -187.5 |
| 2025   |     1712 |    44.2 |   -5618.1 |       6461.9 |      -486.2 |
| 2026   |      400 |    34.5 |   -7114.4 |       7244.4 |      -126.2 |
| Total  |    12232 |    39.8 |  -68083.1 |      68270.6 |      -486.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 12,232 over 83 months (147.4 a month) |
| Win rate vs breakeven | 39.82% vs 46.98% |
| Average win / loss | +$41 (+1.00R) / -$37 (-0.96R) |
| Largest win / loss | +$284 / -$486 |
| Average risk (stop distance) | $40 |
| Longest losing streak | 20 trades |
| Average hold | 37 minutes |
| Sharpe (trade / year) | -0.115 / -4.84 |
| Sortino (trade / year) | -0.159 / -6.70 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     8436 |  -44707.5 |            -5.3  |       0.39 |
| looked at once the rules were fixed (validation) |     3796 |  -23375.6 |            -6.16 |       0.41 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$68,083 vs worst-case fills (slippage doubled) -$95,688.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
