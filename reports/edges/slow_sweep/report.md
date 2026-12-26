# Liquidity sweep reversal

**Rejected** · MES futures · 5,358 trades, 1 contract · backtest

Setup A on 15m bars: sweep of the previous-day or overnight high/low and a close back inside within 3 bars. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -1.17 pts is not positive
- validation expectancy -1.84 pts is not positive
- validation 99.8% range of expectancy starts at -4.58 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$37,445 | 35.7% (breakeven 40.5%) | -$39,292 | 0.82 | -$6.99 (-0.12R); 95% range -$11.15 to -$3.23 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      439 |    39   |    -940   |       1761.2 |       -87.5 |
| 2020   |      640 |    35.8 |   -2228.8 |       3627.5 |      -275   |
| 2021   |      759 |    36.9 |   -4010   |       5720   |      -126.2 |
| 2022   |      805 |    32.8 |   -6916.2 |       9801.2 |      -186.2 |
| 2023   |      896 |    32.9 |   -6658.8 |       8552.5 |      -126.2 |
| 2024   |      815 |    36.4 |   -3287.5 |       5375   |      -143.8 |
| 2025   |      798 |    37.2 |  -11668.8 |      13610   |      -677.5 |
| 2026   |      206 |    39.8 |   -1735   |       3498.8 |      -216.2 |
| Total  |     5358 |    35.7 |  -37445   |      39292.5 |      -677.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 5,358 over 83 months (64.6 a month) |
| Win rate vs breakeven | 35.74% vs 40.47% |
| Average win / loss | +$88 (+1.46R) / -$60 (-1.00R) |
| Largest win / loss | +$500 / -$678 |
| Average risk (stop distance) | $61 |
| Longest losing streak | 29 trades |
| Average hold | 103 minutes |
| Sharpe (trade / year) | -0.079 / -2.22 |
| Sortino (trade / year) | -0.118 / -3.29 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     3539 |  -20753.8 |            -5.86 |       0.35 |
| looked at once the rules were fixed (validation) |     1819 |  -16691.2 |            -9.18 |       0.37 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$37,445 vs worst-case fills (slippage doubled) -$48,718.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
