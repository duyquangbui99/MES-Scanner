"""CME equity-index futures calendar: which sessions close early, and when trading halts.

WHICH days close early comes from the `CME_Equity` calendar of pandas_market_calendars, a published schedule known in advance (so using
it is not hindsight). WHEN they halt is not reliable in that library (it says 12:00 CT for all of them), so the halt time follows the
exchange's two kinds of short session, checked minute by minute against every early close in the ES (2010-19) and MES (2019-26) bars:
  * a US holiday on which CME still trades (NYSE closed): halts 12:00 CT; up to 2012-09-03 the holiday halt was 10:30 CT
    (the vendor data has no bars at all for the holiday sessions from 2012-11 to 2014-02, so the exact switch date is unknown)
  * a day the stock market closes early (NYSE 13:00 ET: July 3, the day after Thanksgiving, Christmas Eve): halts 12:15 CT
  * plus the overrides below, where the bars show the market traded normally.
All times are America/Chicago minutes of the day. A normal session halts at 16:00 for the daily maintenance break.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

CT = "America/Chicago"
NORMAL_HALT = 16 * 60
RTH_CLOSE = 15 * 60
FIRST, LAST = "2010-01-01", "2027-12-31"
HOLIDAY_HALT, OLD_HOLIDAY_HALT, NYSE_EARLY_HALT = 12 * 60, 10 * 60 + 30, 12 * 60 + 15
OLD_HOLIDAY_UNTIL = pd.Timestamp("2012-09-03")

# The library lists these as early closes, but the bars traded normally into the afternoon, so they are treated as full sessions.
OVERRIDES: dict[str, int] = {
    "2012-07-03": NORMAL_HALT,  # library: 12:00 CT; ES bars until 16:29 CT, 3% of the day's volume after 12:15
}


@lru_cache(maxsize=1)
def _halts() -> pd.Series:
    import pandas_market_calendars as mcal

    sched = mcal.get_calendar("CME_Equity").schedule(start_date=FIRST, end_date=LAST)
    days = pd.DatetimeIndex(sched.index).normalize()
    close = sched["market_close"].dt.tz_convert(CT)
    early = ((close.dt.hour * 60 + close.dt.minute) < RTH_CLOSE).to_numpy()
    nyse = mcal.get_calendar("NYSE")
    nyse_sched = nyse.schedule(start_date=FIRST, end_date=LAST)
    nyse_open = days.isin(pd.DatetimeIndex(nyse_sched.index).normalize())
    holiday = np.where(days <= OLD_HOLIDAY_UNTIL, OLD_HOLIDAY_HALT, HOLIDAY_HALT)
    halt = pd.Series(np.where(~early, NORMAL_HALT, np.where(~nyse_open, holiday, NYSE_EARLY_HALT)), index=days, name="halt")
    for day, m in OVERRIDES.items():
        halt.loc[pd.Timestamp(day)] = m
    return halt


def halt_minute(days) -> np.ndarray:
    """Minute of the day (CT) at which each trading day's session halts: 960 normally, earlier on an early-close day.
    A day missing from the calendar (it should not happen inside the data) is treated as normal."""
    idx = pd.DatetimeIndex(pd.to_datetime(days)).normalize()
    return _halts().reindex(idx).fillna(NORMAL_HALT).astype(int).to_numpy()


def early_close(days) -> np.ndarray:
    return halt_minute(days) < RTH_CLOSE


def flat_by_minute(days, flat_by: int) -> np.ndarray:
    """The time a position must be flat: the configured flat-by time, or the halt on an early-close day."""
    return np.minimum(flat_by, halt_minute(days))


def entry_until_minute(days, entry_until: int, flat_by: int) -> np.ndarray:
    """The last entry time: the configured one, moved earlier on an early-close day by the same distance it normally keeps from flat-by."""
    return np.minimum(entry_until, flat_by_minute(days, flat_by) - (flat_by - entry_until))
