# RSI(2) trend dip

**Rejected** · MES futures · 6,539 trades, 1 contract · backtest

RSI(2) below 10 (above 90) with the 15m EMA rising (falling) and price on that side of VWAP. Stop 2 ATR, target 0.5R.

**Why it is rejected**
- discovery expectancy -0.92 pts is not positive
- validation expectancy -1.11 pts is not positive
- validation 99.8% range of expectancy starts at -2.12 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$32,036 | 58.1% (breakeven 65.4%) | -$33,329 | 0.74 | -$4.90 (-0.14R); 95% range -$6.33 to -$3.50 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      633 |    48.7 |   -3846.9 |       3846.9 |       -82.5 |
| 2020   |      939 |    61.6 |   -1928.8 |       3115   |      -225   |
| 2021   |     1005 |    56.4 |   -3976.9 |       4320.6 |      -131.2 |
| 2022   |      885 |    62.1 |   -4314.4 |       4511.9 |      -182.5 |
| 2023   |      965 |    56.8 |   -6281.9 |       6757.5 |      -140   |
| 2024   |      910 |    54.8 |   -6644.4 |       6793.1 |      -128.8 |
| 2025   |      955 |    61.8 |   -4813.1 |       5498.8 |      -340   |
| 2026   |      247 |    65.2 |    -229.4 |       1608.8 |      -160   |
| Total  |     6539 |    58.1 |  -32035.6 |      33329.4 |      -340   |

## Backtest summary
| | |
|---|---|
| Trades / months | 6,539 over 83 months (78.8 a month) |
| Win rate vs breakeven | 58.13% vs 65.36% |
| Average win / loss | +$23 (+0.42R) / -$44 (-0.91R) |
| Largest win / loss | +$246 / -$340 |
| Average risk (stop distance) | $52 |
| Longest losing streak | 20 trades |
| Average hold | 26 minutes |
| Sharpe (trade / year) | -0.119 / -3.67 |
| Sortino (trade / year) | -0.139 / -4.27 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4427 |  -20348.8 |            -4.6  |       0.58 |
| looked at once the rules were fixed (validation) |     2112 |  -11686.9 |            -5.53 |       0.59 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$32,036 vs worst-case fills (slippage doubled) -$44,357.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
