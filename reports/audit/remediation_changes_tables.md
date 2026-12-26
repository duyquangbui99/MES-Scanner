# Published results before and after the audit remediation

Old: git tag `pre-remediation`. New: this working tree. Points per contract unless stated.

## Edge catalog (MES 2019-05 to 2026-03, net of costs)

Status changes: 0 of 32.

| edge                | trades         |   P/L $ before |   P/L $ after |   PF before |   PF after | status               |
|:--------------------|:---------------|---------------:|--------------:|------------:|-----------:|:---------------------|
| bollinger_fade      | 6696 -> 6661   |         -39519 |        -39496 |        0.72 |       0.72 | Rejected -> Rejected |
| break_retest        | 2366 -> 2359   |         -11160 |        -11230 |        0.81 |       0.81 | Rejected -> Rejected |
| donchian            | 8768 -> 8723   |         -39366 |        -38910 |        0.8  |       0.8  | Rejected -> Rejected |
| ema34_cross         | 4489 -> 4459   |         -21611 |        -21398 |        0.79 |       0.79 | Rejected -> Rejected |
| ema34_pin           | 1826 -> 1816   |         -11045 |        -10920 |        0.74 |       0.74 | Rejected -> Rejected |
| ema34_pullback      | 12594 -> 12509 |         -74202 |        -73792 |        0.75 |       0.75 | Rejected -> Rejected |
| ema_cross           | 5181 -> 5155   |         -25760 |        -25546 |        0.78 |       0.78 | Rejected -> Rejected |
| failed_orb          | 1251 -> 1731   |          -9452 |        -11856 |        0.69 |       0.72 | Rejected -> Rejected |
| first_hour_momentum | 1218 -> 1218   |          -3349 |         -3349 |        0.93 |       0.93 | Rejected -> Rejected |
| gap_fade            | 845 -> 842     |          -3585 |         -3684 |        0.83 |       0.82 | Rejected -> Rejected |
| gap_go              | 431 -> 429     |           2935 |          3006 |        1.18 |       1.19 | Rejected -> Rejected |
| inside_bar          | 6158 -> 6127   |         -42812 |        -42455 |        0.72 |       0.72 | Rejected -> Rejected |
| late_momentum       | 1673 -> 1670   |          -8022 |         -8074 |        0.77 |       0.77 | Rejected -> Rejected |
| nr7_break           | 12309 -> 12232 |         -69000 |        -68083 |        0.74 |       0.75 | Rejected -> Rejected |
| on_break            | 1701 -> 1697   |          -5468 |         -5487 |        0.86 |       0.86 | Rejected -> Rejected |
| orb                 | 1153 -> 2235   |          -2488 |         -8756 |        0.9  |       0.83 | Rejected -> Rejected |
| overnight_drift     | 1664 -> 1664   |           3772 |          3772 |        1.05 |       1.05 | Rejected -> Rejected |
| pd_break            | 1547 -> 1539   |          -6911 |         -7410 |        0.8  |       0.79 | Rejected -> Rejected |
| pin_at_levels       | 2538 -> 2534   |         -18989 |        -19154 |        0.69 |       0.69 | Rejected -> Rejected |
| pullback            | 5456 -> 5424   |         -32124 |        -32194 |        0.75 |       0.75 | Rejected -> Rejected |
| rsi2_trend          | 6539 -> 6461   |         -32036 |        -32229 |        0.74 |       0.73 | Rejected -> Rejected |
| scalp_demo          | 6539 -> 6461   |         -35648 |        -35734 |        0.6  |       0.59 | Rejected -> Rejected |
| slow_ema_cross      | 1913 -> 1904   |          -7431 |         -7319 |        0.9  |       0.9  | Rejected -> Rejected |
| slow_on_break       | 1582 -> 1576   |          -3438 |         -3425 |        0.94 |       0.94 | Rejected -> Rejected |
| slow_orb            | 1105 -> 2089   |           1125 |         -5045 |        1.03 |       0.94 | Rejected -> Rejected |
| slow_pd_break       | 1460 -> 1450   |          -5858 |         -5789 |        0.89 |       0.89 | Rejected -> Rejected |
| slow_pullback       | 4052 -> 4028   |         -28854 |        -28852 |        0.8  |       0.8  | Rejected -> Rejected |
| slow_sweep          | 5358 -> 5325   |         -37445 |        -35861 |        0.82 |       0.83 | Rejected -> Rejected |
| sweep               | 8714 -> 8684   |         -44874 |        -43516 |        0.79 |       0.8  | Rejected -> Rejected |
| trend_day           | 769 -> 767     |          -2788 |         -2716 |        0.91 |       0.91 | Rejected -> Rejected |
| vwap_fade           | 5919 -> 5896   |         -33740 |        -33668 |        0.74 |       0.74 | Rejected -> Rejected |
| vwap_reclaim        | 3235 -> 3223   |         -19332 |        -19261 |        0.75 |       0.75 | Rejected -> Rejected |

## The five trader rules (points, net of slippage, before commission)

|                                            |   net pts/trade before |     after |   trades before |   after  |
|:-------------------------------------------|-----------------------:|----------:|----------------:|---------:|
| ('1 sweep reversal', 'MES')                |              -0.632576 | -0.623678 |            4554 |     4538 |
| ('2 EMA 34 trend pullback', 'MES')         |              -0.791029 | -0.796168 |            4704 |     4684 |
| ('3 VWAP mean reversion', 'MES')           |              -0.848566 | -0.852601 |            2758 |     2747 |
| ('4 FVG retest', 'MES')                    |              -0.593781 | -0.58921  |            7147 |     7118 |
| ('5 previous-day break and retest', 'MES') |              -0.971798 | -1.09151  |            1179 |     1172 |
| ('1 sweep reversal', 'ES')                 |              -0.499286 | -0.510381 |            5253 |     5250 |
| ('2 EMA 34 trend pullback', 'ES')          |              -0.444998 | -0.456215 |            6068 |     6058 |
| ('3 VWAP mean reversion', 'ES')            |              -0.556794 | -0.553739 |            3152 |     3130 |
| ('4 FVG retest', 'ES')                     |              -0.401229 | -0.406872 |            6753 |     6730 |
| ('5 previous-day break and retest', 'ES')  |              -0.505864 | -0.492668 |            1407 |     1398 |

## Rule search, rounds 1-6 (net points per trade)

Largest change in any rule's expectancy: 1.107 pts; rules qualifying before / after: 0 / 0.

|                            |   exp disc before |   after |   exp val before |   after  | qualifies      |   largest change |
|:---------------------------|------------------:|--------:|-----------------:|---------:|:---------------|-----------------:|
| (1, 'orb')                 |            -0.576 |  -0.838 |           -0.136 |   -0.671 | False -> False |            0.535 |
| (1, 'vwap_fade')           |            -1.043 |  -1.043 |           -1.349 |   -1.353 | False -> False |            0.004 |
| (1, 'rsi2_trend')          |            -0.919 |  -0.932 |           -1.107 |   -1.137 | False -> False |            0.03  |
| (1, 'bollinger_fade')      |            -1.174 |  -1.179 |           -1.194 |   -1.2   | False -> False |            0.006 |
| (1, 'donchian')            |            -0.922 |  -0.918 |           -0.847 |   -0.838 | False -> False |            0.009 |
| (2, 'pd_break')            |            -0.889 |  -0.997 |           -0.902 |   -0.892 | False -> False |            0.108 |
| (2, 'ema_cross')           |            -1.046 |  -1.04  |           -0.879 |   -0.882 | False -> False |            0.006 |
| (2, 'inside_bar')          |            -1.19  |  -1.189 |           -1.776 |   -1.766 | False -> False |            0.01  |
| (2, 'failed_orb')          |            -1.44  |  -1.157 |           -1.649 |   -1.804 | False -> False |            0.283 |
| (2, 'gap_fade')            |            -1.092 |  -1.097 |           -0.216 |   -0.298 | False -> False |            0.082 |
| (3, 'late_momentum')       |            -0.832 |  -0.826 |           -1.225 |   -1.264 | False -> False |            0.039 |
| (3, 'on_break')            |            -0.554 |  -0.559 |           -0.812 |   -0.812 | False -> False |            0.005 |
| (3, 'nr7_break')           |            -1.069 |  -1.06  |           -1.237 |   -1.232 | False -> False |            0.009 |
| (3, 'vwap_reclaim')        |            -1.225 |  -1.225 |           -1.133 |   -1.132 | False -> False |            0.001 |
| (3, 'scalp_demo')          |            -1.057 |  -1.066 |           -1.16  |   -1.191 | False -> False |            0.031 |
| (4, 'slow_orb')            |             0.676 |  -0.431 |           -0.726 |   -0.586 | False -> False |            1.107 |
| (4, 'gap_go')              |             1.551 |   1.525 |            0.873 |    1.08  | False -> False |            0.207 |
| (4, 'trend_day')           |            -0.445 |  -0.468 |           -1.234 |   -1.145 | False -> False |            0.089 |
| (4, 'slow_pullback')       |            -1.099 |  -1.104 |           -2.094 |   -2.109 | False -> False |            0.015 |
| (4, 'slow_sweep')          |            -1.173 |  -1.128 |           -1.835 |   -1.779 | False -> False |            0.056 |
| (5, 'slow_on_break')       |             0.184 |   0.188 |           -1.606 |   -1.606 | False -> False |            0.004 |
| (5, 'slow_pd_break')       |            -0.373 |  -0.341 |           -1.693 |   -1.743 | False -> False |            0.05  |
| (5, 'slow_ema_cross')      |            -1.119 |  -1.112 |           -0.096 |   -0.083 | False -> False |            0.013 |
| (5, 'first_hour_momentum') |            -0.35  |  -0.35  |           -0.941 |   -0.941 | False -> False |            0     |
| (5, 'overnight_drift')     |             0.122 |   0.122 |            1.142 |    1.142 | False -> False |            0     |
| (6, 'ema34_pullback')      |            -1.316 |  -1.316 |           -0.89  |   -0.893 | False -> False |            0.003 |
| (6, 'ema34_cross')         |            -0.863 |  -0.858 |           -1.172 |   -1.172 | False -> False |            0.005 |
| (6, 'ema34_pin')           |            -1.335 |  -1.334 |           -0.979 |   -0.957 | False -> False |            0.022 |
| (6, 'pin_at_levels')       |            -1.332 |  -1.353 |           -1.821 |   -1.828 | False -> False |            0.021 |
| (6, 'break_retest')        |            -0.997 |  -1.008 |           -0.84  |   -0.845 | False -> False |            0.011 |

## ES 2010-19 retest of the four closest candidates

| rule            |   ES net before |   after |   ES trades before |   after  | confirmed      |
|:----------------|----------------:|--------:|-------------------:|---------:|:---------------|
| gap_go          |          -0.41  |  -0.553 |                479 |      478 | False -> False |
| slow_orb        |          -0.401 |  -0.449 |               1493 |     2608 | False -> False |
| overnight_drift |           0.113 |   0.186 |               2157 |     2157 | False -> False |
| daily_gap_fade  |          -0.626 |  -0.537 |               2168 |     2169 | False -> False |

## Daily study (net points per day)

| test                      |   net pts/day before |   after |
|:--------------------------|---------------------:|--------:|
| rth: always long          |               -0.035 |  -0.035 |
| rth: ridge                |               -1.446 |  -1.446 |
| rth: logit                |               -0.384 |  -0.384 |
| rth: gap_fade             |                1.741 |   1.741 |
| rth: gap_go               |               -3.731 |  -3.731 |
| rth: on_momentum          |               -3.955 |  -3.955 |
| overnight: always long    |               -0.623 |  -0.623 |
| overnight: ridge          |               -1.964 |  -1.964 |
| overnight: logit          |               -1.328 |  -1.328 |
| overnight: after_down_day |               -0.924 |  -0.924 |

## Event research: tests significant before and after

Verdict before: - behaviours discovered / replicated / confirmed: 1 / 0 / 0 of 88 tests / - tradable results positive after costs with the range above zero in all three periods: 0 of 88 / - candidates for a strategy: none

Verdict after: - behaviours discovered / replicated / confirmed: 3 / 0 / 0 of 88 tests / - tradable results positive after costs with the range above zero in all three periods: 0 of 88 / - candidates for a strategy: none

|                                 |   p<0.05 before |   after |   q<0.05 before |   after  |
|:--------------------------------|----------------:|--------:|----------------:|---------:|
| ('ES 2010-19', 'behaviour')     |              10 |      12 |               0 |        3 |
| ('ES 2010-19', 'tradable')      |              88 |      88 |              88 |       88 |
| ('MES discovery', 'behaviour')  |              14 |      17 |               1 |        3 |
| ('MES discovery', 'tradable')   |              68 |      70 |              66 |       67 |
| ('MES validation', 'behaviour') |               0 |       0 |               0 |        0 |
| ('MES validation', 'tradable')  |              45 |      52 |              41 |       45 |

## Event research: the ten behaviour effects that moved most

Median absolute change of a behaviour effect: 0.0063; of a tradable result: 0.0066.

|                                                        |   mean_old |   mean_new |   p_old |   p_new |
|:-------------------------------------------------------|-----------:|-----------:|--------:|--------:|
| ('MES discovery', 'opening_range_breakout', 'ret_60')  |     0.6857 |    -0.0618 |  0.19   |  0.8683 |
| ('MES validation', 'opening_range_breakout', 'ret_30') |     1.1759 |     0.719  |  0.2334 |  0.1305 |
| ('MES validation', 'opening_range_breakout', 'ret_5')  |     0.251  |    -0.0649 |  0.3574 |  0.7408 |
| ('MES validation', 'opening_range_breakout', 'ret_60') |     1.4746 |     1.1596 |  0.2369 |  0.072  |
| ('MES validation', 'opening_range_breakout', 'ret_3')  |     0.3996 |     0.104  |  0.2189 |  0.6053 |
| ('MES discovery', 'prior_day_break_retest', 'ret_60')  |    -0.4184 |    -0.6826 |  0.3994 |  0.1865 |
| ('MES discovery', 'opening_range_breakout', 'ret_30')  |     0.0975 |    -0.16   |  0.7658 |  0.5214 |
| ('MES validation', 'prior_day_break_retest', 'ret_60') |     0.6707 |     0.4585 |  0.4294 |  0.5754 |
| ('MES discovery', 'prior_day_break_retest', 'ret_30')  |    -0.4242 |    -0.6151 |  0.2014 |  0.0905 |
| ('MES discovery', 'opening_range_breakout', 'ret_10')  |    -0.2921 |    -0.1021 |  0.1845 |  0.4479 |

## Baseline backtest with the news filter (reports/baseline_news/report.md)

Before:
```
n=14,170  win 36.8%  avg win +10.29  avg loss -7.72  expectancy -1.087 pts  PF 0.78  total -15,400 pts  maxDD 15710 pts  losing streak 32  target/stop/timeout 14%/51%/35%
n=5,456  win 35.5%  avg win +10.04  avg loss -7.36  expectancy -1.178 pts  PF 0.75  total -6,425 pts  maxDD 6824 pts  losing streak 32  target/stop/timeout 14%/53%/33%
n=8,714  win 37.6%  avg win +10.44  avg loss -7.95  expectancy -1.030 pts  PF 0.79  total -8,975 pts  maxDD 9123 pts  losing streak 38  target/stop/timeout 15%/49%/36%
95% range of expectancy (resampled by day): -1.349 to -0.838 pts
n=4,019  win 35.1%  avg win +9.70  avg loss -6.79  expectancy -1.005 pts  PF 0.77  total -4,038 pts  maxDD 4178 pts  losing streak 19  target/stop/timeout 18%/55%/27%
95% range of expectancy (taken, resampled by day): -1.274 to -0.720 pts
- net expectancy no worse than -0.5 pts/trade: all -1.087, taken -1.005 -> FAIL
```
After:
```
n=14,108  win 36.9%  avg win +10.32  avg loss -7.74  expectancy -1.073 pts  PF 0.78  total -15,142 pts  maxDD 15452 pts  losing streak 32  target/stop/timeout 14%/51%/35%
n=5,424  win 35.6%  avg win +10.04  avg loss -7.40  expectancy -1.187 pts  PF 0.75  total -6,439 pts  maxDD 6838 pts  losing streak 29  target/stop/timeout 14%/53%/33%
n=8,684  win 37.7%  avg win +10.49  avg loss -7.96  expectancy -1.002 pts  PF 0.80  total -8,703 pts  maxDD 8851 pts  losing streak 38  target/stop/timeout 15%/49%/36%
95% range of expectancy (resampled by day): -1.331 to -0.821 pts
n=3,996  win 35.1%  avg win +9.72  avg loss -6.81  expectancy -1.015 pts  PF 0.77  total -4,056 pts  maxDD 4198 pts  losing streak 19  target/stop/timeout 18%/55%/27%
95% range of expectancy (taken, resampled by day): -1.294 to -0.737 pts
- net expectancy no worse than -0.5 pts/trade: all -1.073, taken -1.015 -> FAIL
```
