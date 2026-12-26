# Opening-range breakout

**Rejected** · MES futures · 1,153 trades, 1 contract · backtest

First 5m close beyond the 8:30-9:00 CT range, in its direction. Stop 1.5 ATR, target 1R.

**Why it is rejected**
- discovery expectancy -0.58 pts is not positive
- validation expectancy -0.14 pts is not positive
- validation 99.8% range of expectancy starts at -2.31 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$2,488 | 49.9% (breakeven 52.5%) | -$2,806 | 0.90 | -$2.16 (-0.09R); 95% range -$5.06 to +$0.67 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      103 |    42.7 |    -513.8 |        526.2 |       -58.8 |
| 2020   |      146 |    45.2 |    -795   |        993.8 |      -160   |
| 2021   |      176 |    51.7 |    -298.8 |        778.8 |       -82.5 |
| 2022   |      186 |    48.9 |    -792.5 |       1198.8 |      -158.8 |
| 2023   |      164 |    55.5 |     168.8 |        461.2 |       -90   |
| 2024   |      174 |    52.3 |     -40   |        446.2 |       -87.5 |
| 2025   |      167 |    48.5 |    -197.5 |       1001.2 |      -175   |
| 2026   |       37 |    54.1 |     -18.8 |        367.5 |      -120   |
| Total  |     1153 |    49.9 |   -2487.5 |       2806.2 |      -175   |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,153 over 83 months (13.9 a month) |
| Win rate vs breakeven | 49.87% vs 52.53% |
| Average win / loss | +$38 (+0.85R) / -$43 (-1.02R) |
| Largest win / loss | +$361 / -$175 |
| Average risk (stop distance) | $44 |
| Longest losing streak | 8 trades |
| Average hold | 26 minutes |
| Sharpe (trade / year) | -0.045 / -0.58 |
| Sortino (trade / year) | -0.061 / -0.79 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      775 |  -2231.25 |            -2.88 |       0.49 |
| looked at once the rules were fixed (validation) |      378 |   -256.25 |            -0.68 |       0.51 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$2,488 vs worst-case fills (slippage doubled) -$5,059.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
