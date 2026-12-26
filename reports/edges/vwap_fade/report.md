# VWAP stretch fade

**Rejected** · MES futures · 5,896 trades, 1 contract · backtest

First 5m close 2 ATR or more from session VWAP, faded toward it. Stop 1.5 ATR, target 1R.

**Why it is rejected**
- discovery expectancy -1.04 pts is not positive
- validation expectancy -1.35 pts is not positive
- validation 99.8% range of expectancy starts at -2.27 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$33,668 | 45.4% (breakeven 52.8%) | -$34,250 | 0.74 | -$5.71 (-0.16R); 95% range -$7.05 to -$4.29 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      527 |    44   |   -3026.2 |       3171.2 |       -63.8 |
| 2020   |      835 |    48.6 |   -2716.2 |       2887.5 |      -171.2 |
| 2021   |      867 |    44.6 |   -5107.5 |       5425   |       -97.5 |
| 2022   |      935 |    47   |   -5435   |       5917.5 |      -155   |
| 2023   |      853 |    43.5 |   -4668.8 |       4826.2 |       -92.5 |
| 2024   |      846 |    45.3 |   -4615   |       4676.2 |       -98.8 |
| 2025   |      844 |    43.7 |   -7430   |       7982.5 |      -367.5 |
| 2026   |      189 |    48.7 |    -668.8 |       1251.2 |      -116.2 |
| Total  |     5896 |    45.4 |  -33667.5 |      34250   |      -367.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 5,896 over 83 months (71.0 a month) |
| Win rate vs breakeven | 45.44% vs 52.83% |
| Average win / loss | +$36 (+0.85R) / -$41 (-1.01R) |
| Largest win / loss | +$480 / -$368 |
| Average risk (stop distance) | $42 |
| Longest losing streak | 19 trades |
| Average hold | 26 minutes |
| Sharpe (trade / year) | -0.123 / -3.60 |
| Sortino (trade / year) | -0.159 / -4.66 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4017 |  -20953.8 |            -5.22 |       0.46 |
| looked at once the rules were fixed (validation) |     1879 |  -12713.8 |            -6.77 |       0.45 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$33,668 vs worst-case fills (slippage doubled) -$45,458.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
