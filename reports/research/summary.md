# Event research: eight events, matched random baselines, three periods

**Assumption to check:** the request referred to 'the eight market events listed above' but the list did not arrive with the message. The eight are the five patterns specified earlier (sweep reversal, EMA 34 pullback, VWAP band rejection, FVG retest, previous-day break and retest) plus the opening-range breakout, the opening gap (>= 0.3%) and the thrust bar. Events are a registry in `quant/events.py`: replace any of them and rerun.

Entry reference: the open of the 1-minute bar after the event candle closes; decisions 8:30-14:00 CT. Costs: 0.50 pt slippage round trip (1 tick each way), commission shown separately (0.5 pt for MES). Points per contract. code `d3326e3881`, config `20ef5c56929c`. MES holdout (after 2026-03-24) never loaded.

## Events found

| event                  |   MES discovery |   MES validation |   ES 2010-19 |
|:-----------------------|----------------:|-----------------:|-------------:|
| ema34_pullback         |            8201 |             3906 |        16797 |
| fvg_retest             |            6455 |             3074 |         8989 |
| opening_gap            |             641 |              251 |          964 |
| opening_range_breakout |             759 |              372 |         1561 |
| prior_day_break_retest |            1134 |              574 |         2029 |
| sweep_reversal         |            5539 |             2823 |         9657 |
| thrust_bar             |             591 |              334 |         1205 |
| vwap_band_rejection    |            4175 |             2396 |         8826 |

Candidate random entries per period: MES discovery 76,208, MES validation 36,492, ES 2010-19 145,408.

## Multiple-testing accounting

| period         | family    |   tests |   expected p<0.05 by chance |   observed p<0.05 |   q<0.05 |
|:---------------|:----------|--------:|----------------------------:|------------------:|---------:|
| MES discovery  | behaviour |      88 |                         4.4 |                14 |        1 |
| MES discovery  | tradable  |      88 |                         4.4 |                68 |       66 |
| MES validation | behaviour |      88 |                         4.4 |                 0 |        0 |
| MES validation | tradable  |      88 |                         4.4 |                45 |       41 |
| ES 2010-19     | behaviour |      88 |                         4.4 |                10 |        0 |
| ES 2010-19     | tradable  |      88 |                         4.4 |                88 |       88 |

Every test is two-sided. Breakdown cells (536) are exploratory and are not counted as evidence.

## Behaviour: does the event move price differently from a matched random entry? (effect = event minus baseline, directional points; first-passage effect = change in P(+X first) - P(-X first))

discovered (q<0.05): 1 of 88; replicated in validation: 0; confirmed on ES: 0

Smallest discovery p-values:
|                                     |   n(disc) |   effect(disc) |   p(disc) |   q(disc) |   effect(val) |   p(val) |   effect(ES) |   p(ES) | discovered   | replicated   | confirmed   |
|:------------------------------------|----------:|---------------:|----------:|----------:|--------------:|---------:|-------------:|--------:|:-------------|:-------------|:------------|
| ('opening_gap', 'ret_3')            |       641 |        -0.6487 |    0.0005 |    0.044  |       -0.0804 |   0.8453 |      -0.0014 |  0.9868 | True         | False        | False       |
| ('opening_gap', 'ret_5')            |       641 |        -0.6919 |    0.003  |    0.099  |        0.1152 |   0.8073 |      -0.0379 |  0.5634 | False        | False        | False       |
| ('ema34_pullback', 'fp_2')          |      8201 |        -0.0351 |    0.0035 |    0.099  |        0.0017 |   0.9243 |      -0.0103 |  0.3084 | False        | False        | False       |
| ('opening_gap', 'fp_5')             |       641 |        -0.1074 |    0.0045 |    0.099  |       -0.0311 |   0.6053 |      -0.0404 |  0.11   | False        | False        | False       |
| ('opening_gap', 'ret_10')           |       641 |        -0.8009 |    0.0075 |    0.132  |       -0.2029 |   0.9003 |      -0.0118 |  0.9148 | False        | False        | False       |
| ('vwap_band_rejection', 'fp_2')     |      4175 |        -0.0403 |    0.0175 |    0.2262 |        0.0024 |   0.9203 |       0.0247 |  0.0455 | False        | False        | False       |
| ('opening_range_breakout', 'fp_10') |       759 |         0.0683 |    0.018  |    0.2262 |        0.087  |   0.056  |      -0.0086 |  0.2844 | False        | False        | False       |
| ('ema34_pullback', 'fp_5')          |      8201 |        -0.0308 |    0.024  |    0.2279 |       -0.0078 |   0.6713 |      -0.0094 |  0.2029 | False        | False        | False       |
| ('ema34_pullback', 'ret_5')         |      8201 |        -0.1022 |    0.0245 |    0.2279 |       -0.0709 |   0.3919 |      -0.0118 |  0.3184 | False        | False        | False       |
| ('fvg_retest', 'fp_5')              |      6455 |         0.026  |    0.0275 |    0.2279 |       -0.0042 |   0.8278 |       0.0219 |  0.0025 | False        | False        | False       |
| ('ema34_pullback', 'ret_10')        |      8201 |        -0.144  |    0.0285 |    0.2279 |       -0.011  |   0.9413 |      -0.0242 |  0.2164 | False        | False        | False       |
| ('thrust_bar', 'fp_20')             |       591 |         0.0537 |    0.0385 |    0.2671 |        0.0276 |   0.4769 |      -0.003  |  0.5159 | False        | False        | False       |
| ('fvg_retest', 'fp_2')              |      6455 |         0.0256 |    0.04   |    0.2671 |       -0.016  |   0.3609 |      -0.0043 |  0.6773 | False        | False        | False       |
| ('opening_gap', 'fp_2')             |       641 |        -0.0787 |    0.0425 |    0.2671 |       -0.0364 |   0.5529 |      -0.0279 |  0.3749 | False        | False        | False       |
| ('ema34_pullback', 'ret_30')        |      8201 |        -0.2673 |    0.055  |    0.3226 |       -0.1496 |   0.6088 |      -0.0135 |  0.7203 | False        | False        | False       |

## Tradable outcomes after slippage (net points per trade; lo = 95% range's lower end; a time exit after h minutes, or a +/-X bracket)

positive after slippage in all three periods: 0 of 88; with the 95% range above zero in all three: 0. Subtract 0.5 pt more for MES commission.

Best discovery results:
|                                          |   net(disc) |   lo(disc) |   net(val) |   lo(val) |   net(ES) |   lo(ES) | positive in all three   | CI above 0 in all three   |
|:-----------------------------------------|------------:|-----------:|-----------:|----------:|----------:|---------:|:------------------------|:--------------------------|
| ('thrust_bar', 'net_brk_20')             |       0.492 |     -0.676 |     -0.576 |    -2.257 |    -0.751 |   -1.095 | False                   | False                     |
| ('thrust_bar', 'net_ret_60')             |       0.433 |     -1.562 |      2.445 |    -1.149 |    -0.724 |   -1.097 | False                   | False                     |
| ('opening_range_breakout', 'net_ret_60') |       0.192 |     -0.827 |      0.683 |    -1.685 |    -0.693 |   -0.933 | False                   | False                     |
| ('opening_range_breakout', 'net_brk_10') |       0.109 |     -0.473 |      0.387 |    -0.569 |    -0.639 |   -0.862 | False                   | False                     |
| ('opening_range_breakout', 'net_brk_20') |       0.078 |     -0.737 |      0.071 |    -1.299 |    -0.665 |   -0.898 | False                   | False                     |
| ('thrust_bar', 'net_ret_30')             |      -0.082 |     -1.337 |      1.416 |    -1.38  |    -0.523 |   -0.815 | False                   | False                     |
| ('thrust_bar', 'net_brk_10')             |      -0.172 |     -0.93  |     -1.43  |    -2.466 |    -0.532 |   -0.811 | False                   | False                     |
| ('sweep_reversal', 'net_ret_30')         |      -0.24  |     -0.599 |     -0.879 |    -1.619 |    -0.526 |   -0.626 | False                   | False                     |
| ('opening_gap', 'net_brk_20')            |      -0.275 |     -1.297 |     -1.811 |    -3.716 |    -0.763 |   -1.165 | False                   | False                     |
| ('fvg_retest', 'net_brk_20')             |      -0.295 |     -0.588 |     -0.486 |    -0.956 |    -0.393 |   -0.506 | False                   | False                     |
| ('vwap_band_rejection', 'net_ret_30')    |      -0.306 |     -0.741 |     -0.914 |    -1.617 |    -0.344 |   -0.44  | False                   | False                     |
| ('sweep_reversal', 'net_ret_60')         |      -0.355 |     -0.915 |     -0.23  |    -1.227 |    -0.538 |   -0.687 | False                   | False                     |

## Against 200 matched random-entry draws (discovery period; directional points)
| event                  |   horizon |   events |   event mean |   random mean |   random sd |   percentile vs random |
|:-----------------------|----------:|---------:|-------------:|--------------:|------------:|-----------------------:|
| ema34_pullback         |         5 |     8201 |       -0.105 |        -0.002 |       0.042 |                  0     |
| ema34_pullback         |        15 |     8201 |       -0.091 |         0.02  |       0.067 |                  0.05  |
| ema34_pullback         |        30 |     8201 |       -0.205 |         0.064 |       0.095 |                  0     |
| ema34_pullback         |        60 |     8201 |       -0.102 |         0.142 |       0.148 |                  0.05  |
| fvg_retest             |         5 |     6455 |        0.053 |        -0.003 |       0.055 |                  0.835 |
| fvg_retest             |        15 |     6455 |        0.074 |         0.012 |       0.092 |                  0.755 |
| fvg_retest             |        30 |     6455 |        0.019 |         0.035 |       0.124 |                  0.465 |
| fvg_retest             |        60 |     6455 |        0.064 |         0.081 |       0.165 |                  0.465 |
| opening_gap            |         5 |      641 |       -0.688 |         0.009 |       0.207 |                  0     |
| opening_gap            |        15 |      641 |       -0.051 |         0.01  |       0.339 |                  0.39  |
| opening_gap            |        30 |      641 |       -0.037 |        -0.094 |       0.438 |                  0.525 |
| opening_gap            |        60 |      641 |        0.1   |        -0.129 |       0.593 |                  0.65  |
| opening_range_breakout |         5 |      759 |       -0.17  |         0.013 |       0.162 |                  0.135 |
| opening_range_breakout |        15 |      759 |        0.038 |         0.035 |       0.224 |                  0.53  |
| opening_range_breakout |        30 |      759 |        0.1   |         0.005 |       0.341 |                  0.6   |
| opening_range_breakout |        60 |      759 |        0.692 |         0.05  |       0.479 |                  0.9   |
| prior_day_break_retest |         5 |     1134 |       -0.162 |        -0.004 |       0.121 |                  0.085 |
| prior_day_break_retest |        15 |     1134 |       -0.274 |        -0.002 |       0.182 |                  0.06  |
| prior_day_break_retest |        30 |     1134 |       -0.424 |         0.006 |       0.281 |                  0.065 |
| prior_day_break_retest |        60 |     1134 |       -0.409 |         0.043 |       0.346 |                  0.095 |
| sweep_reversal         |         5 |     5539 |        0.074 |         0.004 |       0.06  |                  0.855 |
| sweep_reversal         |        15 |     5539 |        0.124 |        -0.018 |       0.093 |                  0.93  |
| sweep_reversal         |        30 |     5539 |        0.26  |        -0.031 |       0.131 |                  0.985 |
| sweep_reversal         |        60 |     5539 |        0.145 |        -0.074 |       0.176 |                  0.87  |
| thrust_bar             |         5 |      591 |       -0.318 |         0.011 |       0.218 |                  0.075 |
| thrust_bar             |        15 |      591 |       -0.127 |         0.077 |       0.361 |                  0.28  |
| thrust_bar             |        30 |      591 |        0.418 |         0.064 |       0.473 |                  0.77  |
| thrust_bar             |        60 |      591 |        0.933 |         0.103 |       0.626 |                  0.905 |
| vwap_band_rejection    |         5 |     4175 |        0.101 |         0.006 |       0.066 |                  0.925 |
| vwap_band_rejection    |        15 |     4175 |        0.035 |        -0.013 |       0.107 |                  0.645 |
| vwap_band_rejection    |        30 |     4175 |        0.194 |        -0.043 |       0.146 |                  0.935 |
| vwap_band_rejection    |        60 |     4175 |       -0.122 |        -0.095 |       0.193 |                  0.455 |

## First-passage within 60 minutes (discovery period; favourable = the event's implied direction)
| event                  |   X |   P(+X first) |   base |   P(-X first) |   base  |   both in one bar |   neither in 60 min |
|:-----------------------|----:|--------------:|-------:|--------------:|--------:|------------------:|--------------------:|
| ema34_pullback         |   2 |         0.464 |  0.484 |         0.48  |   0.464 |             0.045 |               0.011 |
| ema34_pullback         |   5 |         0.41  |  0.426 |         0.43  |   0.414 |             0.003 |               0.157 |
| ema34_pullback         |  10 |         0.267 |  0.27  |         0.272 |   0.263 |             0.001 |               0.46  |
| ema34_pullback         |  20 |         0.095 |  0.096 |         0.105 |   0.098 |             0     |               0.801 |
| fvg_retest             |   2 |         0.489 |  0.477 |         0.458 |   0.472 |             0.046 |               0.007 |
| fvg_retest             |   5 |         0.454 |  0.428 |         0.424 |   0.425 |             0.002 |               0.12  |
| fvg_retest             |  10 |         0.299 |  0.275 |         0.289 |   0.274 |             0     |               0.412 |
| fvg_retest             |  20 |         0.114 |  0.1   |         0.11  |   0.101 |             0     |               0.776 |
| opening_gap            |   2 |         0.426 |  0.47  |         0.485 |   0.451 |             0.087 |               0.002 |
| opening_gap            |   5 |         0.432 |  0.458 |         0.53  |   0.449 |             0.003 |               0.034 |
| opening_gap            |  10 |         0.379 |  0.328 |         0.368 |   0.329 |             0     |               0.253 |
| opening_gap            |  20 |         0.142 |  0.13  |         0.186 |   0.145 |             0     |               0.672 |
| opening_range_breakout |   2 |         0.452 |  0.48  |         0.495 |   0.461 |             0.047 |               0.005 |
| opening_range_breakout |   5 |         0.447 |  0.44  |         0.441 |   0.432 |             0.005 |               0.107 |
| opening_range_breakout |  10 |         0.34  |  0.291 |         0.273 |   0.292 |             0     |               0.387 |
| opening_range_breakout |  20 |         0.107 |  0.103 |         0.115 |   0.115 |             0     |               0.779 |
| prior_day_break_retest |   2 |         0.467 |  0.479 |         0.49  |   0.47  |             0.041 |               0.001 |
| prior_day_break_retest |   5 |         0.419 |  0.429 |         0.435 |   0.424 |             0.004 |               0.143 |
| prior_day_break_retest |  10 |         0.268 |  0.274 |         0.258 |   0.275 |             0     |               0.474 |
| prior_day_break_retest |  20 |         0.09  |  0.098 |         0.119 |   0.101 |             0     |               0.791 |
| sweep_reversal         |   2 |         0.457 |  0.465 |         0.486 |   0.48  |             0.05  |               0.007 |
| sweep_reversal         |   5 |         0.439 |  0.429 |         0.433 |   0.436 |             0.007 |               0.121 |
| sweep_reversal         |  10 |         0.298 |  0.282 |         0.296 |   0.288 |             0.001 |               0.405 |
| sweep_reversal         |  20 |         0.117 |  0.107 |         0.111 |   0.107 |             0     |               0.772 |
| thrust_bar             |   2 |         0.437 |  0.462 |         0.425 |   0.461 |             0.139 |               0     |
| thrust_bar             |   5 |         0.464 |  0.461 |         0.477 |   0.458 |             0.012 |               0.047 |
| thrust_bar             |  10 |         0.391 |  0.342 |         0.345 |   0.336 |             0     |               0.264 |
| thrust_bar             |  20 |         0.225 |  0.155 |         0.168 |   0.151 |             0     |               0.607 |
| vwap_band_rejection    |   2 |         0.445 |  0.465 |         0.502 |   0.482 |             0.045 |               0.008 |
| vwap_band_rejection    |   5 |         0.424 |  0.427 |         0.454 |   0.436 |             0.004 |               0.118 |
| vwap_band_rejection    |  10 |         0.29  |  0.28  |         0.315 |   0.287 |             0     |               0.395 |
| vwap_band_rejection    |  20 |         0.11  |  0.106 |         0.11  |   0.105 |             0     |               0.779 |

## MFE and MAE (discovery period, points; MAE is the adverse excursion as a positive number)
| event                  |   window |   MFE |   MFE base |   MAE |   MAE base |
|:-----------------------|---------:|------:|-----------:|------:|-----------:|
| ema34_pullback         |       30 |  6.17 |       6.2  |  6.59 |       6.26 |
| ema34_pullback         |       60 |  8.57 |       8.61 |  9.13 |       8.7  |
| fvg_retest             |       30 |  6.78 |       6.37 |  6.69 |       6.38 |
| fvg_retest             |       60 |  9.39 |       8.85 |  9.3  |       8.87 |
| opening_gap            |       30 |  8.44 |       7.71 |  9.17 |       7.88 |
| opening_gap            |       60 | 11.36 |      10.27 | 12.41 |      10.65 |
| opening_range_breakout |       30 |  6.92 |       6.74 |  6.77 |       6.88 |
| opening_range_breakout |       60 |  9.64 |       9.11 |  9.28 |       9.41 |
| prior_day_break_retest |       30 |  6.32 |       6.35 |  6.98 |       6.43 |
| prior_day_break_retest |       60 |  8.53 |       8.78 |  9.54 |       8.91 |
| sweep_reversal         |       30 |  7.21 |       6.64 |  6.87 |       6.62 |
| sweep_reversal         |       60 |  9.77 |       9.15 |  9.34 |       9.1  |
| thrust_bar             |       30 | 10.11 |       8.2  |  9.44 |       8.09 |
| thrust_bar             |       60 | 13.9  |      11.31 | 12.66 |      11.14 |
| vwap_band_rejection    |       30 |  7.07 |       6.6  |  6.95 |       6.55 |
| vwap_band_rejection    |       60 |  9.55 |       9.12 |  9.56 |       9.05 |

## Exploratory breakdowns
536 cells were examined (session time, volatility, relative volume, trend; 15 and 60 minutes), all in `breakdowns.csv`. Cells with p<0.01 in discovery that also have p<0.05 with the same sign in validation: 0 (expect about 0.1 by chance, a rough guide).

## Verdict
- behaviours discovered / replicated / confirmed: 1 / 0 / 0 of 88 tests
- tradable results positive after costs with the range above zero in all three periods: 0 of 88
- candidates for a strategy: none