# Liquidity sweep reversal

**Rejected** · MES futures · 8,684 trades, 1 contract · backtest

Previous-day and overnight highs and lows. A 5m bar trades a tick beyond the level and a 5m bar closes back through it within 3 bars. Stop 1.5 ATR, target 2R, 60-minute hold.

**Why it is rejected**
- discovery expectancy -0.86 pts is not positive
- validation expectancy -1.28 pts is not positive
- validation 99.8% range of expectancy starts at -2.64 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$43,516 | 37.7% (breakeven 43.2%) | -$44,254 | 0.80 | -$5.01 (-0.16R); 95% range -$6.90 to -$3.10 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      699 |    35.2 |   -2346.2 |       2693.8 |       -63.8 |
| 2020   |     1034 |    37.7 |   -4511.2 |       4673.8 |      -178.8 |
| 2021   |     1220 |    35.9 |   -8628.8 |       9272.5 |      -101.2 |
| 2022   |     1345 |    39.3 |   -1296.2 |       4183.8 |      -140   |
| 2023   |     1477 |    36.4 |   -8117.5 |       8165   |       -92.5 |
| 2024   |     1264 |    38.2 |   -7991.2 |       8855   |      -101.2 |
| 2025   |     1320 |    40.6 |   -7216.2 |       9333.8 |      -487.5 |
| 2026   |      325 |    36.6 |   -3408.8 |       4151.2 |      -117.5 |
| Total  |     8684 |    37.7 |  -43516.2 |      44253.8 |      -487.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 8,684 over 83 months (104.6 a month) |
| Win rate vs breakeven | 37.74% vs 43.17% |
| Average win / loss | +$52 (+1.18R) / -$40 (-0.97R) |
| Largest win / loss | +$329 / -$488 |
| Average risk (stop distance) | $43 |
| Longest losing streak | 38 trades |
| Average hold | 36 minutes |
| Sharpe (trade / year) | -0.087 / -3.09 |
| Sortino (trade / year) | -0.129 / -4.58 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     5775 |  -24900   |            -4.31 |       0.37 |
| looked at once the rules were fixed (validation) |     2909 |  -18616.2 |            -6.4  |       0.39 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$43,516 vs worst-case fills (slippage doubled) -$65,399.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
