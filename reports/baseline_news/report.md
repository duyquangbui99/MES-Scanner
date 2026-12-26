# Baseline backtest: MES, 2019-05-07 to 2026-03-24 (development data)

config `308c8b800da2` | news filter ON (277 windows) | degraded days excluded | holdout untouched

## Setups found
- 14,177 signals in the entry window (8,719 sweep, 5,458 pullback); 14,170 had an entry bar and a valid stop

## Every setup, each simulated alone (these are the Phase 2 labels)
```
n=14,170  win 36.8%  avg win +10.29  avg loss -7.72  expectancy -1.087 pts  PF 0.78  total -15,400 pts  maxDD 15710 pts  losing streak 32  target/stop/timeout 14%/51%/35%
```
pullback:
```
n=5,456  win 35.5%  avg win +10.04  avg loss -7.36  expectancy -1.178 pts  PF 0.75  total -6,425 pts  maxDD 6824 pts  losing streak 32  target/stop/timeout 14%/53%/33%
```
sweep:
```
n=8,714  win 37.6%  avg win +10.44  avg loss -7.95  expectancy -1.030 pts  PF 0.79  total -8,975 pts  maxDD 9123 pts  losing streak 38  target/stop/timeout 15%/49%/36%
```
95% range of expectancy (resampled by day): -1.349 to -0.838 pts

## Taken trades (one position at a time, risk limits, sizing)
skipped: {'busy': 5032, 'max_trades': 3760, 'too_wide': 1217, 'news': 142}
```
n=4,019  win 35.1%  avg win +9.70  avg loss -6.79  expectancy -1.005 pts  PF 0.77  total -4,038 pts  maxDD 4178 pts  losing streak 19  target/stop/timeout 18%/55%/27%
```
net P&L with sizing: $-34,021 over 4,019 trades

95% range of expectancy (taken, resampled by day): -1.274 to -0.720 pts

## Slippage doubled (2 ticks each way instead of 1)
```
all setups: n=14,170  win 34.4%  avg win +10.41  avg loss -7.89  expectancy -1.585 pts  PF 0.69  total -22,454 pts  maxDD 22623 pts  losing streak 32  target/stop/timeout 13%/53%/34%
taken:      n=4,034  win 32.7%  avg win +9.89  avg loss -6.97  expectancy -1.464 pts  PF 0.69  total -5,905 pts  maxDD 6032 pts  losing streak 22  target/stop/timeout 17%/57%/25%
```

## Random entries, same exits, same half-hour of the day, same direction
- 30 repetitions; mean net points per trade: random -1.057 (sd 0.112, range -1.273 to -0.855); setups -1.087
- repetitions that beat the setups: 60%
- pullback: random -1.038, setup -1.178, repetitions beating the setup 80%
- sweep: random -1.068, setup -1.030, repetitions beating the setup 40%

## Taken trades by year
|   year |   trades |   win_rate |   expectancy |   profit_factor |   total |
|-------:|---------:|-----------:|-------------:|----------------:|--------:|
|   2019 |      380 |      0.345 |       -0.749 |           0.702 | -284.75 |
|   2020 |      569 |      0.341 |       -0.969 |           0.758 | -551.25 |
|   2021 |      595 |      0.334 |       -1.354 |           0.653 | -805.75 |
|   2022 |      555 |      0.378 |       -0.319 |           0.944 | -177    |
|   2023 |      640 |      0.35  |       -1.053 |           0.746 | -673.75 |
|   2024 |      620 |      0.35  |       -1.288 |           0.713 | -798.5  |
|   2025 |      555 |      0.351 |       -1.174 |           0.779 | -651.5  |
|   2026 |      105 |      0.371 |       -0.912 |           0.849 |  -95.75 |

## Taken trades by setup
| setup    |   trades |   win_rate |   expectancy |   profit_factor |    total |
|:---------|---------:|-----------:|-------------:|----------------:|---------:|
| pullback |     1687 |      0.339 |       -1.087 |           0.749 | -1833    |
| sweep    |     2332 |      0.359 |       -0.946 |           0.788 | -2205.25 |

## Taken trades by direction
| direction   |   trades |   win_rate |   expectancy |   profit_factor |    total |
|:------------|---------:|-----------:|-------------:|----------------:|---------:|
| long        |     2106 |      0.358 |       -1.099 |           0.754 | -2315.25 |
| short       |     1913 |      0.342 |       -0.901 |           0.792 | -1723    |

## Taken trades by setup x direction
|                       |   trades |   win_rate |   expectancy |   profit_factor |    total |
|:----------------------|---------:|-----------:|-------------:|----------------:|---------:|
| ('pullback', 'long')  |      979 |      0.342 |       -1.118 |           0.732 | -1095    |
| ('pullback', 'short') |      708 |      0.335 |       -1.042 |           0.771 |  -738    |
| ('sweep', 'long')     |     1127 |      0.373 |       -1.083 |           0.772 | -1220.25 |
| ('sweep', 'short')    |     1205 |      0.346 |       -0.817 |           0.805 |  -985    |

## Taken trades by entry time (CT)
| half-hour   |   trades |   win_rate |   expectancy |   profit_factor |    total |
|:------------|---------:|-----------:|-------------:|----------------:|---------:|
| 08:30       |     1448 |      0.315 |       -0.838 |           0.811 | -1214    |
| 09:00       |      719 |      0.38  |       -0.784 |           0.836 |  -564    |
| 09:30       |      432 |      0.361 |       -1.374 |           0.694 |  -593.5  |
| 10:00       |      329 |      0.401 |       -0.94  |           0.767 |  -309.25 |
| 10:30       |      275 |      0.404 |       -0.764 |           0.803 |  -210    |
| 11:00       |      221 |      0.412 |       -0.56  |           0.848 |  -123.75 |
| 11:30       |      166 |      0.313 |       -1.164 |           0.724 |  -193.25 |
| 12:00       |      137 |      0.321 |       -1.277 |           0.699 |  -175    |
| 12:30       |      117 |      0.291 |       -2.231 |           0.531 |  -261    |
| 13:00       |      104 |      0.356 |       -2.091 |           0.558 |  -217.5  |
| 13:30       |       71 |      0.324 |       -2.493 |           0.526 |  -177    |

## Rolls
31 contract rolls; trades close the same trading day, so none straddles a roll.

## Gate
- at least 1,000 labeled setups: 14,170 -> PASS
- net expectancy no worse than -0.5 pts/trade: all -1.087, taken -1.005 -> FAIL
- result: **FAIL**