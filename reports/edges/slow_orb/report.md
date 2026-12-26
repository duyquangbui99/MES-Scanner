# Opening-range breakout, held to close

**Rejected** · MES futures · 2,089 trades, 1 contract · backtest

15m: first close beyond the 8:30-9:00 CT range, in its direction. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -0.43 pts is not positive
- validation expectancy -0.59 pts is not positive
- validation 99.8% range of expectancy starts at -2.68 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$5,045 | 36.3% (breakeven 37.8%) | -$5,781 | 0.94 | -$2.42 (-0.07R); 95% range -$6.23 to +$1.42 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      189 |    33.3 |    -863.8 |       1008.8 |       -73.8 |
| 2020   |      303 |    34.3 |   -1777.5 |       1803.8 |      -265   |
| 2021   |      289 |    38.4 |    -306.2 |       1193.8 |      -127.5 |
| 2022   |      305 |    42.3 |    2032.5 |        971.2 |      -171.2 |
| 2023   |      305 |    33.4 |   -2083.8 |       2381.2 |      -126.2 |
| 2024   |      329 |    35   |    -678.8 |       1571.2 |      -140   |
| 2025   |      306 |    36.6 |    -767.5 |       1958.8 |      -497.5 |
| 2026   |       63 |    34.9 |    -600   |       1180   |      -247.5 |
| Total  |     2089 |    36.3 |   -5045   |       5781.2 |      -497.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 2,089 over 83 months (25.2 a month) |
| Win rate vs breakeven | 36.29% vs 37.83% |
| Average win / loss | +$98 (+1.60R) / -$59 (-1.03R) |
| Largest win / loss | +$645 / -$498 |
| Average risk (stop distance) | $60 |
| Longest losing streak | 11 trades |
| Average hold | 112 minutes |
| Sharpe (trade / year) | -0.027 / -0.46 |
| Sortino (trade / year) | -0.043 / -0.76 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1391 |  -2998.75 |            -2.16 |       0.37 |
| looked at once the rules were fixed (validation) |      698 |  -2046.25 |            -2.93 |       0.36 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$5,045 vs worst-case fills (slippage doubled) -$9,201.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
