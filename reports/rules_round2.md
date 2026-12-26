# Entry-rule search, round 2

rules tried in earlier rounds: 5 | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule       |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_exp_low | win70_both   | qualifies   |
|:-----------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|--------------:|:-------------|:------------|
| pd_break   |      1547 |    1045 |     0.403 |    -0.889 |    0.791 |     502 |     0.378 |    -0.902 |    0.827 |        -1.872 | False        | False       |
| ema_cross  |      5187 |    3569 |     0.395 |    -1.046 |    0.753 |    1612 |     0.411 |    -0.879 |    0.832 |        -1.388 | False        | False       |
| inside_bar |      6163 |    4055 |     0.395 |    -1.19  |    0.739 |    2103 |     0.4   |    -1.776 |    0.686 |        -2.365 | False        | False       |
| failed_orb |      1251 |     826 |     0.429 |    -1.44  |    0.69  |     425 |     0.438 |    -1.649 |    0.702 |        -2.765 | False        | False       |
| gap_fade   |       845 |     610 |     0.459 |    -1.092 |    0.771 |     235 |     0.511 |    -0.216 |    0.961 |        -1.832 | False        | False       |

- win rate >= 70% in both periods (the win-rate test alone): 0 of 5
- qualifies (win rate >= 70% AND net expectancy > 0 in both periods AND validation 95% range above zero): 0 of 5
- rules tried so far including this round: 10