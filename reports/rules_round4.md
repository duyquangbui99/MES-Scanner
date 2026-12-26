# Entry-rule search, round 4

15-minute bars | rules tried before this round: 15, including it: 20 | validation range at 99.75% confidence (Bonferroni) | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule          |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_low_95 |   val_low_adj | qualifies   |
|:--------------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|-------------:|--------------:|:------------|
| slow_orb      |      2089 |    1391 |     0.366 |    -0.431 |    0.94  |     698 |     0.357 |    -0.586 |    0.93  |       -1.947 |        -2.619 | False       |
| gap_go        |       429 |     310 |     0.416 |     1.525 |    1.222 |     119 |     0.37  |     1.08  |    1.117 |       -3.024 |        -5.34  | False       |
| trend_day     |       767 |     495 |     0.366 |    -0.468 |    0.936 |     272 |     0.382 |    -1.145 |    0.872 |       -3.636 |        -4.687 | False       |
| slow_pullback |      4028 |    2710 |     0.359 |    -1.104 |    0.84  |    1318 |     0.337 |    -2.109 |    0.743 |       -3.395 |        -3.954 | False       |
| slow_sweep    |      5325 |    3534 |     0.353 |    -1.128 |    0.842 |    1791 |     0.374 |    -1.779 |    0.797 |       -3.492 |        -4.746 | False       |

- qualifies (net expectancy > 0 in both periods, at least 150 trades in each, validation range above zero at the adjusted level): 0 of 5
- positive in discovery: 1 of 5; positive in both periods: 1