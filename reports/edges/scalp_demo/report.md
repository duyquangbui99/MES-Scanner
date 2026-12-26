# Scalp demo (win-rate trap)

**Rejected** · MES futures · 6,539 trades, 1 contract · backtest

NOT a candidate: RSI(2) trend entry with a 0.5 ATR target and a 3 ATR stop, built to show how a win rate above 70% can lose money.

**Why it is rejected**
- discovery expectancy -1.06 pts is not positive
- validation expectancy -1.16 pts is not positive
- validation 99.8% range of expectancy starts at -2.10 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$35,648 | 74.6% (breakeven 83.1%) | -$35,978 | 0.60 | -$5.45 (-0.10R); 95% range -$6.77 to -$4.19 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      633 |    64.8 |   -3466.7 |       3468.3 |      -117.5 |
| 2020   |      939 |    78.5 |   -1726.2 |       2988.5 |      -333.8 |
| 2021   |     1005 |    71.9 |   -5057.1 |       5098.5 |      -141.2 |
| 2022   |      885 |    76.9 |   -6491.5 |       6599.8 |      -222.5 |
| 2023   |      965 |    73.2 |   -6660.6 |       6995.2 |      -175   |
| 2024   |      910 |    73.2 |   -6393.3 |       6462.3 |      -190   |
| 2025   |      955 |    79.8 |   -4262.1 |       4417.3 |      -297.5 |
| 2026   |      247 |    77.3 |   -1590.6 |       1961   |      -237.5 |
| Total  |     6539 |    74.6 |  -35648.1 |      35978.3 |      -333.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 6,539 over 83 months (78.8 a month) |
| Win rate vs breakeven | 74.57% vs 83.12% |
| Average win / loss | +$11 (+0.12R) / -$53 (-0.75R) |
| Largest win / loss | +$121 / -$334 |
| Average risk (stop distance) | $78 |
| Longest losing streak | 13 trades |
| Average hold | 19 minutes |
| Sharpe (trade / year) | -0.152 / -4.67 |
| Sortino (trade / year) | -0.158 / -4.87 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4427 |  -23402.1 |            -5.29 |       0.74 |
| looked at once the rules were fixed (validation) |     2112 |  -12246   |            -5.8  |       0.77 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$35,648 vs worst-case fills (slippage doubled) -$48,099.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
