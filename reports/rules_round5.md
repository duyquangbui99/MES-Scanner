# Entry-rule search, round 5

15-minute bars | rules tried before this round: 20, including it: 25 | validation range at 99.80% confidence (Bonferroni) | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule                |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_low_95 |   val_low_adj | qualifies   |
|:--------------------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|-------------:|--------------:|:------------|
| slow_on_break       |      1584 |    1035 |     0.394 |     0.184 |    1.028 |     547 |     0.336 |    -1.606 |    0.813 |       -3.154 |        -4.088 | False       |
| slow_pd_break       |      1463 |     985 |     0.37  |    -0.373 |    0.944 |     475 |     0.326 |    -1.693 |    0.798 |       -3.358 |        -4.325 | False       |
| slow_ema_cross      |      1914 |    1273 |     0.368 |    -1.119 |    0.847 |     640 |     0.388 |    -0.096 |    0.987 |       -1.494 |        -2.049 | False       |
| first_hour_momentum |      1218 |     806 |     0.365 |    -0.35  |    0.951 |     412 |     0.359 |    -0.941 |    0.893 |       -2.891 |        -4.147 | False       |
| overnight_drift     |      1664 |    1123 |     0.528 |     0.122 |    1.013 |     541 |     0.558 |     1.142 |    1.101 |       -2.007 |        -4.077 | False       |

- qualifies (net expectancy > 0 in both periods, at least 150 trades in each, validation range above zero at the adjusted level): 0 of 5
- positive in discovery: 2 of 5; positive in both periods: 1