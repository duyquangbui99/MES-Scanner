# Round 7: the open and the overnight, daily, walk-forward from 2022

Cost 1.0 pt per trade (1 contract = $5 a point). 40 tests tried in all, so ranges are at 99.88% confidence. Holdout untouched. 'vs long' is the daily difference from always being long (so beta is not counted as an edge).

## Trade the 8:30 AM CT open, flat at 3 PM
features: gap, on_ret, on_range, on_pos, prev_rth_ret, prev_range, ret5, vol20, gap_z, dow1, dow2, dow3, dow4; 1033 test days (2022-01-03 to 2026-03-24)

| test             |   days |   net_pts |   win |    pf |   total_usd |   low_adj |   vs_long |   vs_long_low_adj |      ic |   shuffle_p |
|:-----------------|-------:|----------:|------:|------:|------------:|----------:|----------:|------------------:|--------:|------------:|
| rth: always long |   1033 |    -0.035 | 0.516 | 0.998 |      -182.5 |    -4.656 |     0     |           nan     | nan     |     nan     |
| rth: ridge       |   1033 |    -1.446 | 0.484 | 0.913 |     -7467.5 |    -5.705 |    -1.41  |            -6.032 |   0.035 |       0.655 |
| rth: logit       |   1033 |    -0.384 | 0.505 | 0.976 |     -1985   |    -5.045 |    -0.349 |            -3.237 |   0.011 |       0.465 |
| rth: gap_fade    |   1033 |     1.741 | 0.503 | 1.116 |      8990   |    -2.375 |     1.776 |            -4.001 | nan     |     nan     |
| rth: gap_go      |   1033 |    -3.731 | 0.459 | 0.79  |    -19270   |    -8.704 |    -3.696 |           -10.703 | nan     |     nan     |
| rth: on_momentum |   1033 |    -3.955 | 0.461 | 0.779 |    -20427.5 |    -8.375 |    -3.92  |           -10.989 | nan     |     nan     |

Net points per day by year:
|   trading_day |   always long |   ridge |   logit |   gap_fade |   gap_go |   on_momentum |
|--------------:|--------------:|--------:|--------:|-----------:|---------:|--------------:|
|          2022 |         -0.89 |   -1.13 |   -0.77 |      -1.79 |    -0.2  |         -2.44 |
|          2023 |          1.92 |    1.64 |    1.12 |       1.94 |    -3.93 |         -2.42 |
|          2024 |         -1.63 |   -3.82 |   -2.26 |      -1.78 |    -0.2  |         -0.31 |
|          2025 |          0.53 |   -1.43 |    0.18 |       6.92 |    -8.91 |         -9.98 |
|          2026 |         -0.31 |   -6.08 |    0.5  |       9.46 |   -11.46 |         -7.18 |

## Trade the 3 PM CT open, flat at the next 8:30 AM
features: rth_ret, gap, pos_in_range, range, ret5, vol20, dow1, dow2, dow3, dow4; 1015 test days (2022-01-03 to 2026-03-23)

| test                      |   days |   net_pts |   win |    pf |   total_usd |   low_adj |   vs_long |   vs_long_low_adj |      ic |   shuffle_p |
|:--------------------------|-------:|----------:|------:|------:|------------:|----------:|----------:|------------------:|--------:|------------:|
| overnight: always long    |   1015 |    -0.623 | 0.507 | 0.947 |    -3161.25 |    -3.779 |     0     |           nan     | nan     |      nan    |
| overnight: ridge          |   1015 |    -1.964 | 0.458 | 0.842 |    -9966.25 |    -4.98  |    -1.341 |            -5.169 |  -0.069 |        0.85 |
| overnight: logit          |   1015 |    -1.328 | 0.5   | 0.89  |    -6741.25 |    -4.741 |    -0.705 |            -2.519 |  -0.012 |        0.75 |
| overnight: after_down_day |   1015 |    -0.924 | 0.483 | 0.922 |    -4690    |    -4.334 |    -0.301 |            -4.741 | nan     |      nan    |

Net points per day by year:
|   trading_day |   always long |   ridge |   logit |   after_down_day |
|--------------:|--------------:|--------:|--------:|-----------------:|
|          2022 |         -3.86 |    0.02 |   -4.22 |             0.33 |
|          2023 |         -1.08 |   -2    |   -1.04 |             0.51 |
|          2024 |          3.21 |   -4.43 |    1.59 |            -2.79 |
|          2025 |          1.01 |   -0.21 |   -0.02 |            -1.86 |
|          2026 |         -8.58 |   -7.55 |   -8.58 |            -0.46 |

## Verdict
- passes (net points per day positive with its range above zero, AND better than always-long with its range above zero): 0 of 8