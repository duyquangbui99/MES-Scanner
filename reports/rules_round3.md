# Entry-rule search, round 3

5-minute bars | rules tried before this round: 10, including it: 15 | validation range at 99.67% confidence (Bonferroni) | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule          |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_low_95 |   val_low_adj | qualifies   |
|:--------------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|-------------:|--------------:|:------------|
| late_momentum |      1670 |    1132 |     0.395 |    -0.826 |    0.794 |     538 |     0.409 |    -1.264 |    0.729 |       -2.153 |        -2.673 | False       |
| on_break      |      1698 |    1109 |     0.422 |    -0.559 |    0.87  |     588 |     0.423 |    -0.812 |    0.849 |       -1.794 |        -2.203 | False       |
| nr7_break     |     12235 |    8436 |     0.393 |    -1.06  |    0.737 |    3796 |     0.41  |    -1.232 |    0.764 |       -1.668 |        -1.883 | False       |
| vwap_reclaim  |      3223 |    2183 |     0.382 |    -1.225 |    0.726 |    1040 |     0.405 |    -1.132 |    0.785 |       -1.727 |        -2.004 | False       |
| scalp_demo    |      6462 |    4381 |     0.738 |    -1.066 |    0.573 |    2080 |     0.764 |    -1.191 |    0.628 |       -1.723 |        -1.935 | False       |

- qualifies (net expectancy > 0 in both periods, at least 150 trades in each, validation range above zero at the adjusted level): 0 of 5
- positive in discovery: 0 of 5; positive in both periods: 0