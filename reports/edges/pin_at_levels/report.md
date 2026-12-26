# Pin bar at key levels

**Rejected** · MES futures · 2,538 trades, 1 contract · backtest

A pin bar rejecting the previous-day low/high, overnight low/high or session VWAP during RTH. Stop 1.5 ATR, target 2R, 60-minute hold.

**Why it is rejected**
- discovery expectancy -1.33 pts is not positive
- validation expectancy -1.82 pts is not positive
- validation 99.8% range of expectancy starts at -3.57 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$18,989 | 35.9% (breakeven 44.8%) | -$19,124 | 0.69 | -$7.48 (-0.22R); 95% range -$9.70 to -$5.33 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      290 |    38.6 |    -900   |        931.2 |       -62.5 |
| 2020   |      310 |    34.5 |   -2398.8 |       2412.5 |      -178.8 |
| 2021   |      359 |    35.4 |   -1956.2 |       2271.2 |       -87.5 |
| 2022   |      309 |    32.7 |   -3896.2 |       3901.2 |      -130   |
| 2023   |      417 |    37.6 |   -2071.2 |       2895   |       -92.5 |
| 2024   |      419 |    37.5 |   -1571.2 |       2021.2 |       -90   |
| 2025   |      362 |    33.7 |   -5923.8 |       6366.2 |      -478.8 |
| 2026   |       72 |    40.3 |    -271.2 |        672.5 |      -116.2 |
| Total  |     2538 |    35.9 |  -18988.8 |      19123.8 |      -478.8 |

## Backtest summary
| | |
|---|---|
| Trades / months | 2,538 over 83 months (30.6 a month) |
| Win rate vs breakeven | 35.93% vs 44.76% |
| Average win / loss | +$47 (+1.18R) / -$38 (-1.00R) |
| Largest win / loss | +$328 / -$479 |
| Average risk (stop distance) | $39 |
| Longest losing streak | 15 trades |
| Average hold | 35 minutes |
| Sharpe (trade / year) | -0.140 / -2.68 |
| Sortino (trade / year) | -0.190 / -3.64 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     1685 | -11222.5  |            -6.66 |       0.36 |
| looked at once the rules were fixed (validation) |      853 |  -7766.25 |            -9.1  |       0.36 |
| never seen (holdout)                             |        0 |      0    |           nan    |     nan    |

Normal fills -$18,989 vs worst-case fills (slippage doubled) -$25,326.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
