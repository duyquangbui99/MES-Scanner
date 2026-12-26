# Entry-rule search, round 4

15-minute bars | rules tried in earlier rounds: 15 | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule          |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_exp_low | win70_both   | qualifies   |
|:--------------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|--------------:|:-------------|:------------|
| slow_orb      |      1105 |     733 |     0.408 |     0.676 |    1.102 |     372 |     0.358 |    -0.726 |    0.914 |        -2.832 | False        | False       |
| gap_go        |       431 |     311 |     0.418 |     1.551 |    1.226 |     120 |     0.367 |     0.873 |    1.093 |        -3.394 | False        | False       |
| trend_day     |       769 |     496 |     0.367 |    -0.445 |    0.939 |     273 |     0.381 |    -1.234 |    0.863 |        -3.635 | False        | False       |
| slow_pullback |      4058 |    2727 |     0.357 |    -1.099 |    0.84  |    1325 |     0.337 |    -2.094 |    0.744 |        -3.326 | False        | False       |
| slow_sweep    |      5364 |    3539 |     0.35  |    -1.173 |    0.836 |    1819 |     0.372 |    -1.835 |    0.79  |        -3.554 | False        | False       |

- win rate >= 70% in both periods (the win-rate test alone): 0 of 5
- qualifies (win rate >= 70% AND net expectancy > 0 in both periods AND validation 95% range above zero): 0 of 5
- rules tried so far including this round: 20