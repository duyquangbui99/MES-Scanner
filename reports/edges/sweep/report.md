# Liquidity sweep reversal

**Rejected** · MES futures · 8,714 trades, 1 contract · backtest

Previous-day and overnight highs and lows. A 5m bar trades a tick beyond the level and a 5m bar closes back through it within 3 bars. Stop 1.5 ATR, target 2R, 60-minute hold.

**Why it is rejected**
- discovery expectancy -0.90 pts is not positive
- validation expectancy -1.28 pts is not positive
- validation 99.8% range of expectancy starts at -2.66 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$44,874 | 37.6% (breakeven 43.2%) | -$45,615 | 0.79 | -$5.15 (-0.16R); 95% range -$7.13 to -$3.25 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      716 |    35.3 |   -2397.5 |       2742.5 |       -63.8 |
| 2020   |     1036 |    37.5 |   -4697.5 |       4860   |      -178.8 |
| 2021   |     1194 |    36   |   -8423.8 |       9190   |      -101.2 |
| 2022   |     1334 |    39.1 |   -1822.5 |       4248.8 |      -140   |
| 2023   |     1488 |    35.9 |   -8642.5 |       8690   |       -92.5 |
| 2024   |     1291 |    38.5 |   -7836.2 |       8848.8 |      -101.2 |
| 2025   |     1322 |    40.5 |   -7215   |       9642.5 |      -487.5 |
| 2026   |      333 |    36   |   -3838.8 |       4581.2 |      -117.5 |
| Total  |     8714 |    37.6 |  -44873.8 |      45615   |      -487.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 8,714 over 83 months (105.0 a month) |
| Win rate vs breakeven | 37.63% vs 43.23% |
| Average win / loss | +$52 (+1.17R) / -$40 (-0.97R) |
| Largest win / loss | +$329 / -$488 |
| Average risk (stop distance) | $43 |
| Longest losing streak | 38 trades |
| Average hold | 36 minutes |
| Sharpe (trade / year) | -0.090 / -3.19 |
| Sortino (trade / year) | -0.132 / -4.71 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     5768 |  -25983.8 |            -4.5  |       0.37 |
| looked at once the rules were fixed (validation) |     2946 |  -18890   |            -6.41 |       0.39 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$44,874 vs worst-case fills (slippage doubled) -$66,595.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
