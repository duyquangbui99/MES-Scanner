# One-hour breakout

**Rejected** · MES futures · 8,723 trades, 1 contract · backtest

Close beyond the previous 12 bars' high or low, with the 15m EMA slope. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -0.92 pts is not positive
- validation expectancy -0.84 pts is not positive
- validation 99.8% range of expectancy starts at -1.54 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$38,910 | 41.7% (breakeven 47.1%) | -$39,304 | 0.80 | -$4.46 (-0.13R); 95% range -$5.60 to -$3.28 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      731 |    36.3 |   -3350.6 |       3439.4 |       -65   |
| 2020   |     1324 |    39.6 |   -7254.4 |       7657.5 |      -166.2 |
| 2021   |     1257 |    40.9 |   -6220.6 |       6761.9 |      -106.2 |
| 2022   |     1361 |    43.5 |   -6652.5 |       6776.2 |      -158.8 |
| 2023   |     1221 |    43.9 |   -3576.2 |       3668.1 |      -126.2 |
| 2024   |     1281 |    42.6 |   -4000   |       4571.2 |      -136.2 |
| 2025   |     1280 |    43.1 |   -6170   |       7090   |      -387.5 |
| 2026   |      268 |    41.8 |   -1685.6 |       2186.9 |      -121.2 |
| Total  |     8723 |    41.7 |  -38910   |      39304.4 |      -387.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 8,723 over 83 months (105.1 a month) |
| Win rate vs breakeven | 41.74% vs 47.14% |
| Average win / loss | +$44 (+1.05R) / -$39 (-0.98R) |
| Largest win / loss | +$290 / -$388 |
| Average risk (stop distance) | $41 |
| Longest losing streak | 16 trades |
| Average hold | 33 minutes |
| Sharpe (trade / year) | -0.089 / -3.16 |
| Sortino (trade / year) | -0.124 / -4.43 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     5894 |  -27054.4 |            -4.59 |       0.41 |
| looked at once the rules were fixed (validation) |     2829 |  -11855.6 |            -4.19 |       0.43 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$38,910 vs worst-case fills (slippage doubled) -$59,542.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
