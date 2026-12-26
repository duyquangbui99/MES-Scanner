# Liquidity sweep reversal

**Rejected** · MES futures · 5,325 trades, 1 contract · backtest

Setup A on 15m bars: sweep of the previous-day or overnight high/low and a close back inside within 3 bars. Stop 1.5 ATR(15m), target 2R, flat by 3 PM CT.

**Why it is rejected**
- discovery expectancy -1.13 pts is not positive
- validation expectancy -1.78 pts is not positive
- validation 99.8% range of expectancy starts at -4.82 pts (must be above zero; 32 rules tried)

| P/L (net of costs) | Win rate | Max drawdown | Profit factor | Expectancy / trade |
|---|---|---|---|---|
| -$35,861 | 36.0% (breakeven 40.5%) | -$37,800 | 0.83 | -$6.73 (-0.11R); 95% range -$10.67 to -$2.79 |

![curve](curve.png)

Live tracking: not started. No live trades yet.

## By year (1 contract)
| year   |   trades |   win_% |   pnl_usd |   max_dd_usd |   worst_usd |
|:-------|---------:|--------:|----------:|-------------:|------------:|
| 2019   |      425 |    39.3 |    -776.2 |       1736.2 |       -87.5 |
| 2020   |      641 |    35.4 |   -2646.2 |       3946.2 |      -275   |
| 2021   |      767 |    37.3 |   -3878.8 |       5677.5 |      -126.2 |
| 2022   |      814 |    33.3 |   -6120   |       9005   |      -186.2 |
| 2023   |      887 |    33.3 |   -6508.8 |       8495   |      -126.2 |
| 2024   |      795 |    36.2 |   -3532.5 |       5156.2 |      -143.8 |
| 2025   |      800 |    37.8 |  -11345   |      13793.8 |      -677.5 |
| 2026   |      196 |    40.8 |   -1053.8 |       2817.5 |      -216.2 |
| Total  |     5325 |    36   |  -35861.2 |      37800   |      -677.5 |

## Backtest summary
| | |
|---|---|
| Trades / months | 5,325 over 83 months (64.2 a month) |
| Win rate vs breakeven | 35.98% vs 40.52% |
| Average win / loss | +$88 (+1.46R) / -$60 (-1.00R) |
| Largest win / loss | +$500 / -$678 |
| Average risk (stop distance) | $61 |
| Longest losing streak | 29 trades |
| Average hold | 104 minutes |
| Sharpe (trade / year) | -0.076 / -2.12 |
| Sortino (trade / year) | -0.113 / -3.16 |

## Data allocation and fill sensitivity
|                                                  |   trades |   pnl_usd |   expectancy_usd |   win_rate |
|:-------------------------------------------------|---------:|----------:|-----------------:|-----------:|
| used to build the rules (discovery)              |     3534 |  -19930   |            -5.64 |       0.35 |
| looked at once the rules were fixed (validation) |     1791 |  -15931.2 |            -8.9  |       0.37 |
| never seen (holdout)                             |        0 |       0   |           nan    |     nan    |

Normal fills -$35,861 vs worst-case fills (slippage doubled) -$47,071.

## Disclosures
- Hypothetical results: simulated on past data with hindsight, with fills assumed at the next minute's open plus slippage. Live results will differ.
- The rules were built and chosen on 2019-05 to 2023-12-31, and checked on 2023-12-31 to 2026-03-24 after being fixed. Many rules were tried; the more tried, the more likely a good-looking one is luck.
- Costs: $2.50 commission per round trip plus one tick of slippage on the entry and on stop and time exits (two ticks in the worst case).
- Signals only: this system never places orders. Futures trading carries a substantial risk of loss.
