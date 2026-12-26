# 5m EMA 34 pullback with a pin bar

**Rejected** · MES futures · 1,826 trades, 1 contract · backtest

EMA 34 trend plus a rejection candle: a pin bar whose low reaches the EMA and closes above it. Stop 1.5 ATR, target 2R, 60-minute hold. Shorts mirror.

**Why it is rejected**
- discovery expectancy -1.33 pts is not positive
- validation expectancy -0.98 pts is not positive
- validation 99.8% range of expectancy starts at -2.72 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$11,045 | 38.2% (breakeven 45.5%) | -$11,331 | 0.74 | -$6.05 (-0.18R); 95% range -$8.62 to -$3.55 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      192 |    38.5 |    -662.5 |        888.8 |       -50   |
| 2020   |      219 |    38.8 |   -2152.5 |       2152.5 |      -170   |
| 2021   |      245 |    35.1 |   -1905   |       2082.5 |      -103.8 |
| 2022   |      248 |    41.5 |    -723.8 |       1136.2 |      -123.8 |
| 2023   |      280 |    33.6 |   -2457.5 |       2457.5 |       -83.8 |
| 2024   |      306 |    37.9 |   -1215   |       1537.5 |       -87.5 |
| 2025   |      268 |    42.5 |   -1012.5 |       2732.5 |      -311.2 |
| 2026   |       68 |    36.8 |    -916.2 |       1205   |      -105   |
| Total  |     1826 |    38.2 |  -11045   |      11331.2 |      -311.2 |

## Backtest summary
| | |
|---|---|
| Trades / months | 1,826 over 83 months (22.0 a month) |
| Win rate vs breakeven | 38.17% vs 45.50% |
| Average win / loss | +$45 (+1.14R) / -$38 (-0.99R) |
| Largest win / loss | +$328 / -$311 |
| Average risk (stop distance) | $39 |
| Longest losing streak | 20 trades |
| Average hold | 36 minutes |
| Sharpe (trade / year) | -0.116 / -1.89 |
| Sortino (trade / year) | -0.166 / -2.70 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1184 |  -7901.25 |            -6.67 |       0.37 |
| looked at once the rules were fixed (validation) |      642 |  -3143.75 |            -4.9  |       0.4  |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$11,045 vs worst-case fills (slippage doubled) -$15,439.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
