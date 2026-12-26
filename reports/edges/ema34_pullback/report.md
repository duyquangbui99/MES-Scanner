# 5m EMA 34 pullback

**Rejected** · MES futures · 12,594 trades, 1 contract · backtest

5m EMA 34 rising over 3 bars, price above it; a bar touches the EMA and closes back above after the prior bar closed above. Stop 1.5 ATR, target 2R, 60-minute hold. Shorts mirror.

**Why it is rejected**
- discovery expectancy -1.32 pts is not positive
- validation expectancy -0.89 pts is not positive
- validation 99.8% range of expectancy starts at -1.76 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$74,202 | 37.3% (breakeven 44.3%) | -$74,576 | 0.75 | -$5.89 (-0.19R); 95% range -$7.10 to -$4.60 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |     1229 |    35.6 |   -6455   |       6703.8 |       -62.5 |
| 2020   |     1898 |    37.1 |  -11736.2 |      11805   |      -221.2 |
| 2021   |     1733 |    35.5 |   -9355   |       9883.8 |      -103.8 |
| 2022   |     1823 |    40.2 |  -10556.2 |      10792.5 |      -158.8 |
| 2023   |     1842 |    33.2 |  -17996.2 |      17996.2 |      -122.5 |
| 2024   |     1935 |    38.8 |   -7113.8 |       7831.2 |      -111.2 |
| 2025   |     1755 |    40   |   -6412.5 |       8801.2 |      -311.2 |
| 2026   |      379 |    36.7 |   -4577.5 |       4833.8 |      -107.5 |
| Total  |    12594 |    37.3 |  -74202.5 |      74576.2 |      -311.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 12,594 over 83 months (151.7 a month) |
| Win rate vs breakeven | 37.28% vs 44.32% |
| Average win / loss | +$47 (+1.15R) / -$37 (-0.99R) |
| Largest win / loss | +$502 / -$311 |
| Average risk (stop distance) | $39 |
| Longest losing streak | 32 trades |
| Average hold | 36 minutes |
| Sharpe (trade / year) | -0.113 / -4.84 |
| Sortino (trade / year) | -0.166 / -7.10 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     8525 |  -56098.8 |            -6.58 |       0.36 |
| looked at once the rules were fixed (validation) |     4069 |  -18103.8 |            -4.45 |       0.39 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$74,202 vs worst-case fills (slippage doubled) -$103,186.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
