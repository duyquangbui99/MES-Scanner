# Opening gap fade

**Rejected** · MES futures · 845 trades, 1 contract · backtest

Session opens 0.3% or more from the previous RTH close; fade the gap at the 9:05 CT close. Stop 1.5 ATR, target 1R.

**Why it is rejected**
- discovery expectancy -1.09 pts is not positive
- validation expectancy -0.22 pts is not positive
- validation 99.8% range of expectancy starts at -2.85 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$3,585 | 47.3% (breakeven 52.0%) | -$4,494 | 0.83 | -$4.24 (-0.14R); 95% range -$7.66 to -$0.73 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |       73 |    52.1 |     -92.5 |        192.5 |       -50   |
| 2020   |      155 |    43.9 |   -1403.8 |       1672.5 |      -165   |
| 2021   |      111 |    33.3 |   -1613.8 |       1642.5 |       -81.2 |
| 2022   |      159 |    52.2 |     198.8 |        960   |      -108.8 |
| 2023   |      112 |    48.2 |    -420   |        852.5 |       -92.5 |
| 2024   |      101 |    44.6 |    -885   |       1003.8 |      -187.5 |
| 2025   |      107 |    59.8 |    1235   |        491.2 |      -191.2 |
| 2026   |       27 |    40.7 |    -603.8 |        763.8 |      -148.8 |
| Total  |      845 |    47.3 |   -3585   |       4493.8 |      -191.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 845 over 83 months (10.2 a month) |
| Win rate vs breakeven | 47.34% vs 52.00% |
| Average win / loss | +$44 (+0.91R) / -$47 (-1.08R) |
| Largest win / loss | +$255 / -$191 |
| Average risk (stop distance) | $46 |
| Longest losing streak | 10 trades |
| Average hold | 18 minutes |
| Sharpe (trade / year) | -0.082 / -0.91 |
| Sortino (trade / year) | -0.110 / -1.22 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      610 |  -3331.25 |            -5.46 |       0.46 |
| looked at once the rules were fixed (validation) |      235 |   -253.75 |            -1.08 |       0.51 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$3,585 vs worst-case fills (slippage doubled) -$5,252.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
