# Trend pullback

**Rejected** · MES futures · 5,456 trades, 1 contract · backtest

15m EMA 34 rising and price above session VWAP; a 5m bar touches the EMA and closes back above it. Stop 1.5 ATR, target 2R, 60-minute hold. Shorts mirror.

**Why it is rejected**
- discovery expectancy -1.31 pts is not positive
- validation expectancy -0.91 pts is not positive
- validation 99.8% range of expectancy starts at -1.98 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$32,124 | 35.5% (breakeven 42.3%) | -$34,121 | 0.75 | -$5.89 (-0.23R); 95% range -$7.77 to -$3.91 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      512 |    34.2 |   -2488.8 |       2535   |       -61.2 |
| 2020   |      803 |    32.1 |   -7273.8 |       7301.2 |      -198.8 |
| 2021   |      754 |    33.8 |   -4985   |       5060   |       -92.5 |
| 2022   |      742 |    38   |   -4152.5 |       5153.8 |      -158.8 |
| 2023   |      833 |    37   |   -5017.5 |       5925   |      -122.5 |
| 2024   |      893 |    34.4 |   -7240   |       7706.2 |      -191.2 |
| 2025   |      782 |    37.3 |   -2108.8 |       6192.5 |      -467.5 |
| 2026   |      137 |    44.5 |    1142.5 |        876.2 |      -116.2 |
| Total  |     5456 |    35.5 |  -32123.8 |      34121.2 |      -467.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 5,456 over 83 months (65.7 a month) |
| Win rate vs breakeven | 35.52% vs 42.29% |
| Average win / loss | +$50 (+1.18R) / -$37 (-1.00R) |
| Largest win / loss | +$600 / -$468 |
| Average risk (stop distance) | $40 |
| Longest losing streak | 32 trades |
| Average hold | 34 minutes |
| Sharpe (trade / year) | -0.108 / -3.03 |
| Sortino (trade / year) | -0.163 / -4.58 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     3644 | -23917.5  |            -6.56 |       0.35 |
| looked at once the rules were fixed (validation) |     1812 |  -8206.25 |            -4.53 |       0.36 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$32,124 vs worst-case fills (slippage doubled) -$45,675.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
