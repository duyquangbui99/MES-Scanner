# Scalp demo (win-rate trap)

**Rejected** · MES futures · 6,461 trades, 1 contract · backtest

NOT a candidate: RSI(2) trend entry with a 0.5 ATR target and a 3 ATR stop, built to show how a win rate above 70% can lose money.

**Why it is rejected**
- discovery expectancy -1.07 pts is not positive
- validation expectancy -1.19 pts is not positive
- validation 99.8% range of expectancy starts at -2.09 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$35,734 | 74.6% (breakeven 83.2%) | -$36,065 | 0.59 | -$5.53 (-0.10R); 95% range -$6.83 to -$4.24 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      624 |    65.7 |   -3391.9 |       3393.5 |      -117.5 |
| 2020   |      933 |    78.6 |   -1735.8 |       2999.8 |      -333.8 |
| 2021   |      994 |    72   |   -5102.5 |       5144   |      -141.2 |
| 2022   |      879 |    77   |   -6486   |       6594.4 |      -222.5 |
| 2023   |      951 |    73.4 |   -6628.3 |       6962.9 |      -175   |
| 2024   |      907 |    73.2 |   -6395   |       6464   |      -190   |
| 2025   |      930 |    79.4 |   -4366.7 |       4521.9 |      -297.5 |
| 2026   |      243 |    77   |   -1628.1 |       1998.5 |      -237.5 |
| Total  |     6461 |    74.6 |  -35734.4 |      36064.6 |      -333.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 6,461 over 83 months (77.8 a month) |
| Win rate vs breakeven | 74.65% vs 83.22% |
| Average win / loss | +$11 (+0.12R) / -$54 (-0.75R) |
| Largest win / loss | +$121 / -$334 |
| Average risk (stop distance) | $78 |
| Longest losing streak | 13 trades |
| Average hold | 19 minutes |
| Sharpe (trade / year) | -0.153 / -4.69 |
| Sortino (trade / year) | -0.159 / -4.89 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4381 |  -23344.6 |            -5.33 |       0.74 |
| looked at once the rules were fixed (validation) |     2080 |  -12389.8 |            -5.96 |       0.76 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$35,734 vs worst-case fills (slippage doubled) -$48,027.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
