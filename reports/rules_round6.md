# Entry-rule search, round 6

5-minute bars | rules tried before this round: 25, including it: 30 | validation range at 99.83% confidence (Bonferroni) | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule           |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_low_95 |   val_low_adj | qualifies   |
|:---------------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|-------------:|--------------:|:------------|
| ema34_pullback |     12510 |    8474 |     0.365 |    -1.316 |    0.702 |    4035 |     0.392 |    -0.893 |    0.829 |       -1.4   |        -1.615 | False       |
| ema34_cross    |      4459 |    3014 |     0.379 |    -0.858 |    0.8   |    1445 |     0.366 |    -1.172 |    0.787 |       -1.819 |        -2.162 | False       |
| ema34_pin      |      1816 |    1181 |     0.373 |    -1.334 |    0.691 |     635 |     0.398 |    -0.957 |    0.819 |       -2.018 |        -2.628 | False       |
| pin_at_levels  |      2534 |    1686 |     0.358 |    -1.353 |    0.689 |     848 |     0.36  |    -1.828 |    0.691 |       -2.833 |        -3.639 | False       |
| break_retest   |      2360 |    1550 |     0.379 |    -1.008 |    0.779 |     809 |     0.391 |    -0.845 |    0.849 |       -1.932 |        -2.53  | False       |

- qualifies (net expectancy > 0 in both periods, at least 150 trades in each, validation range above zero at the adjusted level): 0 of 5
- positive in discovery: 0 of 5; positive in both periods: 0