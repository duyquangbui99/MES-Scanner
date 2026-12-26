# Event research: eight events, matched random baselines, three periods

**Assumption to check:** the request referred to 'the eight market events listed above' but the list did not arrive with the message. The eight are the five patterns specified earlier (sweep reversal, EMA 34 pullback, VWAP band rejection, FVG retest, previous-day break and retest) plus the opening-range breakout, the opening gap (>= 0.3%) and the thrust bar. Events are a registry in `quant/events.py`: replace any of them and rerun.

Baseline: random 5-minute closes in the same half-hour, relative-ATR decile (three buckets where a decile has under 30) and 15m trend sign, EXCLUDING the event's own bars; 95% ranges and p-values resample whole weeks. Entry reference: the open of the 1-minute bar after the event candle closes; decisions 8:30-14:00 CT (earlier on early-close days). Costs: 0.50 pt slippage round trip (1 tick each way), commission shown separately (0.5 pt for MES). Points per contract. code `5bd907adb0`, config `20ef5c56929c`. MES holdout (after 2026-03-24) never loaded.

## Events found

| event                  |   MES discovery |   MES validation |   ES 2010-19 |
|:-----------------------|----------------:|-----------------:|-------------:|
| ema34_pullback         |            8134 |             3867 |        16782 |
| fvg_retest             |            6422 |             3050 |         8976 |
| opening_gap            |             639 |              250 |          962 |
| opening_range_breakout |            1465 |              722 |         2785 |
| prior_day_break_retest |            1132 |              561 |         2007 |
| sweep_reversal         |            5549 |             2792 |         9611 |
| thrust_bar             |             589 |              333 |         1185 |
| vwap_band_rejection    |            4142 |             2390 |         8792 |

Candidate random entries per period: MES discovery 75,701, MES validation 36,219, ES 2010-19 144,664.

## Multiple-testing accounting

| period         | family    |   tests |   expected p<0.05 by chance |   observed p<0.05 |   q<0.05 |
|:---------------|:----------|--------:|----------------------------:|------------------:|---------:|
| MES discovery  | behaviour |      88 |                         4.4 |                17 |        3 |
| MES discovery  | tradable  |      88 |                         4.4 |                70 |       67 |
| MES validation | behaviour |      88 |                         4.4 |                 0 |        0 |
| MES validation | tradable  |      88 |                         4.4 |                52 |       45 |
| ES 2010-19     | behaviour |      88 |                         4.4 |                12 |        3 |
| ES 2010-19     | tradable  |      88 |                         4.4 |                88 |       88 |

Every test is two-sided. Breakdown cells (536) are exploratory and are not counted as evidence.

## Behaviour: does the event move price differently from a matched random entry? (effect = event minus baseline, directional points; first-passage effect = change in P(+X first) - P(-X first))

discovered (q<0.05): 3 of 88; replicated in validation: 0; confirmed on ES: 0

Smallest discovery p-values:
|                                     |   n(disc) |   effect(disc) |   p(disc) |   q(disc) |   effect(val) |   p(val) |   effect(ES) |   p(ES) | discovered   | replicated   | confirmed   |
|:------------------------------------|----------:|---------------:|----------:|----------:|--------------:|---------:|-------------:|--------:|:-------------|:-------------|:------------|
| ('opening_range_breakout', 'fp_2')  |      1465 |        -0.118  |    0.0005 |    0.0147 |       -0.0231 |   0.5334 |      -0.0119 |  0.5029 | True         | False        | False       |
| ('opening_gap', 'ret_5')            |       639 |        -0.7198 |    0.0005 |    0.0147 |        0.0673 |   0.8773 |      -0.0537 |  0.4634 | True         | False        | False       |
| ('opening_gap', 'ret_3')            |       639 |        -0.6928 |    0.0005 |    0.0147 |       -0.1157 |   0.7278 |      -0.0102 |  0.8398 | True         | False        | False       |
| ('ema34_pullback', 'fp_2')          |      8134 |        -0.038  |    0.004  |    0.066  |       -0.0006 |   0.9793 |      -0.0123 |  0.2109 | False        | False        | False       |
| ('opening_gap', 'fp_5')             |       639 |        -0.1123 |    0.0045 |    0.066  |       -0.0244 |   0.6988 |      -0.055  |  0.027  | False        | False        | False       |
| ('opening_gap', 'ret_10')           |       639 |        -0.8495 |    0.0045 |    0.066  |       -0.3418 |   0.7083 |      -0.032  |  0.7428 | False        | False        | False       |
| ('ema34_pullback', 'fp_5')          |      8134 |        -0.0372 |    0.006  |    0.0754 |       -0.0086 |   0.6433 |      -0.0102 |  0.172  | False        | False        | False       |
| ('ema34_pullback', 'ret_5')         |      8134 |        -0.1254 |    0.0085 |    0.0935 |       -0.0939 |   0.3274 |      -0.0143 |  0.2054 | False        | False        | False       |
| ('ema34_pullback', 'ret_10')        |      8134 |        -0.1782 |    0.0115 |    0.1124 |       -0.0359 |   0.8038 |      -0.0291 |  0.1095 | False        | False        | False       |
| ('vwap_band_rejection', 'fp_2')     |      4142 |        -0.0423 |    0.02   |    0.172  |        0.0032 |   0.9113 |       0.0255 |  0.048  | False        | False        | False       |
| ('ema34_pullback', 'ret_30')        |      8134 |        -0.3222 |    0.0215 |    0.172  |       -0.1591 |   0.5304 |      -0.0178 |  0.6053 | False        | False        | False       |
| ('thrust_bar', 'fp_20')             |       589 |         0.0561 |    0.0275 |    0.1785 |        0.0295 |   0.4674 |      -0.0044 |  0.3874 | False        | False        | False       |
| ('fvg_retest', 'fp_2')              |      6422 |         0.0269 |    0.0295 |    0.1785 |       -0.0113 |   0.5074 |      -0.0028 |  0.7963 | False        | False        | False       |
| ('fvg_retest', 'fp_5')              |      6422 |         0.0256 |    0.031  |    0.1785 |       -0.0023 |   0.9013 |       0.0243 |  0.0025 | False        | False        | False       |
| ('opening_range_breakout', 'ret_1') |      1465 |        -0.1201 |    0.0325 |    0.1785 |        0.1576 |   0.0515 |       0.0576 |  0.0015 | False        | False        | False       |

## Tradable outcomes after slippage (net points per trade; lo = 95% range's lower end; a time exit after h minutes, or a +/-X bracket)

positive after slippage in all three periods: 0 of 88; with the 95% range above zero in all three: 0. Subtract 0.5 pt more for MES commission.

Best discovery results:
|                                          |   net(disc) |   lo(disc) |   net(val) |   lo(val) |   net(ES) |   lo(ES) | positive in all three   | CI above 0 in all three   |
|:-----------------------------------------|------------:|-----------:|-----------:|----------:|----------:|---------:|:------------------------|:--------------------------|
| ('thrust_bar', 'net_brk_20')             |       0.526 |     -0.555 |     -0.572 |    -2.235 |    -0.784 |   -1.139 | False                   | False                     |
| ('thrust_bar', 'net_ret_60')             |       0.428 |     -1.58  |      2.459 |    -1.386 |    -0.759 |   -1.146 | False                   | False                     |
| ('thrust_bar', 'net_ret_30')             |      -0.09  |     -1.299 |      1.426 |    -1.757 |    -0.539 |   -0.831 | False                   | False                     |
| ('thrust_bar', 'net_brk_10')             |      -0.157 |     -0.873 |     -1.429 |    -2.368 |    -0.553 |   -0.83  | False                   | False                     |
| ('sweep_reversal', 'net_ret_30')         |      -0.217 |     -0.536 |     -0.848 |    -1.717 |    -0.529 |   -0.635 | False                   | False                     |
| ('opening_gap', 'net_brk_20')            |      -0.288 |     -1.157 |     -1.736 |    -3.9   |    -0.841 |   -1.248 | False                   | False                     |
| ('fvg_retest', 'net_brk_20')             |      -0.293 |     -0.577 |     -0.479 |    -0.913 |    -0.382 |   -0.496 | False                   | False                     |
| ('opening_range_breakout', 'net_brk_10') |      -0.304 |     -0.722 |      0.02  |    -0.62  |    -0.601 |   -0.761 | False                   | False                     |
| ('vwap_band_rejection', 'net_ret_30')    |      -0.308 |     -0.721 |     -0.909 |    -1.793 |    -0.343 |   -0.442 | False                   | False                     |
| ('sweep_reversal', 'net_ret_60')         |      -0.33  |     -0.84  |     -0.208 |    -1.271 |    -0.522 |   -0.676 | False                   | False                     |
| ('fvg_retest', 'net_brk_5')              |      -0.355 |     -0.47  |     -0.533 |    -0.699 |    -0.428 |   -0.509 | False                   | False                     |
| ('fvg_retest', 'net_brk_10')             |      -0.36  |     -0.561 |     -0.309 |    -0.569 |    -0.423 |   -0.523 | False                   | False                     |

## Against 200 matched random-entry draws (discovery period; directional points)
| event                  |   horizon |   events |   event mean |   random mean |   random sd |   percentile vs random |
|:-----------------------|----------:|---------:|-------------:|--------------:|------------:|-----------------------:|
| ema34_pullback         |         5 |     8134 |       -0.108 |         0.018 |       0.043 |                  0     |
| ema34_pullback         |        15 |     8134 |       -0.094 |         0.043 |       0.07  |                  0.01  |
| ema34_pullback         |        30 |     8134 |       -0.21  |         0.107 |       0.098 |                  0     |
| ema34_pullback         |        60 |     8134 |       -0.107 |         0.199 |       0.138 |                  0.015 |
| fvg_retest             |         5 |     6422 |        0.056 |         0.004 |       0.047 |                  0.865 |
| fvg_retest             |        15 |     6422 |        0.076 |         0.012 |       0.085 |                  0.775 |
| fvg_retest             |        30 |     6422 |        0.023 |         0.051 |       0.115 |                  0.41  |
| fvg_retest             |        60 |     6422 |        0.067 |         0.066 |       0.151 |                  0.51  |
| opening_gap            |         5 |      639 |       -0.691 |         0.026 |       0.209 |                  0     |
| opening_gap            |        15 |      639 |       -0.063 |        -0.005 |       0.32  |                  0.43  |
| opening_gap            |        30 |      639 |       -0.051 |        -0.026 |       0.452 |                  0.475 |
| opening_gap            |        60 |      639 |        0.088 |        -0.113 |       0.603 |                  0.635 |
| opening_range_breakout |         5 |     1465 |       -0.132 |         0.01  |       0.115 |                  0.115 |
| opening_range_breakout |        15 |     1465 |       -0.111 |         0.035 |       0.192 |                  0.21  |
| opening_range_breakout |        30 |     1465 |       -0.126 |         0.029 |       0.251 |                  0.24  |
| opening_range_breakout |        60 |     1465 |       -0.022 |         0.04  |       0.359 |                  0.44  |
| prior_day_break_retest |         5 |     1132 |       -0.195 |         0.01  |       0.12  |                  0.045 |
| prior_day_break_retest |        15 |     1132 |       -0.331 |         0.015 |       0.216 |                  0.06  |
| prior_day_break_retest |        30 |     1132 |       -0.548 |         0.077 |       0.288 |                  0.015 |
| prior_day_break_retest |        60 |     1132 |       -0.567 |         0.133 |       0.358 |                  0.02  |
| sweep_reversal         |         5 |     5549 |        0.08  |        -0.011 |       0.053 |                  0.96  |
| sweep_reversal         |        15 |     5549 |        0.138 |        -0.034 |       0.09  |                  0.985 |
| sweep_reversal         |        30 |     5549 |        0.283 |        -0.051 |       0.143 |                  0.995 |
| sweep_reversal         |        60 |     5549 |        0.17  |        -0.09  |       0.197 |                  0.905 |
| thrust_bar             |         5 |      589 |       -0.297 |         0.006 |       0.212 |                  0.085 |
| thrust_bar             |        15 |      589 |       -0.13  |         0.006 |       0.353 |                  0.335 |
| thrust_bar             |        30 |      589 |        0.41  |         0.024 |       0.501 |                  0.78  |
| thrust_bar             |        60 |      589 |        0.928 |         0.046 |       0.728 |                  0.865 |
| vwap_band_rejection    |         5 |     4142 |        0.099 |         0.004 |       0.067 |                  0.895 |
| vwap_band_rejection    |        15 |     4142 |        0.032 |        -0.029 |       0.109 |                  0.71  |
| vwap_band_rejection    |        30 |     4142 |        0.192 |        -0.066 |       0.147 |                  0.965 |
| vwap_band_rejection    |        60 |     4142 |       -0.12  |        -0.101 |       0.216 |                  0.47  |

## First-passage within 60 minutes (discovery period; favourable = the event's implied direction)
| event                  |   X |   P(+X first) |   base |   P(-X first) |   base  |   both in one bar |   neither in 60 min |
|:-----------------------|----:|--------------:|-------:|--------------:|--------:|------------------:|--------------------:|
| ema34_pullback         |   2 |         0.466 |  0.487 |         0.481 |   0.464 |             0.045 |               0.008 |
| ema34_pullback         |   5 |         0.413 |  0.431 |         0.433 |   0.414 |             0.002 |               0.151 |
| ema34_pullback         |  10 |         0.269 |  0.272 |         0.274 |   0.263 |             0.001 |               0.456 |
| ema34_pullback         |  20 |         0.095 |  0.097 |         0.105 |   0.097 |             0     |               0.799 |
| fvg_retest             |   2 |         0.491 |  0.478 |         0.458 |   0.473 |             0.046 |               0.005 |
| fvg_retest             |   5 |         0.456 |  0.43  |         0.426 |   0.426 |             0.002 |               0.116 |
| fvg_retest             |  10 |         0.3   |  0.277 |         0.29  |   0.275 |             0     |               0.41  |
| fvg_retest             |  20 |         0.115 |  0.1   |         0.11  |   0.101 |             0     |               0.775 |
| opening_gap            |   2 |         0.424 |  0.474 |         0.487 |   0.448 |             0.088 |               0.002 |
| opening_gap            |   5 |         0.432 |  0.46  |         0.531 |   0.446 |             0.003 |               0.034 |
| opening_gap            |  10 |         0.379 |  0.329 |         0.369 |   0.328 |             0     |               0.252 |
| opening_gap            |  20 |         0.142 |  0.13  |         0.186 |   0.145 |             0     |               0.671 |
| opening_range_breakout |   2 |         0.417 |  0.475 |         0.524 |   0.464 |             0.051 |               0.008 |
| opening_range_breakout |   5 |         0.426 |  0.44  |         0.467 |   0.437 |             0.003 |               0.104 |
| opening_range_breakout |  10 |         0.32  |  0.296 |         0.287 |   0.296 |             0     |               0.393 |
| opening_range_breakout |  20 |         0.115 |  0.111 |         0.114 |   0.114 |             0     |               0.771 |
| prior_day_break_retest |   2 |         0.47  |  0.481 |         0.487 |   0.47  |             0.042 |               0.001 |
| prior_day_break_retest |   5 |         0.419 |  0.435 |         0.439 |   0.428 |             0.004 |               0.139 |
| prior_day_break_retest |  10 |         0.269 |  0.282 |         0.264 |   0.279 |             0     |               0.467 |
| prior_day_break_retest |  20 |         0.088 |  0.101 |         0.125 |   0.102 |             0     |               0.786 |
| sweep_reversal         |   2 |         0.457 |  0.467 |         0.487 |   0.48  |             0.051 |               0.005 |
| sweep_reversal         |   5 |         0.442 |  0.432 |         0.435 |   0.439 |             0.007 |               0.116 |
| sweep_reversal         |  10 |         0.302 |  0.285 |         0.296 |   0.291 |             0.001 |               0.402 |
| sweep_reversal         |  20 |         0.118 |  0.108 |         0.11  |   0.109 |             0     |               0.772 |
| thrust_bar             |   2 |         0.436 |  0.458 |         0.424 |   0.459 |             0.139 |              -0     |
| thrust_bar             |   5 |         0.465 |  0.463 |         0.477 |   0.465 |             0.012 |               0.046 |
| thrust_bar             |  10 |         0.392 |  0.35  |         0.345 |   0.349 |             0     |               0.263 |
| thrust_bar             |  20 |         0.226 |  0.165 |         0.166 |   0.161 |             0     |               0.608 |
| vwap_band_rejection    |   2 |         0.446 |  0.467 |         0.502 |   0.481 |             0.045 |               0.007 |
| vwap_band_rejection    |   5 |         0.426 |  0.431 |         0.457 |   0.437 |             0.004 |               0.112 |
| vwap_band_rejection    |  10 |         0.292 |  0.283 |         0.317 |   0.288 |             0     |               0.391 |
| vwap_band_rejection    |  20 |         0.111 |  0.107 |         0.111 |   0.107 |             0     |               0.777 |

## MFE and MAE (discovery period, points; MAE is the adverse excursion as a positive number)
| event                  |   window |   MFE |   MFE base |   MAE |   MAE base |
|:-----------------------|---------:|------:|-----------:|------:|-----------:|
| ema34_pullback         |       30 |  6.2  |       6.24 |  6.63 |       6.23 |
| ema34_pullback         |       60 |  8.63 |       8.67 |  9.19 |       8.67 |
| fvg_retest             |       30 |  6.81 |       6.4  |  6.7  |       6.4  |
| fvg_retest             |       60 |  9.42 |       8.89 |  9.33 |       8.9  |
| opening_gap            |       30 |  8.45 |       7.74 |  9.19 |       7.87 |
| opening_gap            |       60 | 11.37 |      10.29 | 12.44 |      10.63 |
| opening_range_breakout |       30 |  7.02 |       6.92 |  7    |       6.93 |
| opening_range_breakout |       60 |  9.74 |       9.37 |  9.69 |       9.44 |
| prior_day_break_retest |       30 |  6.33 |       6.46 |  7.14 |       6.48 |
| prior_day_break_retest |       60 |  8.5  |       8.93 |  9.77 |       8.96 |
| sweep_reversal         |       30 |  7.25 |       6.69 |  6.87 |       6.69 |
| sweep_reversal         |       60 |  9.83 |       9.22 |  9.34 |       9.21 |
| thrust_bar             |       30 | 10.14 |       8.52 |  9.43 |       8.46 |
| thrust_bar             |       60 | 13.94 |      11.74 | 12.67 |      11.61 |
| vwap_band_rejection    |       30 |  7.11 |       6.64 |  6.99 |       6.6  |
| vwap_band_rejection    |       60 |  9.6  |       9.2  |  9.61 |       9.11 |

## Exploratory breakdowns
536 cells were examined (session time, volatility, relative volume, trend; 15 and 60 minutes), all in `breakdowns.csv`. Cells with p<0.01 in discovery that also have p<0.05 with the same sign in validation: 0 (expect about 0.1 by chance, a rough guide).

## Verdict
- behaviours discovered / replicated / confirmed: 3 / 0 / 0 of 88 tests
- tradable results positive after costs with the range above zero in all three periods: 0 of 88
- candidates for a strategy: none