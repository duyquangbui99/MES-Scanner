# Edges

MES futures, 1 contract, net of costs. Development data 2019-05 to 2026-03-24; holdout untouched. Each edge is Rejected unless it clears every check in `quant/edge_report.py: verdict`; the validation test tightens with the 32 rules tried.

| edge                                   | status   |   trades | P/L      | win   | breakeven   | max DD   |   PF | exp/trade   | report                                |
|:---------------------------------------|:---------|---------:|:---------|:------|:------------|:---------|-----:|:------------|:--------------------------------------|
| Liquidity sweep reversal               | Rejected |     8714 | -$44,874 | 37.6% | 43.2%       | -$45,615 | 0.79 | -$5         | [open](sweep/report.md)               |
| Trend pullback                         | Rejected |     5456 | -$32,124 | 35.5% | 42.3%       | -$34,121 | 0.75 | -$6         | [open](pullback/report.md)            |
| Opening-range breakout                 | Rejected |     1153 | -$2,488  | 49.9% | 52.5%       | -$2,806  | 0.9  | -$2         | [open](orb/report.md)                 |
| VWAP stretch fade                      | Rejected |     5919 | -$33,740 | 45.4% | 52.8%       | -$34,322 | 0.74 | -$6         | [open](vwap_fade/report.md)           |
| RSI(2) trend dip                       | Rejected |     6539 | -$32,036 | 58.1% | 65.4%       | -$33,329 | 0.74 | -$5         | [open](rsi2_trend/report.md)          |
| Bollinger band fade                    | Rejected |     6696 | -$39,519 | 44.4% | 52.5%       | -$39,701 | 0.72 | -$6         | [open](bollinger_fade/report.md)      |
| One-hour breakout                      | Rejected |     8768 | -$39,366 | 41.6% | 47.1%       | -$39,760 | 0.8  | -$4         | [open](donchian/report.md)            |
| Previous-day high/low break            | Rejected |     1547 | -$6,911  | 39.5% | 44.8%       | -$7,836  | 0.8  | -$4         | [open](pd_break/report.md)            |
| EMA 9/21 cross                         | Rejected |     5181 | -$25,760 | 40.0% | 46.0%       | -$26,247 | 0.78 | -$5         | [open](ema_cross/report.md)           |
| Inside-bar break                       | Rejected |     6158 | -$42,812 | 39.6% | 47.8%       | -$43,008 | 0.72 | -$7         | [open](inside_bar/report.md)          |
| Failed opening-range break             | Rejected |     1251 | -$9,452  | 43.2% | 52.2%       | -$9,455  | 0.69 | -$8         | [open](failed_orb/report.md)          |
| Opening gap fade                       | Rejected |      845 | -$3,585  | 47.3% | 52.0%       | -$4,494  | 0.83 | -$4         | [open](gap_fade/report.md)            |
| Late-day momentum                      | Rejected |     1673 | -$8,022  | 39.9% | 46.2%       | -$8,476  | 0.77 | -$5         | [open](late_momentum/report.md)       |
| Overnight-range break                  | Rejected |     1701 | -$5,468  | 42.3% | 45.9%       | -$5,691  | 0.86 | -$3         | [open](on_break/report.md)            |
| NR7 break                              | Rejected |    12309 | -$69,000 | 39.7% | 46.9%       | -$69,188 | 0.74 | -$6         | [open](nr7_break/report.md)           |
| VWAP reclaim                           | Rejected |     3235 | -$19,332 | 38.9% | 46.0%       | -$19,355 | 0.75 | -$6         | [open](vwap_reclaim/report.md)        |
| Scalp demo (win-rate trap)             | Rejected |     6539 | -$35,648 | 74.6% | 83.1%       | -$35,978 | 0.6  | -$5         | [open](scalp_demo/report.md)          |
| Opening-range breakout, held to close  | Rejected |     1105 | +$1,125  | 39.1% | 38.4%       | -$2,134  | 1.03 | +$1         | [open](slow_orb/report.md)            |
| Opening gap continuation               | Rejected |      431 | +$2,935  | 40.4% | 36.5%       | -$885    | 1.18 | +$7         | [open](gap_go/report.md)              |
| Trend-day join at 10:00                | Rejected |      769 | -$2,788  | 37.2% | 39.5%       | -$3,304  | 0.91 | -$4         | [open](trend_day/report.md)           |
| Trend pullback                         | Rejected |     4052 | -$28,854 | 35.1% | 40.2%       | -$29,695 | 0.8  | -$7         | [open](slow_pullback/report.md)       |
| Liquidity sweep reversal               | Rejected |     5358 | -$37,445 | 35.7% | 40.5%       | -$39,292 | 0.82 | -$7         | [open](slow_sweep/report.md)          |
| Overnight-range break                  | Rejected |     1582 | -$3,438  | 37.4% | 38.9%       | -$6,250  | 0.94 | -$2         | [open](slow_on_break/report.md)       |
| Previous-day high/low break            | Rejected |     1460 | -$5,858  | 35.5% | 38.3%       | -$6,170  | 0.89 | -$4         | [open](slow_pd_break/report.md)       |
| EMA 9/21 cross                         | Rejected |     1913 | -$7,431  | 37.5% | 40.1%       | -$8,981  | 0.9  | -$4         | [open](slow_ema_cross/report.md)      |
| First-hour momentum                    | Rejected |     1218 | -$3,349  | 36.3% | 38.0%       | -$4,042  | 0.93 | -$3         | [open](first_hour_momentum/report.md) |
| Overnight drift (long 3 PM to 8:30 AM) | Rejected |     1664 | +$3,772  | 53.8% | 52.7%       | -$6,094  | 1.05 | +$2         | [open](overnight_drift/report.md)     |
| 5m EMA 34 pullback                     | Rejected |    12594 | -$74,202 | 37.3% | 44.3%       | -$74,576 | 0.75 | -$6         | [open](ema34_pullback/report.md)      |
| 5m EMA 34 cross                        | Rejected |     4489 | -$21,611 | 37.4% | 42.9%       | -$22,311 | 0.79 | -$5         | [open](ema34_cross/report.md)         |
| 5m EMA 34 pullback with a pin bar      | Rejected |     1826 | -$11,045 | 38.2% | 45.5%       | -$11,331 | 0.74 | -$6         | [open](ema34_pin/report.md)           |
| Pin bar at key levels                  | Rejected |     2538 | -$18,989 | 35.9% | 44.8%       | -$19,124 | 0.69 | -$7         | [open](pin_at_levels/report.md)       |
| Break and retest                       | Rejected |     2366 | -$11,160 | 38.4% | 43.5%       | -$11,312 | 0.81 | -$5         | [open](break_retest/report.md)        |
