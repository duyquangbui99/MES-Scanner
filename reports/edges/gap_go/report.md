# Opening gap continuation

**Rejected** · MES futures · 429 trades, 1 contract · backtest

15m: session gaps 0.3% or more and the 9:15 CT close is still on the gap side of the open; trade with the gap. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- validation 99.8% range of expectancy starts at -5.46 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| +$3,006 | 40.3% (breakeven 36.3%) | -$885 | 1.19 | +$7.01 (+0.09R); 95% range -$2.14 to +$16.51 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |       36 |    36.1 |      13.8 |        180   |       -87.5 |
| 2020   |       65 |    47.7 |    1575   |        423.8 |      -168.8 |
| 2021   |       63 |    42.9 |     265   |        352.5 |       -95   |
| 2022   |       93 |    43   |     723.8 |        558.8 |      -132.5 |
| 2023   |       53 |    34   |    -213.8 |        561.2 |       -90   |
| 2024   |       53 |    39.6 |     727.5 |        297.5 |      -140   |
| 2025   |       55 |    30.9 |     -96.2 |        885   |      -195   |
| 2026   |       11 |    54.5 |      11.2 |        403.8 |      -253.8 |
| Total  |      429 |    40.3 |    3006.2 |        885   |      -253.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 429 over 83 months (5.2 a month) |
| Win rate vs breakeven | 40.33% vs 36.30% |
| Average win / loss | +$111 (+1.79R) / -$63 (-1.05R) |
| Largest win / loss | +$510 / -$254 |
| Average risk (stop distance) | $61 |
| Longest losing streak | 8 trades |
| Average hold | 113 minutes |
| Sharpe (trade / year) | 0.071 / 0.56 |
| Sortino (trade / year) | 0.128 / 1.01 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      310 |   2363.75 |             7.62 |       0.42 |
| looked at once the rules were fixed (validation) |      119 |    642.5  |             5.4  |       0.37 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills +$3,006 vs worst-case fills (slippage doubled) +$1,969.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
