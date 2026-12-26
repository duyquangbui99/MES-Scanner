# Opening gap continuation

**Rejected** · MES futures · 431 trades, 1 contract · backtest

15m: session gaps 0.3% or more and the 9:15 CT close is still on the gap side of the open; trade with the gap. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- validation 99.8% range of expectancy starts at -5.37 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| +$2,935 | 40.4% (breakeven 36.5%) | -$885 | 1.18 | +$6.81 (+0.10R); 95% range -$2.03 to +$16.14 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |       36 |    36.1 |      13.8 |        180   |       -87.5 |
| 2020   |       65 |    47.7 |    1575   |        423.8 |      -168.8 |
| 2021   |       64 |    43.8 |     312.5 |        352.5 |       -95   |
| 2022   |       93 |    43   |     723.8 |        558.8 |      -132.5 |
| 2023   |       53 |    34   |    -213.8 |        561.2 |       -90   |
| 2024   |       53 |    39.6 |     727.5 |        297.5 |      -140   |
| 2025   |       56 |    30.4 |    -215   |        885   |      -195   |
| 2026   |       11 |    54.5 |      11.2 |        403.8 |      -253.8 |
| Total  |      431 |    40.4 |    2935   |        885   |      -253.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 431 over 83 months (5.2 a month) |
| Win rate vs breakeven | 40.37% vs 36.45% |
| Average win / loss | +$110 (+1.79R) / -$63 (-1.05R) |
| Largest win / loss | +$510 / -$254 |
| Average risk (stop distance) | $61 |
| Longest losing streak | 8 trades |
| Average hold | 112 minutes |
| Sharpe (trade / year) | 0.069 / 0.55 |
| Sortino (trade / year) | 0.124 / 0.98 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |      311 |   2411.25 |             7.75 |       0.42 |
| looked at once the rules were fixed (validation) |      120 |    523.75 |             4.36 |       0.37 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills +$2,935 vs worst-case fills (slippage doubled) +$1,896.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
