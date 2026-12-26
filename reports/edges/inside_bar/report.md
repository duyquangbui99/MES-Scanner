# Inside-bar break

**Rejected** · MES futures · 6,158 trades, 1 contract · backtest

Close beyond the high or low of an inside bar. Stop 1.5 ATR, target 1.5R.

**Why it is rejected**
- discovery expectancy -1.19 pts is not positive
- validation expectancy -1.78 pts is not positive
- validation 99.8% range of expectancy starts at -2.81 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$42,812 | 39.6% (breakeven 47.8%) | -$43,008 | 0.72 | -$6.95 (-0.18R); 95% range -$8.33 to -$5.60 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      496 |    34.1 |   -2855   |       2933.8 |       -61.2 |
| 2020   |      925 |    38.7 |   -6140   |       6168.8 |      -181.2 |
| 2021   |      858 |    36.1 |   -7406.9 |       7449.4 |       -93.8 |
| 2022   |      964 |    45.5 |   -2028.8 |       3728.8 |      -127.5 |
| 2023   |      812 |    39.9 |   -5703.1 |       5846.2 |      -123.8 |
| 2024   |      972 |    39.4 |   -7199.4 |       7584.4 |      -111.2 |
| 2025   |      922 |    40.8 |   -8830   |       9351.2 |      -371.2 |
| 2026   |      209 |    39.2 |   -2648.8 |       2812.5 |      -121.2 |
| Total  |     6158 |    39.6 |  -42811.9 |      43008.1 |      -371.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 6,158 over 83 months (74.2 a month) |
| Win rate vs breakeven | 39.64% vs 47.77% |
| Average win / loss | +$45 (+1.03R) / -$41 (-0.98R) |
| Largest win / loss | +$281 / -$371 |
| Average risk (stop distance) | $43 |
| Longest losing streak | 17 trades |
| Average hold | 34 minutes |
| Sharpe (trade / year) | -0.135 / -4.03 |
| Sortino (trade / year) | -0.181 / -5.41 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4055 |  -24133.8 |            -5.95 |       0.39 |
| looked at once the rules were fixed (validation) |     2103 |  -18678.1 |            -8.88 |       0.4  |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$42,812 vs worst-case fills (slippage doubled) -$56,528.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
