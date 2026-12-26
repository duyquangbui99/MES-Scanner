# Trend pullback

**Rejected** · MES futures · 5,424 trades, 1 contract · backtest

15m EMA 34 rising and price above session VWAP; a 5m bar touches the EMA and closes back above it. Stop 1.5 ATR, target 2R, 60-minute hold. Shorts mirror.

**Why it is rejected**
- discovery expectancy -1.32 pts is not positive
- validation expectancy -0.91 pts is not positive
- validation 99.8% range of expectancy starts at -2.22 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$32,194 | 35.6% (breakeven 42.4%) | -$34,191 | 0.75 | -$5.94 (-0.22R); 95% range -$7.71 to -$4.05 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      510 |    34.3 |   -2468.8 |       2515   |       -61.2 |
| 2020   |      798 |    32.2 |   -7258.8 |       7286.2 |      -198.8 |
| 2021   |      747 |    33.9 |   -5187.5 |       5193.8 |       -92.5 |
| 2022   |      735 |    38.4 |   -4045   |       5046.2 |      -158.8 |
| 2023   |      829 |    37.2 |   -4997.5 |       5905   |      -122.5 |
| 2024   |      890 |    34.5 |   -7215   |       7681.2 |      -191.2 |
| 2025   |      778 |    37.1 |   -2163.8 |       6216.2 |      -467.5 |
| 2026   |      137 |    44.5 |    1142.5 |        876.2 |      -116.2 |
| Total  |     5424 |    35.6 |  -32193.8 |      34191.2 |      -467.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 5,424 over 83 months (65.3 a month) |
| Win rate vs breakeven | 35.62% vs 42.43% |
| Average win / loss | +$50 (+1.18R) / -$37 (-1.00R) |
| Largest win / loss | +$600 / -$468 |
| Average risk (stop distance) | $40 |
| Longest losing streak | 29 trades |
| Average hold | 35 minutes |
| Sharpe (trade / year) | -0.108 / -3.04 |
| Sortino (trade / year) | -0.164 / -4.60 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     3619 | -23957.5  |            -6.62 |       0.35 |
| looked at once the rules were fixed (validation) |     1805 |  -8236.25 |            -4.56 |       0.36 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$32,194 vs worst-case fills (slippage doubled) -$45,664.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
