# Edges

MES futures, 1 contract, net of costs. Development data 2019-05 to 2026-03-24; holdout untouched. Each edge is Rejected unless it clears every check in `quant/edge_report.py: verdict`; the validation test tightens with the 32 rules tried.

| edge                                   | status   |   trades | P/L      | win   | breakeven   | max DD   |   PF | exp/trade   | report                                |
|:---------------------------------------|:---------|---------:|:---------|:------|:------------|:---------|-----:|:------------|:--------------------------------------|
| Liquidity sweep reversal               | Rejected |     8684 | -$43,516 | 37.7% | 43.2%       | -$44,254 | 0.8  | -$5         | [open](sweep/report.md)               |
| Trend pullback                         | Rejected |     5424 | -$32,194 | 35.6% | 42.4%       | -$34,191 | 0.75 | -$6         | [open](pullback/report.md)            |
| Opening-range breakout                 | Rejected |     2235 | -$8,756  | 46.4% | 51.2%       | -$8,871  | 0.83 | -$4         | [open](orb/report.md)                 |
| VWAP stretch fade                      | Rejected |     5896 | -$33,668 | 45.4% | 52.8%       | -$34,250 | 0.74 | -$6         | [open](vwap_fade/report.md)           |
| RSI(2) trend dip                       | Rejected |     6461 | -$32,229 | 58.1% | 65.4%       | -$33,522 | 0.73 | -$5         | [open](rsi2_trend/report.md)          |
| Bollinger band fade                    | Rejected |     6661 | -$39,496 | 44.4% | 52.6%       | -$39,679 | 0.72 | -$6         | [open](bollinger_fade/report.md)      |
| One-hour breakout                      | Rejected |     8723 | -$38,910 | 41.7% | 47.1%       | -$39,304 | 0.8  | -$4         | [open](donchian/report.md)            |
| Previous-day high/low break            | Rejected |     1539 | -$7,410  | 39.2% | 44.9%       | -$8,276  | 0.79 | -$5         | [open](pd_break/report.md)            |
| EMA 9/21 cross                         | Rejected |     5155 | -$25,546 | 40.1% | 46.1%       | -$26,032 | 0.78 | -$5         | [open](ema_cross/report.md)           |
| Inside-bar break                       | Rejected |     6127 | -$42,455 | 39.7% | 47.8%       | -$42,651 | 0.72 | -$7         | [open](inside_bar/report.md)          |
| Failed opening-range break             | Rejected |     1731 | -$11,856 | 44.3% | 52.6%       | -$11,856 | 0.72 | -$7         | [open](failed_orb/report.md)          |
| Opening gap fade                       | Rejected |      842 | -$3,684  | 47.3% | 52.1%       | -$4,592  | 0.82 | -$4         | [open](gap_fade/report.md)            |
| Late-day momentum                      | Rejected |     1670 | -$8,074  | 39.9% | 46.3%       | -$8,529  | 0.77 | -$5         | [open](late_momentum/report.md)       |
| Overnight-range break                  | Rejected |     1697 | -$5,487  | 42.3% | 45.9%       | -$5,710  | 0.86 | -$3         | [open](on_break/report.md)            |
| NR7 break                              | Rejected |    12232 | -$68,083 | 39.8% | 47.0%       | -$68,271 | 0.75 | -$6         | [open](nr7_break/report.md)           |
| VWAP reclaim                           | Rejected |     3223 | -$19,261 | 38.9% | 46.0%       | -$19,284 | 0.75 | -$6         | [open](vwap_reclaim/report.md)        |
| Scalp demo (win-rate trap)             | Rejected |     6461 | -$35,734 | 74.6% | 83.2%       | -$36,065 | 0.59 | -$6         | [open](scalp_demo/report.md)          |
| Opening-range breakout, held to close  | Rejected |     2089 | -$5,045  | 36.3% | 37.8%       | -$5,781  | 0.94 | -$2         | [open](slow_orb/report.md)            |
| Opening gap continuation               | Rejected |      429 | +$3,006  | 40.3% | 36.3%       | -$885    | 1.19 | +$7         | [open](gap_go/report.md)              |
| Trend-day join at 10:00                | Rejected |      767 | -$2,716  | 37.2% | 39.4%       | -$3,178  | 0.91 | -$4         | [open](trend_day/report.md)           |
| Trend pullback                         | Rejected |     4028 | -$28,852 | 35.2% | 40.3%       | -$29,694 | 0.8  | -$7         | [open](slow_pullback/report.md)       |
| Liquidity sweep reversal               | Rejected |     5325 | -$35,861 | 36.0% | 40.5%       | -$37,800 | 0.83 | -$7         | [open](slow_sweep/report.md)          |
| Overnight-range break                  | Rejected |     1576 | -$3,425  | 37.4% | 38.8%       | -$6,250  | 0.94 | -$2         | [open](slow_on_break/report.md)       |
| Previous-day high/low break            | Rejected |     1450 | -$5,789  | 35.3% | 38.0%       | -$6,101  | 0.89 | -$4         | [open](slow_pd_break/report.md)       |
| EMA 9/21 cross                         | Rejected |     1904 | -$7,319  | 37.6% | 40.2%       | -$8,892  | 0.9  | -$4         | [open](slow_ema_cross/report.md)      |
| First-hour momentum                    | Rejected |     1218 | -$3,349  | 36.3% | 38.0%       | -$4,042  | 0.93 | -$3         | [open](first_hour_momentum/report.md) |
| Overnight drift (long 3 PM to 8:30 AM) | Rejected |     1664 | +$3,772  | 53.8% | 52.7%       | -$6,094  | 1.05 | +$2         | [open](overnight_drift/report.md)     |
| 5m EMA 34 pullback                     | Rejected |    12509 | -$73,792 | 37.4% | 44.4%       | -$74,166 | 0.75 | -$6         | [open](ema34_pullback/report.md)      |
| 5m EMA 34 cross                        | Rejected |     4459 | -$21,398 | 37.5% | 43.0%       | -$22,098 | 0.79 | -$5         | [open](ema34_cross/report.md)         |
| 5m EMA 34 pullback with a pin bar      | Rejected |     1816 | -$10,920 | 38.2% | 45.5%       | -$11,206 | 0.74 | -$6         | [open](ema34_pin/report.md)           |
| Pin bar at key levels                  | Rejected |     2534 | -$19,154 | 35.8% | 44.7%       | -$19,289 | 0.69 | -$8         | [open](pin_at_levels/report.md)       |
| Break and retest                       | Rejected |     2359 | -$11,230 | 38.3% | 43.5%       | -$11,382 | 0.81 | -$5         | [open](break_retest/report.md)        |
