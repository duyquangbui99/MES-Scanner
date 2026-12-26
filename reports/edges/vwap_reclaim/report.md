# VWAP reclaim

**Rejected** · MES futures · 3,223 trades, 1 contract · backtest

Six closes on one side of VWAP then a close back across it, in that direction. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -1.23 pts is not positive
- validation expectancy -1.13 pts is not positive
- validation 99.8% range of expectancy starts at -2.07 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$19,261 | 38.9% (breakeven 46.0%) | -$19,284 | 0.75 | -$5.98 (-0.20R); 95% range -$7.50 to -$4.34 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      304 |    32.9 |   -2075   |       2080   |       -58.8 |
| 2020   |      440 |    38.6 |   -2794.4 |       2794.4 |      -198.8 |
| 2021   |      469 |    39.4 |   -2271.9 |       2520.6 |       -91.2 |
| 2022   |      469 |    38.6 |   -3308.1 |       3473.1 |      -138.8 |
| 2023   |      501 |    39.3 |   -2925.6 |       3151.2 |      -101.2 |
| 2024   |      499 |    41.1 |   -1941.2 |       2182.5 |      -187.5 |
| 2025   |      454 |    41.2 |   -2158.1 |       2558.8 |      -467.5 |
| 2026   |       87 |    33.3 |   -1786.9 |       1809.4 |      -107.5 |
| Total  |     3223 |    38.9 |  -19261.2 |      19283.8 |      -467.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 3,223 over 83 months (38.8 a month) |
| Win rate vs breakeven | 38.91% vs 46.00% |
| Average win / loss | +$45 (+1.06R) / -$39 (-1.00R) |
| Largest win / loss | +$284 / -$468 |
| Average risk (stop distance) | $41 |
| Longest losing streak | 13 trades |
| Average hold | 31 minutes |
| Sharpe (trade / year) | -0.116 / -2.51 |
| Sortino (trade / year) | -0.162 / -3.51 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     2183 | -13375    |            -6.13 |       0.38 |
| looked at once the rules were fixed (validation) |     1040 |  -5886.25 |            -5.66 |       0.4  |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$19,261 vs worst-case fills (slippage doubled) -$25,826.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
