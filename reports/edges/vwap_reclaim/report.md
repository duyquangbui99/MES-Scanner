# VWAP reclaim

**Rejected** · MES futures · 3,235 trades, 1 contract · backtest

Six closes on one side of VWAP then a close back across it, in that direction. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -1.22 pts is not positive
- validation expectancy -1.13 pts is not positive
- validation 99.8% range of expectancy starts at -2.07 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$19,332 | 38.9% (breakeven 46.0%) | -$19,355 | 0.75 | -$5.98 (-0.20R); 95% range -$7.60 to -$4.47 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      305 |    32.8 |   -2076.2 |       2081.2 |       -58.8 |
| 2020   |      443 |    38.8 |   -2766.9 |       2798.1 |      -198.8 |
| 2021   |      469 |    39.4 |   -2271.9 |       2520.6 |       -91.2 |
| 2022   |      473 |    38.5 |   -3366.9 |       3513.1 |      -138.8 |
| 2023   |      504 |    39.1 |   -2953.1 |       3178.8 |      -101.2 |
| 2024   |      500 |    41   |   -1952.5 |       2193.8 |      -187.5 |
| 2025   |      454 |    41.2 |   -2158.1 |       2558.8 |      -467.5 |
| 2026   |       87 |    33.3 |   -1786.9 |       1809.4 |      -107.5 |
| Total  |     3235 |    38.9 |  -19332.5 |      19355   |      -467.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 3,235 over 83 months (39.0 a month) |
| Win rate vs breakeven | 38.86% vs 45.97% |
| Average win / loss | +$45 (+1.06R) / -$39 (-1.00R) |
| Largest win / loss | +$284 / -$468 |
| Average risk (stop distance) | $41 |
| Longest losing streak | 14 trades |
| Average hold | 31 minutes |
| Sharpe (trade / year) | -0.116 / -2.52 |
| Sortino (trade / year) | -0.162 / -3.52 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     2194 |  -13435   |            -6.12 |       0.38 |
| looked at once the rules were fixed (validation) |     1041 |   -5897.5 |            -5.67 |       0.4  |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$19,332 vs worst-case fills (slippage doubled) -$25,919.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
