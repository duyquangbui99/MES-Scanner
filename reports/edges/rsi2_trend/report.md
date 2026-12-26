# RSI(2) trend dip

**Rejected** · MES futures · 6,461 trades, 1 contract · backtest

RSI(2) below 10 (above 90) with the 15m EMA rising (falling) and price on that side of VWAP. Stop 2 ATR, target 0.5R.

**Why it is rejected**
- discovery expectancy -0.93 pts is not positive
- validation expectancy -1.14 pts is not positive
- validation 99.8% range of expectancy starts at -2.17 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$32,229 | 58.1% (breakeven 65.4%) | -$33,522 | 0.73 | -$4.99 (-0.14R); 95% range -$6.36 to -$3.50 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      624 |    49.2 |   -3767.5 |       3767.5 |       -82.5 |
| 2020   |      933 |    61.5 |   -1948.8 |       3147.5 |      -225   |
| 2021   |      994 |    56.1 |   -4090   |       4428.1 |      -131.2 |
| 2022   |      879 |    62.1 |   -4335   |       4535   |      -182.5 |
| 2023   |      951 |    57   |   -6267.5 |       6743.1 |      -140   |
| 2024   |      907 |    54.9 |   -6638.1 |       6786.9 |      -128.8 |
| 2025   |      930 |    61.5 |   -4867.5 |       5566.9 |      -340   |
| 2026   |      243 |    64.6 |    -314.4 |       1693.8 |      -160   |
| Total  |     6461 |    58.1 |  -32228.8 |      33522.5 |      -340   |

## Backtest summary
| | |
|---|---|
| Trades / months | 6,461 over 83 months (77.8 a month) |
| Win rate vs breakeven | 58.10% vs 65.41% |
| Average win / loss | +$24 (+0.42R) / -$45 (-0.91R) |
| Largest win / loss | +$246 / -$340 |
| Average risk (stop distance) | $52 |
| Longest losing streak | 17 trades |
| Average hold | 26 minutes |
| Sharpe (trade / year) | -0.120 / -3.69 |
| Sortino (trade / year) | -0.140 / -4.30 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     4381 |  -20408.8 |            -4.66 |       0.58 |
| looked at once the rules were fixed (validation) |     2080 |  -11820   |            -5.68 |       0.59 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$32,229 vs worst-case fills (slippage doubled) -$44,388.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
