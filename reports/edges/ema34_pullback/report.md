# 5m EMA 34 pullback

**Rejected** · MES futures · 12,509 trades, 1 contract · backtest

5m EMA 34 rising over 3 bars, price above it; a bar touches the EMA and closes back above after the prior bar closed above. Stop 1.5 ATR, target 2R, 60-minute hold. Shorts mirror.

**Why it is rejected**
- discovery expectancy -1.32 pts is not positive
- validation expectancy -0.89 pts is not positive
- validation 99.8% range of expectancy starts at -1.62 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$73,792 | 37.4% (breakeven 44.4%) | -$74,166 | 0.75 | -$5.90 (-0.19R); 95% range -$7.15 to -$4.68 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |     1225 |    35.8 |   -6417.5 |       6666.2 |       -62.5 |
| 2020   |     1888 |    37.2 |  -11667.5 |      11736.2 |      -221.2 |
| 2021   |     1726 |    35.6 |   -9331.2 |       9877.5 |      -103.8 |
| 2022   |     1812 |    40.3 |  -10490   |      10726.2 |      -158.8 |
| 2023   |     1823 |    33.3 |  -17872.5 |      17872.5 |      -122.5 |
| 2024   |     1927 |    39   |   -7050   |       7767.5 |      -111.2 |
| 2025   |     1732 |    40   |   -6447.5 |       8721.2 |      -311.2 |
| 2026   |      376 |    37   |   -4516.2 |       4772.5 |      -107.5 |
| Total  |    12509 |    37.4 |  -73792.5 |      74166.2 |      -311.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 12,509 over 83 months (150.7 a month) |
| Win rate vs breakeven | 37.38% vs 44.40% |
| Average win / loss | +$47 (+1.15R) / -$37 (-0.99R) |
| Largest win / loss | +$502 / -$311 |
| Average risk (stop distance) | $39 |
| Longest losing streak | 32 trades |
| Average hold | 36 minutes |
| Sharpe (trade / year) | -0.113 / -4.81 |
| Sortino (trade / year) | -0.166 / -7.06 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     8474 |  -55778.8 |            -6.58 |       0.36 |
| looked at once the rules were fixed (validation) |     4035 |  -18013.8 |            -4.46 |       0.39 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$73,792 vs worst-case fills (slippage doubled) -$102,449.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
