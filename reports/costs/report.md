# Real MES trading costs at the event moments (TBBO, Apr 2025 - Mar 2026)

242 events measured (0 without data). Ticks of 0.25 points; 1 tick = $1.25 on MES. Each event is measured at its 5-minute close t and, for comparison, one minute earlier. A market order sent L seconds after t meets the book quoted before the first trade at or after t + L. The backtests assume: entry at the next minute's open + 1 tick, stop 1 tick beyond its level.

## Quoted spread when the order arrives (ticks)
|                                               |   n |   median |   mean |   one_tick |   p90 |
|:----------------------------------------------|----:|---------:|-------:|-----------:|------:|
| ('FOMC statement (13:00)', '1 minute before') |  14 |        1 |   1.43 |       0.71 |   2.7 |
| ('FOMC statement (13:00)', 'event')           |  14 |        7 |   6    |       0    |   9.4 |
| ('opening gap (9:05)', '1 minute before')     | 113 |        1 |   1    |       1    |   1   |
| ('opening gap (9:05)', 'event')               | 113 |        1 |   1    |       1    |   1   |
| ('thrust bar', '1 minute before')             | 122 |        1 |   1.06 |       0.95 |   1   |
| ('thrust bar', 'event')                       | 122 |        1 |   1.06 |       0.96 |   1   |

## Entry: ticks WORSE than the backtest's assumed fill (open + 1 tick); positive = the backtest was optimistic
|                                                   |   n |   mean | 95% range       |   median |   90th pct |
|:--------------------------------------------------|----:|-------:|:----------------|---------:|-----------:|
| ('FOMC statement (13:00)', '1 minute before', 0)  |  14 |  -0.29 | -0.71 to 0.21   |     -0.5 |        0.7 |
| ('FOMC statement (13:00)', '1 minute before', 1)  |  14 |  -0.14 | -0.43 to 0.21   |      0   |        0.7 |
| ('FOMC statement (13:00)', '1 minute before', 5)  |  14 |  -0.07 | -0.64 to 0.50   |      0   |        1   |
| ('FOMC statement (13:00)', '1 minute before', 30) |  14 |  -0.29 | -2.21 to 1.64   |     -0.5 |        3.7 |
| ('FOMC statement (13:00)', 'event', 0)            |  14 |   2    | 0.29 to 3.93    |      0   |        6.7 |
| ('FOMC statement (13:00)', 'event', 1)            |  14 |   4.93 | 0.07 to 10.64   |      4.5 |       13.2 |
| ('FOMC statement (13:00)', 'event', 5)            |  14 |   1.71 | -4.50 to 7.50   |      2   |        6.7 |
| ('FOMC statement (13:00)', 'event', 30)           |  14 |  -0.07 | -16.00 to 16.43 |     -0.5 |       37.7 |
| ('opening gap (9:05)', '1 minute before', 0)      | 113 |  -0.53 | -0.62 to -0.44  |     -1   |       -0   |
| ('opening gap (9:05)', '1 minute before', 1)      | 113 |  -0.79 | -1.23 to -0.38  |     -1   |        2   |
| ('opening gap (9:05)', '1 minute before', 5)      | 113 |  -1.08 | -1.96 to -0.20  |     -1   |        3.8 |
| ('opening gap (9:05)', '1 minute before', 30)     | 113 |  -1.93 | -4.20 to 0.18   |     -1   |       10.8 |
| ('opening gap (9:05)', 'event', 0)                | 113 |  -0.48 | -0.58 to -0.39  |      0   |       -0   |
| ('opening gap (9:05)', 'event', 1)                | 113 |  -0.41 | -0.82 to 0.00   |      0   |        2   |
| ('opening gap (9:05)', 'event', 5)                | 113 |  -0.63 | -1.56 to 0.29   |     -1   |        4   |
| ('opening gap (9:05)', 'event', 30)               | 113 |   0.72 | -1.76 to 3.19   |      0   |       17   |
| ('thrust bar', '1 minute before', 0)              | 122 |  -0.62 | -0.71 to -0.52  |     -1   |       -0   |
| ('thrust bar', '1 minute before', 1)              | 122 |   0.21 | -0.33 to 0.76   |      0   |        3   |
| ('thrust bar', '1 minute before', 5)              | 122 |   1.98 | 0.24 to 3.65    |      1   |       11   |
| ('thrust bar', '1 minute before', 30)             | 122 |  10.75 | 4.88 to 18.33   |      7   |       27.9 |
| ('thrust bar', 'event', 0)                        | 122 |  -0.55 | -0.66 to -0.44  |     -1   |        0   |
| ('thrust bar', 'event', 1)                        | 122 |  -0.27 | -1.22 to 0.66   |      0   |        4   |
| ('thrust bar', 'event', 5)                        | 122 |   0.01 | -1.63 to 1.64   |      0   |        8   |
| ('thrust bar', 'event', 30)                       | 122 |   0.16 | -4.33 to 5.07   |      0   |       19.9 |

## Entry: ticks paid against the mid-price at the signal (implementation shortfall)
|                                                   |   n |   mean | 95% range       |   median |   90th pct |
|:--------------------------------------------------|----:|-------:|:----------------|---------:|-----------:|
| ('FOMC statement (13:00)', '1 minute before', 0)  |  14 |   0.71 | 0.54 to 0.93    |     0.5  |       1.35 |
| ('FOMC statement (13:00)', '1 minute before', 1)  |  14 |   0.86 | 0.36 to 1.43    |     0.5  |       1.85 |
| ('FOMC statement (13:00)', '1 minute before', 5)  |  14 |   0.93 | 0.39 to 1.46    |     0.75 |       2.5  |
| ('FOMC statement (13:00)', '1 minute before', 30) |  14 |   0.71 | -1.14 to 2.54   |     0.5  |       3.5  |
| ('FOMC statement (13:00)', 'event', 0)            |  14 |   3    | 2.32 to 3.68    |     3.5  |       4.7  |
| ('FOMC statement (13:00)', 'event', 1)            |  14 |   5.93 | 0.86 to 12.14   |     4.5  |      11.6  |
| ('FOMC statement (13:00)', 'event', 5)            |  14 |   2.71 | -2.64 to 7.75   |     2.5  |       7.25 |
| ('FOMC statement (13:00)', 'event', 30)           |  14 |   0.93 | -14.93 to 17.25 |     0.5  |      36.55 |
| ('opening gap (9:05)', '1 minute before', 0)      | 113 |   0.5  | 0.50 to 0.50    |     0.5  |       0.5  |
| ('opening gap (9:05)', '1 minute before', 1)      | 113 |   0.24 | -0.19 to 0.65   |     0.5  |       3.5  |
| ('opening gap (9:05)', '1 minute before', 5)      | 113 |  -0.05 | -0.92 to 0.85   |    -0.5  |       4.5  |
| ('opening gap (9:05)', '1 minute before', 30)     | 113 |  -0.9  | -3.15 to 1.20   |    -0.5  |      12.3  |
| ('opening gap (9:05)', 'event', 0)                | 113 |   0.5  | 0.50 to 0.50    |     0.5  |       0.5  |
| ('opening gap (9:05)', 'event', 1)                | 113 |   0.57 | 0.15 to 0.97    |     0.5  |       2.5  |
| ('opening gap (9:05)', 'event', 5)                | 113 |   0.35 | -0.57 to 1.25   |     0.5  |       5.5  |
| ('opening gap (9:05)', 'event', 30)               | 113 |   1.69 | -0.78 to 4.16   |     0.5  |      18.3  |
| ('thrust bar', '1 minute before', 0)              | 122 |   0.53 | 0.51 to 0.55    |     0.5  |       0.5  |
| ('thrust bar', '1 minute before', 1)              | 122 |   1.36 | 0.82 to 1.93    |     1.5  |       4.5  |
| ('thrust bar', '1 minute before', 5)              | 122 |   3.14 | 1.39 to 4.80    |     1.5  |      12.5  |
| ('thrust bar', '1 minute before', 30)             | 122 |  11.9  | 6.06 to 19.46   |     7.5  |      29.3  |
| ('thrust bar', 'event', 0)                        | 122 |   0.53 | 0.50 to 0.56    |     0.5  |       0.5  |
| ('thrust bar', 'event', 1)                        | 122 |   0.81 | -0.14 to 1.72   |     0.5  |       5.4  |
| ('thrust bar', 'event', 5)                        | 122 |   1.09 | -0.57 to 2.68   |     0.5  |       8.5  |
| ('thrust bar', 'event', 30)                       | 122 |   1.24 | -3.27 to 6.14   |     1.5  |      21.4  |

## Drift during the delay, in the event's direction (ticks; positive = price moved the event's way before the order filled)
|                                                   |   n |   mean | 95% range       |   median |   90th pct |
|:--------------------------------------------------|----:|-------:|:----------------|---------:|-----------:|
| ('FOMC statement (13:00)', '1 minute before', 1)  |  14 |   0    | -0.50 to 0.46   |     0    |       0.85 |
| ('FOMC statement (13:00)', '1 minute before', 5)  |  14 |   0    | -0.54 to 0.50   |     0    |       1.35 |
| ('FOMC statement (13:00)', '1 minute before', 30) |  14 |   0    | -1.82 to 1.82   |     0    |       2.5  |
| ('FOMC statement (13:00)', 'event', 1)            |  14 |   0    | -5.47 to 5.61   |     0    |       5.4  |
| ('FOMC statement (13:00)', 'event', 5)            |  14 |   0    | -5.21 to 5.14   |     0    |       4.55 |
| ('FOMC statement (13:00)', 'event', 30)           |  14 |   0    | -15.89 to 16.36 |     0    |      35.2  |
| ('opening gap (9:05)', '1 minute before', 1)      | 113 |  -0.26 | -0.69 to 0.15   |     0    |       3    |
| ('opening gap (9:05)', '1 minute before', 5)      | 113 |  -0.57 | -1.43 to 0.32   |    -1    |       4    |
| ('opening gap (9:05)', '1 minute before', 30)     | 113 |  -1.41 | -3.66 to 0.69   |    -1    |      11.8  |
| ('opening gap (9:05)', 'event', 1)                | 113 |   0.05 | -0.36 to 0.45   |     0    |       2    |
| ('opening gap (9:05)', 'event', 5)                | 113 |  -0.17 | -1.08 to 0.73   |     0    |       5    |
| ('opening gap (9:05)', 'event', 30)               | 113 |   1.19 | -1.29 to 3.66   |     0    |      17.8  |
| ('thrust bar', '1 minute before', 1)              | 122 |   0.79 | 0.26 to 1.34    |     0.75 |       4    |
| ('thrust bar', '1 minute before', 5)              | 122 |   2.57 | 0.82 to 4.24    |     1    |      12    |
| ('thrust bar', '1 minute before', 30)             | 122 |  11.37 | 5.52 to 18.89   |     7    |      28.8  |
| ('thrust bar', 'event', 1)                        | 122 |   0.27 | -0.68 to 1.19   |     0    |       4.45 |
| ('thrust bar', 'event', 5)                        | 122 |   0.56 | -1.09 to 2.14   |     0    |       8    |
| ('thrust bar', 'event', 30)                       | 122 |   0.69 | -3.81 to 5.59   |     1    |      20.9  |

## Stop slippage (ticks beyond the stop, filled at the book just after the trigger); the backtest assumes 1
|                                                  | hit before the window ends   |   mean slippage (ticks) | 95% range    |   median |   90th pct |
|:-------------------------------------------------|:-----------------------------|------------------------:|:-------------|---------:|-----------:|
| ('FOMC statement (13:00)', '1 minute before', 2) | 13 of 14                     |                    0.23 | 0.00 to 0.69 |        0 |          0 |
| ('FOMC statement (13:00)', '1 minute before', 4) | 13 of 14                     |                    0.08 | 0.00 to 0.23 |        0 |          0 |
| ('FOMC statement (13:00)', '1 minute before', 8) | 7 of 14                      |                    0.29 | 0.00 to 0.57 |        0 |          1 |
| ('FOMC statement (13:00)', 'event', 2)           | 14 of 14                     |                    0.57 | 0.14 to 1.14 |        0 |          2 |
| ('FOMC statement (13:00)', 'event', 4)           | 12 of 14                     |                    0.33 | 0.00 to 0.75 |        0 |          1 |
| ('FOMC statement (13:00)', 'event', 8)           | 8 of 14                      |                    0    | 0.00 to 0.00 |        0 |          0 |
| ('opening gap (9:05)', '1 minute before', 2)     | 96 of 113                    |                    0.03 | 0.00 to 0.07 |        0 |          0 |
| ('opening gap (9:05)', '1 minute before', 4)     | 72 of 113                    |                    0.06 | 0.01 to 0.11 |        0 |          0 |
| ('opening gap (9:05)', '1 minute before', 8)     | 38 of 113                    |                    0.05 | 0.00 to 0.13 |        0 |          0 |
| ('opening gap (9:05)', 'event', 2)               | 89 of 113                    |                    0.04 | 0.01 to 0.09 |        0 |          0 |
| ('opening gap (9:05)', 'event', 4)               | 70 of 113                    |                    0.04 | 0.00 to 0.11 |        0 |          0 |
| ('opening gap (9:05)', 'event', 8)               | 32 of 113                    |                    0.06 | 0.00 to 0.16 |        0 |          0 |
| ('thrust bar', '1 minute before', 2)             | 83 of 122                    |                    0.07 | 0.02 to 0.14 |        0 |          0 |
| ('thrust bar', '1 minute before', 4)             | 56 of 122                    |                    0.07 | 0.02 to 0.14 |        0 |          0 |
| ('thrust bar', '1 minute before', 8)             | 28 of 122                    |                    0.36 | 0.07 to 0.82 |        0 |          1 |
| ('thrust bar', 'event', 2)                       | 100 of 122                   |                    0.16 | 0.03 to 0.39 |        0 |          0 |
| ('thrust bar', 'event', 4)                       | 78 of 122                    |                    0.08 | 0.01 to 0.18 |        0 |          0 |
| ('thrust bar', 'event', 8)                       | 49 of 122                    |                    0.08 | 0.02 to 0.16 |        0 |          0 |

## Limits
- TBBO records the book only at trades; quote changes between trades are not seen. The book a market order meets is the one quoted before the next trade.
- One contract: MES top-of-book size is not the binding constraint at this size. Larger orders would pay more.
- Delay is assumed (0, 1, 5, 30 s), not measured. A webhook-to-broker path should be timed before choosing one.
- Limit-order targets cannot be tested without queue position; the backtests' 'trade a tick through' rule is unchanged.
- No ordinary full sessions were bought: 'one minute before' each event is the comparison, and it is not an ordinary moment either (for thrust bars it is inside the thrust bar).
