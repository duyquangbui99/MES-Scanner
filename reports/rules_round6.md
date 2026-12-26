# Entry-rule search, round 6

5-minute bars | rules tried before this round: 25, including it: 30 | validation range at 99.83% confidence (Bonferroni) | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule           |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_low_95 |   val_low_adj | qualifies   |
|:---------------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|-------------:|--------------:|:------------|
| ema34_pullback |     12618 |    8525 |     0.364 |    -1.316 |    0.701 |    4069 |     0.391 |    -0.89  |    0.828 |       -1.421 |        -1.758 | False       |
| ema34_cross    |      4491 |    3038 |     0.377 |    -0.863 |    0.797 |    1451 |     0.366 |    -1.172 |    0.787 |       -1.814 |        -2.154 | False       |
| ema34_pin      |      1833 |    1184 |     0.373 |    -1.335 |    0.69  |     642 |     0.397 |    -0.979 |    0.814 |       -2.067 |        -2.717 | False       |
| pin_at_levels  |      2539 |    1685 |     0.358 |    -1.332 |    0.693 |     853 |     0.361 |    -1.821 |    0.691 |       -2.879 |        -3.549 | False       |
| break_retest   |      2367 |    1554 |     0.379 |    -0.997 |    0.781 |     812 |     0.393 |    -0.84  |    0.849 |       -1.817 |        -2.434 | False       |

- qualifies (net expectancy > 0 in both periods, at least 150 trades in each, validation range above zero at the adjusted level): 0 of 5
- positive in discovery: 0 of 5; positive in both periods: 0