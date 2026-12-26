# Overnight drift (long 3 PM to 8:30 AM)

**Rejected** · MES futures · 1,664 trades, 1 contract · backtest

Buy the 3 PM CT open, sell the next trading day's 8:30 AM CT open, same contract. No stop. Long only: a bull market flatters it (see buy-and-hold).

**Why it is rejected**
- validation 99.8% range of expectancy starts at -4.13 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| +$3,772 | 53.8% (breakeven 52.7%) | -$6,094 | 1.05 | +$2.27 (+0.01R); 95% range -$5.44 to +$9.96 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      141 |    57.4 |    1646.2 |        838.8 |      -240   |
| 2020   |      247 |    57.9 |    2462.5 |       3562.5 |      -992.5 |
| 2021   |      246 |    56.9 |    1448.8 |        762.5 |      -336.2 |
| 2022   |      246 |    44.7 |   -3753.8 |       4382.5 |      -557.5 |
| 2023   |      243 |    49   |   -1121.2 |       2465   |      -315   |
| 2024   |      245 |    56.3 |    3720   |       1475   |     -1087.5 |
| 2025   |      242 |    56.6 |    1533.8 |       5191.2 |      -996.2 |
| 2026   |       54 |    50   |   -2163.8 |       2696.2 |      -577.5 |
| Total  |     1664 |    53.8 |    3772.5 |       6093.8 |     -1087.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,664 over 82 months (20.3 a month) |
| Win rate vs breakeven | 53.79% vs 52.68% |
| Average win / loss | +$97 (+0.39R) / -$108 (-0.42R) |
| Largest win / loss | +$861 / -$1,088 |
| Average risk (stop distance) | $261 |
| Longest losing streak | 9 trades |
| Average hold | 1632 minutes |
| Sharpe (trade / year) | 0.015 / 0.23 |
| Sortino (trade / year) | 0.020 / 0.31 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1123 |     682.5 |             0.61 |       0.53 |
| looked at once the rules were fixed (validation) |      541 |    3090   |             5.71 |       0.56 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills +$3,772 vs worst-case fills (slippage doubled) -$388.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
