# First-hour momentum

**Rejected** · MES futures · 1,218 trades, 1 contract · backtest

At 10:00 CT, if price is 1 ATR(15m) or more from the day's open, trade that way. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -0.35 pts is not positive
- validation expectancy -0.94 pts is not positive
- validation 99.8% range of expectancy starts at -4.22 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$3,349 | 36.3% (breakeven 38.0%) | -$4,042 | 0.93 | -$2.75 (-0.05R); 95% range -$7.67 to +$2.53 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      116 |    32.8 |    -813.8 |        906.2 |       -82.5 |
| 2020   |      160 |    37.5 |    -626.2 |       1011.2 |      -260   |
| 2021   |      179 |    33   |   -1807.5 |       2023.8 |      -120   |
| 2022   |      172 |    39   |    1433.8 |       1480   |      -160   |
| 2023   |      179 |    39.1 |     402.5 |        775   |      -126.2 |
| 2024   |      189 |    39.2 |     168.8 |       1590   |      -146.2 |
| 2025   |      181 |    33.7 |   -1353.8 |       2171.2 |      -643.8 |
| 2026   |       42 |    31   |    -752.5 |        968.8 |      -231.2 |
| Total  |     1218 |    36.3 |   -3348.8 |       4042.5 |      -643.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,218 over 83 months (14.7 a month) |
| Win rate vs breakeven | 36.29% vs 38.02% |
| Average win / loss | +$98 (+1.64R) / -$60 (-1.02R) |
| Largest win / loss | +$475 / -$644 |
| Average risk (stop distance) | $60 |
| Longest losing streak | 11 trades |
| Average hold | 128 minutes |
| Sharpe (trade / year) | -0.030 / -0.40 |
| Sortino (trade / year) | -0.048 / -0.64 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      806 |  -1411.25 |            -1.75 |       0.36 |
| looked at once the rules were fixed (validation) |      412 |  -1937.5  |            -4.7  |       0.36 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$3,349 vs worst-case fills (slippage doubled) -$5,601.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
