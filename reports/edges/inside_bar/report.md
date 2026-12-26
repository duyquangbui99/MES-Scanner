# Inside-bar break

**Rejected** · MES futures · 6,127 trades, 1 contract · backtest

Close beyond the high or low of an inside bar. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -1.19 pts is not positive
- validation expectancy -1.77 pts is not positive
- validation 99.8% range of expectancy starts at -2.67 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$42,455 | 39.7% (breakeven 47.8%) | -$42,651 | 0.72 | -$6.93 (-0.18R); 95% range -$8.38 to -$5.60 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      494 |    34   |   -2843.1 |       2921.9 |       -61.2 |
| 2020   |      920 |    38.9 |   -6050   |       6078.8 |      -181.2 |
| 2021   |      852 |    36   |   -7398.1 |       7440.6 |       -93.8 |
| 2022   |      957 |    45.6 |   -1991.2 |       3741.2 |      -127.5 |
| 2023   |      812 |    39.9 |   -5703.1 |       5846.2 |      -123.8 |
| 2024   |      970 |    39.5 |   -7145.6 |       7530.6 |      -111.2 |
| 2025   |      917 |    40.8 |   -8793.8 |       9341.2 |      -371.2 |
| 2026   |      205 |    40   |   -2530   |       2693.8 |      -121.2 |
| Total  |     6127 |    39.7 |  -42455   |      42651.2 |      -371.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 6,127 over 83 months (73.8 a month) |
| Win rate vs breakeven | 39.69% vs 47.77% |
| Average win / loss | +$45 (+1.03R) / -$41 (-0.98R) |
| Largest win / loss | +$281 / -$371 |
| Average risk (stop distance) | $43 |
| Longest losing streak | 17 trades |
| Average hold | 35 minutes |
| Sharpe (trade / year) | -0.134 / -4.00 |
| Sortino (trade / year) | -0.180 / -5.37 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4035 |  -23985.6 |            -5.94 |       0.39 |
| looked at once the rules were fixed (validation) |     2092 |  -18469.4 |            -8.83 |       0.4  |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$42,455 vs worst-case fills (slippage doubled) -$56,081.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
