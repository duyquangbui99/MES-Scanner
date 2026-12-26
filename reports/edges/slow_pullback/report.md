# Trend pullback

**Rejected** · MES futures · 4,052 trades, 1 contract · backtest

Setup B on 15m bars: rising 15m EMA 34, above VWAP, touch and close back above. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -1.10 pts is not positive
- validation expectancy -2.09 pts is not positive
- validation 99.8% range of expectancy starts at -4.14 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$28,854 | 35.1% (breakeven 40.2%) | -$29,695 | 0.80 | -$7.12 (-0.14R); 95% range -$10.32 to -$3.74 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      377 |    38.7 |    -288.8 |       1130   |       -87.5 |
| 2020   |      600 |    34.2 |   -2560   |       3762.5 |      -258.8 |
| 2021   |      544 |    35.5 |   -4001.2 |       4077.5 |      -123.8 |
| 2022   |      579 |    35.1 |   -5921.2 |       6451.2 |      -205   |
| 2023   |      627 |    36.2 |   -2207.5 |       4292.5 |      -162.5 |
| 2024   |      658 |    34.7 |   -5702.5 |       7333.8 |      -255   |
| 2025   |      557 |    33.6 |   -4863.8 |       8197.5 |      -385   |
| 2026   |      110 |    29.1 |   -3308.8 |       3308.8 |      -147.5 |
| Total  |     4052 |    35.1 |  -28853.8 |      29695   |      -385   |

## Backtest summary
| | |
|---|---|
| Trades / months | 4,052 over 83 months (48.8 a month) |
| Win rate vs breakeven | 35.07% vs 40.17% |
| Average win / loss | +$84 (+1.47R) / -$56 (-1.02R) |
| Largest win / loss | +$456 / -$385 |
| Average risk (stop distance) | $57 |
| Longest losing streak | 25 trades |
| Average hold | 94 minutes |
| Sharpe (trade / year) | -0.088 / -2.13 |
| Sortino (trade / year) | -0.134 / -3.25 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     2727 |  -14978.8 |            -5.49 |       0.36 |
| looked at once the rules were fixed (validation) |     1325 |  -13875   |           -10.47 |       0.34 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$28,854 vs worst-case fills (slippage doubled) -$38,210.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
