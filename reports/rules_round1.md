# Entry-rule search, round 1

5-minute bars | rules tried before this round: 0, including it: 5 | validation range at 99.00% confidence (Bonferroni) | config `308c8b800da2` | discovery < 2024-01-01 <= validation | holdout untouched

| rule           |   signals |   n_dis |   win_dis |   exp_dis |   pf_dis |   n_val |   win_val |   exp_val |   pf_val |   val_low_95 |   val_low_adj | qualifies   |
|:---------------|----------:|--------:|----------:|----------:|---------:|--------:|----------:|----------:|---------:|-------------:|--------------:|:------------|
| orb            |      2235 |    1500 |     0.457 |    -0.838 |    0.803 |     735 |     0.479 |    -0.671 |    0.864 |       -1.466 |        -1.693 | False       |
| vwap_fade      |      5896 |    4017 |     0.457 |    -1.043 |    0.747 |    1879 |     0.449 |    -1.353 |    0.737 |       -1.941 |        -2.147 | False       |
| rsi2_trend     |      6462 |    4381 |     0.577 |    -0.932 |    0.726 |    2080 |     0.59  |    -1.137 |    0.745 |       -1.741 |        -1.915 | False       |
| bollinger_fade |      6662 |    4601 |     0.439 |    -1.179 |    0.705 |    2060 |     0.456 |    -1.2   |    0.751 |       -1.657 |        -1.8   | False       |
| donchian       |      8724 |    5894 |     0.412 |    -0.918 |    0.784 |    2829 |     0.428 |    -0.838 |    0.837 |       -1.275 |        -1.413 | False       |

- qualifies (net expectancy > 0 in both periods, at least 150 trades in each, validation range above zero at the adjusted level): 0 of 5
- positive in discovery: 0 of 5; positive in both periods: 0