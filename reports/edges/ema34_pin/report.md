# 5m EMA 34 pullback with a pin bar

**Rejected** · MES futures · 1,816 trades, 1 contract · backtest

EMA 34 trend plus a rejection candle: a pin bar whose low reaches the EMA and closes above it. Stop 1.5 ATR, target 2R, 60-minute hold. Shorts mirror.

**Why it is rejected**
- discovery expectancy -1.33 pts is not positive
- validation expectancy -0.96 pts is not positive
- validation 99.8% range of expectancy starts at -2.63 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$10,920 | 38.2% (breakeven 45.5%) | -$11,206 | 0.74 | -$6.01 (-0.18R); 95% range -$8.51 to -$3.52 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      192 |    38.5 |    -662.5 |        888.8 |       -50   |
| 2020   |      219 |    38.8 |   -2152.5 |       2152.5 |      -170   |
| 2021   |      245 |    35.1 |   -1905   |       2082.5 |      -103.8 |
| 2022   |      247 |    41.7 |    -720   |       1132.5 |      -123.8 |
| 2023   |      278 |    33.5 |   -2440   |       2440   |       -83.8 |
| 2024   |      305 |    38   |   -1211.2 |       1533.8 |       -87.5 |
| 2025   |      263 |    42.6 |    -951.2 |       2673.8 |      -311.2 |
| 2026   |       67 |    37.3 |    -877.5 |       1166.2 |      -105   |
| Total  |     1816 |    38.2 |  -10920   |      11206.2 |      -311.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,816 over 83 months (21.9 a month) |
| Win rate vs breakeven | 38.22% vs 45.47% |
| Average win / loss | +$45 (+1.14R) / -$38 (-1.00R) |
| Largest win / loss | +$328 / -$311 |
| Average risk (stop distance) | $39 |
| Longest losing streak | 20 trades |
| Average hold | 36 minutes |
| Sharpe (trade / year) | -0.115 / -1.87 |
| Sortino (trade / year) | -0.164 / -2.67 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1181 |     -7880 |            -6.67 |       0.37 |
| looked at once the rules were fixed (validation) |      635 |     -3040 |            -4.79 |       0.4  |
| never seen (holdout)                             |        0 |         0 |           nan    |     nan    |

Normal fills -$10,920 vs worst-case fills (slippage doubled) -$15,294.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
