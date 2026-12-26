# Pin bar at key levels

**Rejected** · MES futures · 2,534 trades, 1 contract · backtest

A pin bar rejecting the previous-day low/high, overnight low/high or session VWAP during RTH. Stop 1.5 ATR, target 2R, 60-minute hold.

**Why it is rejected**
- discovery expectancy -1.35 pts is not positive
- validation expectancy -1.83 pts is not positive
- validation 99.8% range of expectancy starts at -3.65 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$19,154 | 35.8% (breakeven 44.7%) | -$19,289 | 0.69 | -$7.56 (-0.22R); 95% range -$9.84 to -$5.37 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      289 |    38.8 |    -890   |        921.2 |       -62.5 |
| 2020   |      310 |    34.2 |   -2438.8 |       2440   |      -178.8 |
| 2021   |      359 |    35.1 |   -2102.5 |       2305   |       -87.5 |
| 2022   |      310 |    32.6 |   -3978.8 |       3983.8 |      -130   |
| 2023   |      418 |    37.8 |   -1995   |       2818.8 |       -92.5 |
| 2024   |      416 |    37.3 |   -1642.5 |       2102.5 |       -90   |
| 2025   |      361 |    33.5 |   -5925   |       6426.2 |      -478.8 |
| 2026   |       71 |    40.8 |    -181.2 |        582.5 |      -116.2 |
| Total  |     2534 |    35.8 |  -19153.8 |      19288.8 |      -478.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 2,534 over 83 months (30.5 a month) |
| Win rate vs breakeven | 35.83% vs 44.75% |
| Average win / loss | +$47 (+1.17R) / -$38 (-0.99R) |
| Largest win / loss | +$328 / -$479 |
| Average risk (stop distance) | $39 |
| Longest losing streak | 15 trades |
| Average hold | 35 minutes |
| Sharpe (trade / year) | -0.141 / -2.71 |
| Sortino (trade / year) | -0.192 / -3.68 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1686 | -11405    |            -6.76 |       0.36 |
| looked at once the rules were fixed (validation) |      848 |  -7748.75 |            -9.14 |       0.36 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$19,154 vs worst-case fills (slippage doubled) -$25,488.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
