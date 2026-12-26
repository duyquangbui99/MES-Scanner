# NR7 break

**Rejected** · MES futures · 12,309 trades, 1 contract · backtest

Previous bar the narrowest of 7; this bar closes beyond its high or low. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -1.07 pts is not positive
- validation expectancy -1.24 pts is not positive
- validation 99.8% range of expectancy starts at -2.00 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$69,000 | 39.7% (breakeven 46.9%) | -$69,188 | 0.74 | -$5.61 (-0.19R); 95% range -$6.51 to -$4.66 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |     1370 |    33.3 |   -8191.2 |       8248.8 |       -61.2 |
| 2020   |     1816 |    38.6 |  -10666.2 |      10858.1 |      -221.2 |
| 2021   |     1904 |    38.6 |  -11175   |      11483.1 |      -103.8 |
| 2022   |     1691 |    42.1 |   -8626.9 |       9375   |      -136.2 |
| 2023   |     1703 |    42   |   -6681.2 |       7501.9 |      -122.5 |
| 2024   |     1696 |    39.3 |  -10728.1 |      11803.8 |      -187.5 |
| 2025   |     1724 |    44   |   -5801.9 |       6630.6 |      -486.2 |
| 2026   |      405 |    34.3 |   -7129.4 |       7259.4 |      -126.2 |
| Total  |    12309 |    39.7 |  -69000   |      69187.5 |      -486.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 12,309 over 83 months (148.3 a month) |
| Win rate vs breakeven | 39.66% vs 46.89% |
| Average win / loss | +$41 (+0.99R) / -$36 (-0.96R) |
| Largest win / loss | +$284 / -$486 |
| Average risk (stop distance) | $40 |
| Longest losing streak | 20 trades |
| Average hold | 37 minutes |
| Sharpe (trade / year) | -0.116 / -4.90 |
| Sortino (trade / year) | -0.160 / -6.79 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     8484 |  -45340.6 |            -5.34 |       0.39 |
| looked at once the rules were fixed (validation) |     3825 |  -23659.4 |            -6.19 |       0.41 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$69,000 vs worst-case fills (slippage doubled) -$96,768.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
