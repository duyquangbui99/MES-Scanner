# Trend pullback

**Rejected** · MES futures · 4,028 trades, 1 contract · backtest

Setup B on 15m bars: rising 15m EMA 34, above VWAP, touch and close back above. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -1.10 pts is not positive
- validation expectancy -2.11 pts is not positive
- validation 99.8% range of expectancy starts at -4.00 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$28,852 | 35.2% (breakeven 40.3%) | -$29,694 | 0.80 | -$7.16 (-0.14R); 95% range -$10.56 to -$3.86 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      376 |    38.6 |    -292.5 |       1133.8 |       -87.5 |
| 2020   |      598 |    34.3 |   -2536.2 |       3738.8 |      -258.8 |
| 2021   |      540 |    35.6 |   -4140   |       4216.2 |      -123.8 |
| 2022   |      574 |    35.4 |   -5808.8 |       6338.8 |      -205   |
| 2023   |      622 |    36.5 |   -2176.2 |       4280   |      -162.5 |
| 2024   |      656 |    34.6 |   -5697.5 |       7328.8 |      -255   |
| 2025   |      552 |    33.5 |   -4892.5 |       8202.5 |      -385   |
| 2026   |      110 |    29.1 |   -3308.8 |       3308.8 |      -147.5 |
| Total  |     4028 |    35.2 |  -28852.5 |      29693.8 |      -385   |

## Backtest summary
| | |
|---|---|
| Trades / months | 4,028 over 83 months (48.5 a month) |
| Win rate vs breakeven | 35.15% vs 40.27% |
| Average win / loss | +$84 (+1.47R) / -$56 (-1.02R) |
| Largest win / loss | +$456 / -$385 |
| Average risk (stop distance) | $58 |
| Longest losing streak | 24 trades |
| Average hold | 94 minutes |
| Sharpe (trade / year) | -0.088 / -2.13 |
| Sortino (trade / year) | -0.134 / -3.25 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     2710 |  -14953.8 |            -5.52 |       0.36 |
| looked at once the rules were fixed (validation) |     1318 |  -13898.8 |           -10.55 |       0.34 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$28,852 vs worst-case fills (slippage doubled) -$38,151.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
