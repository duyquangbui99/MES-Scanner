# Entry-rule search, round 2

5-minute bars | rules tried before this round: 5, including it: 10 | validation range at 99.50% confidence (Bonferroni) | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule       |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_low_95 |   val_low_adj | qualifies   |
|:-----------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|-------------:|--------------:|:------------|
| pd_break   |      1539 |    1037 |     0.397 |    -0.997 |    0.769 |     502 |     0.38  |    -0.892 |    0.829 |       -1.799 |        -2.332 | False       |
| ema_cross  |      5156 |    3551 |     0.396 |    -1.04  |    0.755 |    1604 |     0.411 |    -0.882 |    0.832 |       -1.397 |        -1.58  | False       |
| inside_bar |      6128 |    4035 |     0.395 |    -1.189 |    0.74  |    2092 |     0.401 |    -1.766 |    0.688 |       -2.367 |        -2.622 | False       |
| failed_orb |      1731 |    1162 |     0.45  |    -1.157 |    0.741 |     569 |     0.429 |    -1.804 |    0.677 |       -2.725 |        -3.157 | False       |
| gap_fade   |       842 |     608 |     0.459 |    -1.097 |    0.771 |     234 |     0.509 |    -0.298 |    0.946 |       -1.835 |        -2.511 | False       |

- qualifies (net expectancy > 0 in both periods, at least 150 trades in each, validation range above zero at the adjusted level): 0 of 5
- positive in discovery: 0 of 5; positive in both periods: 0