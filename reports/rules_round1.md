# Entry-rule search, round 1

rules tried in earlier rounds: 0 | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule           |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_exp_low | win70_both   | qualifies   |
|:---------------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|--------------:|:-------------|:------------|
| orb            |      1153 |     775 |     0.494 |    -0.576 |    0.858 |     378 |     0.508 |    -0.136 |    0.971 |        -1.321 | False        | False       |
| vwap_fade      |      5919 |    4035 |     0.457 |    -1.043 |    0.746 |    1884 |     0.449 |    -1.349 |    0.738 |        -1.937 | False        | False       |
| rsi2_trend     |      6542 |    4427 |     0.576 |    -0.919 |    0.728 |    2112 |     0.592 |    -1.107 |    0.749 |        -1.7   | False        | False       |
| bollinger_fade |      6699 |    4627 |     0.439 |    -1.174 |    0.706 |    2069 |     0.456 |    -1.194 |    0.751 |        -1.661 | False        | False       |
| donchian       |      8775 |    5923 |     0.412 |    -0.922 |    0.782 |    2845 |     0.426 |    -0.847 |    0.835 |        -1.284 | False        | False       |

- win rate >= 70% in both periods (the win-rate test alone): 0 of 5
- qualifies (win rate >= 70% AND net expectancy > 0 in both periods AND validation 95% range above zero): 0 of 5
- rules tried so far including this round: 5