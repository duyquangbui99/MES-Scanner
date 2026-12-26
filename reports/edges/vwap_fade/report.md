# VWAP stretch fade

**Rejected** · MES futures · 5,919 trades, 1 contract · backtest

First 5m close 2 ATR or more from session VWAP, faded toward it. Stop 1.5 ATR, target 1R.

**Why it is rejected**
- discovery expectancy -1.04 pts is not positive
- validation expectancy -1.35 pts is not positive
- validation 99.8% range of expectancy starts at -2.26 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$33,740 | 45.4% (breakeven 52.8%) | -$34,322 | 0.74 | -$5.70 (-0.16R); 95% range -$7.15 to -$4.40 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      529 |    43.9 |   -3056.2 |       3201.2 |       -63.8 |
| 2020   |      840 |    48.7 |   -2697.5 |       2867.5 |      -171.2 |
| 2021   |      869 |    44.6 |   -5172.5 |       5490   |       -97.5 |
| 2022   |      939 |    47   |   -5427.5 |       5910   |      -155   |
| 2023   |      858 |    43.5 |   -4682.5 |       4838.8 |       -92.5 |
| 2024   |      847 |    45.2 |   -4627.5 |       4688.8 |       -98.8 |
| 2025   |      848 |    43.8 |   -7407.5 |       7960   |      -367.5 |
| 2026   |      189 |    48.7 |    -668.8 |       1251.2 |      -116.2 |
| Total  |     5919 |    45.4 |  -33740   |      34322.5 |      -367.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 5,919 over 83 months (71.3 a month) |
| Win rate vs breakeven | 45.43% vs 52.83% |
| Average win / loss | +$36 (+0.84R) / -$41 (-1.01R) |
| Largest win / loss | +$480 / -$368 |
| Average risk (stop distance) | $42 |
| Longest losing streak | 19 trades |
| Average hold | 26 minutes |
| Sharpe (trade / year) | -0.123 / -3.61 |
| Sortino (trade / year) | -0.159 / -4.67 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4035 |  -21036.2 |            -5.21 |       0.46 |
| looked at once the rules were fixed (validation) |     1884 |  -12703.8 |            -6.74 |       0.45 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$33,740 vs worst-case fills (slippage doubled) -$45,575.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
