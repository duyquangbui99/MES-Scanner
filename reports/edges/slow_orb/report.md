# Opening-range breakout, held to close

**Rejected** · MES futures · 1,105 trades, 1 contract · backtest

15m: first close beyond the 8:30-9:00 CT range, in its direction. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- validation expectancy -0.73 pts is not positive
- validation 99.8% range of expectancy starts at -3.88 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| +$1,125 | 39.1% (breakeven 38.4%) | -$2,134 | 1.03 | +$1.02 (+0.00R); 95% range -$4.45 to +$6.32 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |       97 |    34   |    -363.8 |        480   |       -73.8 |
| 2020   |      143 |    37.8 |      10   |        816.2 |      -265   |
| 2021   |      162 |    44.4 |    1120   |        645   |      -127.5 |
| 2022   |      173 |    45.1 |    1662.5 |        948.8 |      -171.2 |
| 2023   |      158 |    39.2 |      47.5 |        910   |      -125   |
| 2024   |      173 |    35.8 |    -617.5 |        845   |      -140   |
| 2025   |      163 |    36.8 |    -133.8 |       1365   |      -497.5 |
| 2026   |       36 |    30.6 |    -600   |        681.2 |      -247.5 |
| Total  |     1105 |    39.1 |    1125   |       2133.8 |      -497.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,105 over 83 months (13.3 a month) |
| Win rate vs breakeven | 39.10% vs 38.44% |
| Average win / loss | +$95 (+1.62R) / -$59 (-1.03R) |
| Largest win / loss | +$645 / -$498 |
| Average risk (stop distance) | $60 |
| Longest losing streak | 11 trades |
| Average hold | 119 minutes |
| Sharpe (trade / year) | 0.011 / 0.14 |
| Sortino (trade / year) | 0.019 / 0.24 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      733 |   2476.25 |             3.38 |       0.41 |
| looked at once the rules were fixed (validation) |      372 |  -1351.25 |            -3.63 |       0.36 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills +$1,125 vs worst-case fills (slippage doubled) -$1,549.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
