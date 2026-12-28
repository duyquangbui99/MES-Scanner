# Replay parity: live-style snapshots against the research's batch computation

Each session is replayed one finished 1-minute bar at a time into the reference engine, which keeps only the 50 sessions before it (what a live process would load). At every 5-minute close in the forecast hours (8:35 CT to an hour before flat-by) every unrounded value behind the snapshot (all twelve forecasts with their intervals, price, ATR, VWAP, the six levels, gap, trend, relative volume and volatility) is compared with the research's frames computed on the whole history. Tolerance 1e-6. MES development data only.

**Result: 1,491 snapshots over 24 sessions, 0 mismatched values.** Median time per snapshot: 0.17 s.

| session    | kind                                                    |   snapshots |   with forecast |   mismatched values |   seconds per snapshot |
|:-----------|:--------------------------------------------------------|------------:|----------------:|--------------------:|-----------------------:|
| 2019-09-16 | ordinary (random)                                       |          65 |               0 |                   0 |                   0.16 |
| 2020-01-23 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2020-09-22 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2021-11-17 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2021-12-14 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2021-12-28 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2022-08-15 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2023-10-02 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2023-10-13 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2024-03-14 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2024-10-09 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2025-01-15 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2025-02-24 | ordinary (random)                                       |          65 |              65 |                   0 |                   0.17 |
| 2025-03-10 | daylight-saving Monday                                  |          65 |              65 |                   0 |                   0.17 |
| 2025-04-07 | high volatility                                         |          65 |              65 |                   0 |                   0.17 |
| 2025-11-03 | daylight-saving Monday                                  |          65 |              65 |                   0 |                   0.17 |
| 2025-12-10 | FOMC day                                                |          65 |              65 |                   0 |                   0.17 |
| 2025-12-16 | roll day (first day of a new contract); jobs-report day |          65 |               0 |                   0 |                   0.16 |
| 2025-12-24 | half day (stock-market half day, halts 12:15)           |          32 |              32 |                   0 |                   0.17 |
| 2026-01-13 | CPI day                                                 |          65 |              65 |                   0 |                   0.17 |
| 2026-01-20 | after a holiday half session                            |          65 |              65 |                   0 |                   0.17 |
| 2026-02-16 | half day (holiday session, halts 12:00)                 |          29 |              29 |                   0 |                   0.17 |
| 2026-03-17 | roll day (first day of a new contract)                  |          65 |               0 |                   0 |                   0.16 |
| 2026-03-18 | FOMC day                                                |          65 |              65 |                   0 |                   0.17 |
