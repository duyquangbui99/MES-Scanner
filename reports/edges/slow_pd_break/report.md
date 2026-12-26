# Previous-day high/low break

**Rejected** · MES futures · 1,460 trades, 1 contract · backtest

15m: first RTH close beyond the previous day's RTH high or low, in that direction. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -0.37 pts is not positive
- validation expectancy -1.69 pts is not positive
- validation 99.8% range of expectancy starts at -4.37 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$5,858 | 35.5% (breakeven 38.3%) | -$6,170 | 0.89 | -$4.01 (-0.08R); 95% range -$8.38 to +$0.49 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      134 |    30.6 |    -875   |       1075   |       -75   |
| 2020   |      209 |    35.4 |   -1493.8 |       2102.5 |      -242.5 |
| 2021   |      205 |    42.9 |    1011.2 |        660   |      -110   |
| 2022   |      216 |    38.9 |     478.8 |       1321.2 |      -155   |
| 2023   |      221 |    34.8 |    -958.8 |       1955   |      -140   |
| 2024   |      211 |    33.2 |   -1335   |       1471.2 |      -228.8 |
| 2025   |      211 |    34.1 |    -805   |       2442.5 |      -342.5 |
| 2026   |       53 |    24.5 |   -1880   |       2077.5 |      -142.5 |
| Total  |     1460 |    35.5 |   -5857.5 |       6170   |      -342.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,460 over 83 months (17.6 a month) |
| Win rate vs breakeven | 35.55% vs 38.30% |
| Average win / loss | +$90 (+1.69R) / -$56 (-1.06R) |
| Largest win / loss | +$869 / -$342 |
| Average risk (stop distance) | $54 |
| Longest losing streak | 14 trades |
| Average hold | 80 minutes |
| Sharpe (trade / year) | -0.048 / -0.70 |
| Sortino (trade / year) | -0.078 / -1.13 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      985 |   -1837.5 |            -1.87 |       0.37 |
| looked at once the rules were fixed (validation) |      475 |   -4020   |            -8.46 |       0.33 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$5,858 vs worst-case fills (slippage doubled) -$9,241.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
