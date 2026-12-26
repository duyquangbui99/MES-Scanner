# Entry-rule search, round 3

rules tried in earlier rounds: 10 | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule          |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_exp_low | win70_both   | qualifies   |
|:--------------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|--------------:|:-------------|:------------|
| late_momentum |      1673 |    1134 |     0.394 |    -0.832 |    0.792 |     539 |     0.41  |    -1.225 |    0.737 |        -2.134 | False        | False       |
| on_break      |      1702 |    1113 |     0.422 |    -0.554 |    0.871 |     588 |     0.423 |    -0.812 |    0.849 |        -1.794 | False        | False       |
| nr7_break     |     12320 |    8484 |     0.391 |    -1.069 |    0.734 |    3825 |     0.409 |    -1.237 |    0.762 |        -1.675 | False        | False       |
| vwap_reclaim  |      3237 |    2194 |     0.381 |    -1.225 |    0.726 |    1041 |     0.404 |    -1.133 |    0.785 |        -1.728 | False        | False       |
| scalp_demo    |      6542 |    4427 |     0.736 |    -1.057 |    0.573 |    2112 |     0.767 |    -1.16  |    0.633 |        -1.689 | True         | False       |

- win rate >= 70% in both periods (the win-rate test alone): 1 of 5
- qualifies (win rate >= 70% AND net expectancy > 0 in both periods AND validation 95% range above zero): 0 of 5
- rules tried so far including this round: 15