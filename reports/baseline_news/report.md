# Baseline backtest: MES, 2019-05-07 to 2026-03-24 (development data)

config `308c8b800da2` | news filter ON (277 windows) | degraded days excluded | holdout untouched

## Setups found
- 14,108 signals in the entry window (8,684 sweep, 5,424 pullback); 14,108 had an entry bar and a valid stop

## Every setup, each simulated alone (these are the Phase 2 labels)
```
n=14,108  win 36.9%  avg win +10.32  avg loss -7.74  expectancy -1.073 pts  PF 0.78  total -15,142 pts  maxDD 15452 pts  losing streak 32  target/stop/timeout 14%/51%/35%
```
pullback:
```
n=5,424  win 35.6%  avg win +10.04  avg loss -7.40  expectancy -1.187 pts  PF 0.75  total -6,439 pts  maxDD 6838 pts  losing streak 29  target/stop/timeout 14%/53%/33%
```
sweep:
```
n=8,684  win 37.7%  avg win +10.49  avg loss -7.96  expectancy -1.002 pts  PF 0.80  total -8,703 pts  maxDD 8851 pts  losing streak 38  target/stop/timeout 15%/49%/36%
```
95% range of expectancy (resampled by day): -1.331 to -0.821 pts

## Taken trades (one position at a time, risk limits, sizing)
skipped: {'busy': 4992, 'max_trades': 3769, 'too_wide': 1209, 'news': 142}
```
n=3,996  win 35.1%  avg win +9.72  avg loss -6.81  expectancy -1.015 pts  PF 0.77  total -4,056 pts  maxDD 4198 pts  losing streak 19  target/stop/timeout 18%/55%/27%
```
net P&L with sizing: $-34,046 over 3,996 trades

95% range of expectancy (taken, resampled by day): -1.294 to -0.737 pts

## Slippage doubled (2 ticks each way instead of 1)
```
all setups: n=14,108  win 34.5%  avg win +10.44  avg loss -7.91  expectancy -1.574 pts  PF 0.70  total -22,212 pts  maxDD 22382 pts  losing streak 32  target/stop/timeout 13%/53%/34%
taken:      n=4,012  win 32.7%  avg win +9.91  avg loss -7.00  expectancy -1.471 pts  PF 0.69  total -5,901 pts  maxDD 6028 pts  losing streak 22  target/stop/timeout 17%/57%/25%
```

## Random entries, same exits, same half-hour of the day, same direction
- 30 repetitions; mean net points per trade: random -1.043 (sd 0.070, range -1.214 to -0.879); setups -1.073
- repetitions that beat the setups: 63%
- pullback: random -1.003, setup -1.187, repetitions beating the setup 93%
- sweep: random -1.068, setup -1.002, repetitions beating the setup 20%

## Taken trades by year
|   year |   trades |   win_rate |   expectancy |   profit_factor |   total |
|-------:|---------:|-----------:|-------------:|----------------:|--------:|
|   2019 |      379 |      0.343 |       -0.767 |           0.697 | -290.75 |
|   2020 |      562 |      0.343 |       -0.927 |           0.77  | -521    |
|   2021 |      596 |      0.329 |       -1.436 |           0.637 | -855.75 |
|   2022 |      548 |      0.38  |       -0.313 |           0.945 | -171.5  |
|   2023 |      639 |      0.354 |       -1.007 |           0.755 | -643.75 |
|   2024 |      617 |      0.353 |       -1.234 |           0.725 | -761.5  |
|   2025 |      551 |      0.347 |       -1.327 |           0.753 | -731    |
|   2026 |      104 |      0.375 |       -0.781 |           0.869 |  -81.25 |

## Taken trades by setup
| setup    |   trades |   win_rate |   expectancy |   profit_factor |    total |
|:---------|---------:|-----------:|-------------:|----------------:|---------:|
| pullback |     1669 |      0.338 |       -1.147 |           0.737 | -1913.75 |
| sweep    |     2327 |      0.36  |       -0.921 |           0.794 | -2142.75 |

## Taken trades by direction
| direction   |   trades |   win_rate |   expectancy |   profit_factor |   total |
|:------------|---------:|-----------:|-------------:|----------------:|--------:|
| long        |     2088 |      0.357 |       -1.129 |           0.75  | -2356.5 |
| short       |     1908 |      0.343 |       -0.891 |           0.794 | -1700   |

## Taken trades by setup x direction
|                       |   trades |   win_rate |   expectancy |   profit_factor |    total |
|:----------------------|---------:|-----------:|-------------:|----------------:|---------:|
| ('pullback', 'long')  |      966 |      0.341 |       -1.19  |           0.717 | -1149.75 |
| ('pullback', 'short') |      703 |      0.334 |       -1.087 |           0.762 |  -764    |
| ('sweep', 'long')     |     1122 |      0.372 |       -1.076 |           0.775 | -1206.75 |
| ('sweep', 'short')    |     1205 |      0.349 |       -0.777 |           0.814 |  -936    |

## Taken trades by entry time (CT)
| half-hour   |   trades |   win_rate |   expectancy |   profit_factor |    total |
|:------------|---------:|-----------:|-------------:|----------------:|---------:|
| 08:30       |     1445 |      0.315 |       -0.824 |           0.814 | -1190    |
| 09:00       |      722 |      0.378 |       -0.806 |           0.832 |  -581.75 |
| 09:30       |      433 |      0.363 |       -1.361 |           0.698 |  -589.25 |
| 10:00       |      332 |      0.386 |       -1.127 |           0.726 |  -374    |
| 10:30       |      275 |      0.415 |       -0.506 |           0.867 |  -139.25 |
| 11:00       |      212 |      0.429 |       -0.459 |           0.877 |   -97.25 |
| 11:30       |      154 |      0.318 |       -1.33  |           0.702 |  -204.75 |
| 12:00       |      136 |      0.331 |       -1.226 |           0.71  |  -166.75 |
| 12:30       |      116 |      0.276 |       -2.679 |           0.446 |  -310.75 |
| 13:00       |      103 |      0.35  |       -2.075 |           0.561 |  -213.75 |
| 13:30       |       68 |      0.309 |       -2.779 |           0.477 |  -189    |

## Rolls
31 contract rolls; trades close the same trading day, so none straddles a roll.

## Gate
- at least 1,000 labeled setups: 14,108 -> PASS
- net expectancy no worse than -0.5 pts/trade: all -1.073, taken -1.015 -> FAIL
- result: **FAIL**