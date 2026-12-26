"""Phase 0 data layer: loading, cleaning, rollover, resampling, quality report, holdout.

Input is what scripts/fetch_databento.py wrote: 1-minute bars of every contract, raw prices, UTC bar-OPEN time.

Rules this module enforces (PLAN.md sections 3 and 5):
  * Raw contract prices are kept. Nothing is back-adjusted. The roll table records the price gap at every roll,
    and every bar carries a `segment` id that changes at a roll: never compute a level or indicator across segments.
  * The front month for a trading day is picked from the PREVIOUS day's volume, so no future information leaks in.
  * Higher timeframes are built here from 1-minute bars; each carries `avail`, the time it closes. Use a bar only
    when decision_time >= avail.
  * The most recent months are split off as a holdout that is not loaded by default.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

CT = "America/Chicago"
MONTH = {"H": 3, "M": 6, "U": 9, "Z": 12}
FIRST_YEAR = 2019  # MES and MNQ launched in 2019: the one-digit year in a contract code is the first such year at or after this
TIMEFRAMES = (1, 2, 3, 5, 10, 15, 30, 60)  # divisors of an hour (or an hour): UTC and Chicago differ by whole hours, so buckets line up in both
BAR_COLUMNS = ["o", "h", "l", "c", "v"]


# --- contracts -------------------------------------------------------------------------------------------------------


def is_outright(symbols: pd.Series, root: str) -> pd.Series:
    """True for MESZ6, False for the calendar spreads (MESH6-MESM6) that a parent-symbol request also returns."""
    return symbols.str.fullmatch(rf"{root}[HMUZ]\d")


def expiry_key(symbol: str, first_year: int = FIRST_YEAR) -> int:
    """Orders contracts by expiry month: MESZ9 < MESH0 < MESM0. Works for any root.

    The contract code has one year digit, so the decade comes from where the data starts: `first_year` is the first year in the
    file, and a digit means the first year at or after it with that last digit (ESZ0 is 2010 in data that starts in 2010)."""
    month, digit = symbol[-2], int(symbol[-1])
    return (first_year + (digit - first_year) % 10) * 12 + MONTH[month]


def expiry_month(symbol: str, first_year: int = FIRST_YEAR) -> tuple[int, int]:
    """(year, month) the contract expires in, the decade resolved as in expiry_key."""
    month, digit = symbol[-2], int(symbol[-1])
    return first_year + (digit - first_year) % 10, MONTH[month]


def roll_day(symbol: str, first_year: int = FIRST_YEAR) -> pd.Timestamp:
    """CME's published roll date for an equity-index contract: 8 calendar days before expiry (the third Friday of the expiry month), so a
    Thursday. The contract stays front month through that day; the next one takes over from the following session (see
    calendar_front_months)."""
    year, month = expiry_month(symbol, first_year)
    first = pd.Timestamp(year=year, month=month, day=1)
    third_friday = first + pd.Timedelta(days=(4 - first.day_of_week) % 7 + 14)
    return third_friday - pd.Timedelta(days=8)


# Roll rule per instrument, chosen ONLY on the liquidity of the traded contract (audit/check_rolls.py, development data): on the days the rule
# trades a contract that is not the day's volume leader, how small is its share? ES: the calendar rule misses 2 days, both at 49%; the
# volume rule misses 36 at a median 33%. MES: the calendar rule misses 15 days at a median 11% (minimum 4%) because MES volume has crossed
# a session later since 2022; the volume rule misses 28 at a median 35% (minimum 18%), so a day late in a liquid contract beats a day early in
# an illiquid one.
DEFAULT_ROLL = {"ES": "calendar", "MES": "volume", "MNQ": "volume"}


# --- trading day -----------------------------------------------------------------------------------------------------


def trading_day(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """CME trading day of each bar: the session opens 5 PM Chicago and belongs to the NEXT calendar date.

    Wall-clock arithmetic (not an absolute +7h), so a daylight-saving change cannot shift a bar into the wrong day."""
    local = index.tz_convert(CT).tz_localize(None)
    return (local + pd.Timedelta(hours=7)).normalize()


# --- loading ---------------------------------------------------------------------------------------------------------


def load_raw(raw_dir: Path | str, root: str) -> pd.DataFrame:
    files = sorted(Path(raw_dir).glob(f"{root}_*.parquet"))
    if not files:
        raise FileNotFoundError(f"no {root}_*.parquet in {raw_dir}")
    df = pd.concat(pd.read_parquet(f) for f in files).sort_index(kind="stable")
    if df.index.tz is None or str(df.index.tz) != "UTC":
        raise ValueError("raw bars must be indexed by UTC time")
    return df


# --- rollover --------------------------------------------------------------------------------------------------------


def front_months(df: pd.DataFrame, first_year: int = FIRST_YEAR) -> tuple[pd.Series, list[pd.Timestamp]]:
    """Contract to trade on each trading day, chosen from the previous day's volume.

    A contract is never replaced by an earlier-expiring one, so volume noise cannot flip back and forth around a roll.
    The first day in the data has no previous day and is dropped. Returns (day -> contract, days skipped because the
    chosen contract printed nothing that day)."""
    vol = df.groupby(["trading_day", "symbol"], sort=True)["v"].sum()
    days = list(vol.index.get_level_values(0).unique())
    chosen: dict[pd.Timestamp, str] = {}
    skipped: list[pd.Timestamp] = []
    current: str | None = None
    for prev, day in zip(days, days[1:]):
        by_volume = vol.loc[prev]
        best = by_volume.idxmax()
        if current is None or expiry_key(best, first_year) > expiry_key(current, first_year):
            current = best
        if (day, current) in vol.index:
            chosen[day] = current
        else:
            skipped.append(day)
    return pd.Series(chosen, name="contract"), skipped


def calendar_front_months(df: pd.DataFrame, first_year: int = FIRST_YEAR) -> tuple[pd.Series, list[pd.Timestamp]]:
    """Contract to trade on each trading day by the roll calendar: a contract is front month up to and including its CME roll date, and the
    next one from the first session after it. That is where volume actually crosses over: in every roll of the development data (MES 2019-26,
    ES 2010-19) the next contract first has the larger volume in the session after the roll date, and only 5% (MES) / 21% (ES) of it on the
    roll date itself. Known in advance, so a live system follows it exactly. If the chosen contract printed nothing on a day (it should not
    happen), the next one that did is used and the day is reported."""
    contracts = sorted(df["symbol"].unique(), key=lambda c: expiry_key(c, first_year))
    rolls = [roll_day(c, first_year) for c in contracts]
    have = set(zip(df["trading_day"], df["symbol"]))
    chosen, fallback = {}, []
    for day in sorted(df["trading_day"].unique()):
        k = next((i for i, r in enumerate(rolls) if day <= r), None)
        if k is None:
            continue
        pick = next((c for c in contracts[k:] if (day, c) in have), None)
        if pick is None:
            continue
        if pick != contracts[k]:
            fallback.append(day)
        chosen[day] = pick
    return pd.Series(chosen, name="contract"), fallback


def roll_table(df: pd.DataFrame, chosen: pd.Series) -> pd.DataFrame:
    """One row per roll: the price gap between the old and new contract at the last minute both traded before the roll.

    The gap is the real difference between the two prices, which is why indicators must not span it."""
    days = list(chosen.index)
    rows = []
    for prev, day in zip(days, days[1:]):
        old, new = chosen[prev], chosen[day]
        if old == new:
            continue
        before = df.index < df.index[df["trading_day"] == day].min()  # strictly before the roll day opens
        window = df[before & df["symbol"].isin([old, new]) & (df["trading_day"] >= prev)]
        closes = window["c"].set_axis(pd.MultiIndex.from_arrays([window.index, window["symbol"]])).unstack()
        both = closes.dropna() if {old, new} <= set(closes.columns) else closes.iloc[0:0]
        row = {"roll_day": day, "old": old, "new": new, "last_common": pd.NaT, "old_close": float("nan"), "new_close": float("nan")}
        if len(both):
            row.update(last_common=both.index[-1], old_close=both[old].iloc[-1], new_close=both[new].iloc[-1])
        rows.append(row)
    out = pd.DataFrame(rows, columns=["roll_day", "old", "new", "last_common", "old_close", "new_close"])
    out["gap"] = out["new_close"] - out["old_close"]
    return out


def continuous(df: pd.DataFrame, root: str, roll: str = "volume") -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Front-month 1-minute bars with raw prices, plus the roll table and counts of what was dropped.

    roll="volume": the previous session's volume leader (a day after the crossover); roll="calendar": the session after CME's roll date.
    build_clean picks per instrument from DEFAULT_ROLL.

    Columns: o h l c v, contract, segment (0, 1, 2 ... changes at each roll), trading_day."""
    n_all = len(df)
    df = df[is_outright(df["symbol"], root)].copy()
    df["trading_day"] = trading_day(df.index)
    if roll == "calendar":
        chosen, skipped = calendar_front_months(df, df.index.min().year)
    else:
        chosen, skipped = front_months(df, df.index.min().year)
    on_day = df["trading_day"].map(chosen)
    bars = df[df["symbol"] == on_day].drop(columns=["symbol", "instrument_id"], errors="ignore")
    day_contract = chosen[chosen != chosen.shift()]
    bars["contract"] = bars["trading_day"].map(chosen)
    segment_of_day = (chosen != chosen.shift()).cumsum() - 1
    bars["segment"] = bars["trading_day"].map(segment_of_day).astype("int32")
    bars = bars[BAR_COLUMNS + ["contract", "segment", "trading_day"]]
    info = {
        "bars_in": n_all,
        "spread_bars_dropped": int(n_all - len(df)),
        "other_contract_bars_dropped": int(len(df) - len(bars)),
        "roll_rule": roll,
        "days_off_the_rule": [d.date().isoformat() for d in skipped],
        "contracts_used": int(len(day_contract)),
    }
    return bars, roll_table(df, chosen), info


def flag_degraded(bars: pd.DataFrame, days: set[str] | list[str]) -> pd.DataFrame:
    """Marks bars whose UTC date the vendor reports as degraded (data/degraded_days.json). Nothing is dropped here."""
    bars = bars.copy()
    bars["degraded"] = pd.Index(bars.index.strftime("%Y-%m-%d")).isin(set(days))
    return bars


# --- quality ---------------------------------------------------------------------------------------------------------


def bad_prices(df: pd.DataFrame) -> pd.Series:
    return (df.h < df.l) | (df.o > df.h) | (df.o < df.l) | (df.c > df.h) | (df.c < df.l) | (df.o <= 0) | (df.v < 0)


def quality(bars: pd.DataFrame, max_gap: int = 5) -> dict:
    """Structure checks on clean bars. A minute with no trades is legitimate, so a gap is only reported past `max_gap` minutes.

    The 4-5 PM Chicago break sits between two trading days, so it never counts as a gap."""
    t = bars.index.to_series()
    same_day = bars["trading_day"].eq(bars["trading_day"].shift()) & bars["segment"].eq(bars["segment"].shift())
    step = t.diff().dt.total_seconds().div(60).where(same_day)
    last_bar = t.shift().dt.tz_convert(CT)
    # Until mid-2021 the equity-index futures paused daily from 3:15 to 3:30 PM Chicago: 15 minutes with no bars, by schedule
    halt = (step == 16) & (last_bar.dt.hour == 15) & (last_bar.dt.minute == 14)
    wide = (step > max_gap) & ~halt
    gap_after = t.shift()[wide]  # the last bar before each gap
    gap_minutes = (step[wide] - 1).astype(int)

    per_day = bars.assign(t=bars.index).groupby("trading_day").agg(n=("c", "size"), first=("t", "min"))
    first_local = per_day["first"].dt.tz_convert(CT)
    late_open = per_day[(first_local.dt.hour * 60 + first_local.dt.minute) > 17 * 60 + 15]  # first bar after 5:15 PM CT: holiday, or a daylight-saving error
    by_year = per_day.groupby(per_day.index.year)["n"].agg(days="size", mean_minutes="mean")
    by_year["gaps"] = pd.Series(gap_after.dt.tz_convert(CT).dt.year.to_numpy()).value_counts().reindex(by_year.index, fill_value=0).to_numpy()
    return {
        "bars": len(bars),
        "days": len(per_day),
        "first": bars.index.min().isoformat(),
        "last": bars.index.max().isoformat(),
        "duplicate_times": int(bars.index.duplicated().sum()),
        "bad_prices": int(bad_prices(bars).sum()),
        "price_range": [float(bars["l"].min()), float(bars["h"].max())],
        "minutes_per_day": per_day["n"].quantile([0.1, 0.5, 0.9]).tolist(),
        "short_days_under_600_minutes": [d.date().isoformat() for d in per_day.index[per_day["n"] < 600]],
        "days_opening_after_17_15_ct": [d.date().isoformat() for d in late_open.index],
        "scheduled_halt_gaps": int(halt.sum()),
        "halt_last_seen": halt[halt].index.max().isoformat() if halt.any() else None,
        "gaps_over_limit": int(wide.sum()),
        "largest_gaps": [{"after": gap_after[i].isoformat(), "minutes_missing": int(m)} for i, m in gap_minutes.nlargest(10).items()],
        "by_year": {int(y): {"days": int(r.days), "mean_minutes": round(float(r.mean_minutes), 1), "gaps": int(r.gaps)} for y, r in by_year.iterrows()},
        "degraded_days_in_data": int(bars.loc[bars["degraded"], "trading_day"].nunique()) if "degraded" in bars else None,
    }


# --- resampling ------------------------------------------------------------------------------------------------------


def resample(bars: pd.DataFrame, minutes: int) -> pd.DataFrame:
    """Higher-timeframe bars from 1-minute bars. Index is the bucket's OPEN time; `avail` is when it closes.

    A bucket never spans a roll (it is grouped per segment). `n` is how many 1-minute bars it holds, which can be less
    than `minutes` because a minute with no trades has no bar."""
    if minutes not in TIMEFRAMES:
        raise ValueError(f"timeframe must be one of {TIMEFRAMES}")
    bucket = bars.index.floor(f"{minutes}min")
    g = bars.groupby([bars["segment"].to_numpy(), bucket], sort=True)
    out = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), n=("o", "size"),
                contract=("contract", "first"), trading_day=("trading_day", "first"))
    out.index.names = ["segment", "t"]
    out = out.reset_index(level="segment").sort_index()
    out["avail"] = out.index + pd.Timedelta(minutes=minutes)
    return out


# --- holdout and storage ---------------------------------------------------------------------------------------------


def split_holdout(bars: pd.DataFrame, months: int = 9) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Splits by trading day: the last `months` months become the holdout. Returns (development, holdout, last development day)."""
    cutoff = bars["trading_day"].max() - pd.DateOffset(months=months)
    return bars[bars["trading_day"] <= cutoff], bars[bars["trading_day"] > cutoff], cutoff


def build_clean(raw_dir: Path | str, out_dir: Path | str, root: str, holdout_months: int = 9, degraded_days: list[str] | None = None,
                holdout_name: str | None = None, roll: str | None = None) -> dict:
    """raw Parquet -> data/clean/<root>_1m.parquet (development), data/holdout/<root>_1m.parquet, roll table, report.

    The report holds structure statistics only (gaps, counts), no returns or performance, so writing it does not
    peek at the holdout."""
    out_dir = Path(out_dir)
    bars, rolls, info = continuous(load_raw(raw_dir, root), root, roll or DEFAULT_ROLL.get(root, "volume"))
    bars = flag_degraded(bars, degraded_days or [])
    dev, hold, cutoff = split_holdout(bars, holdout_months)
    (out_dir / "clean").mkdir(parents=True, exist_ok=True)
    (out_dir / "holdout").mkdir(parents=True, exist_ok=True)
    dev.to_parquet(out_dir / "clean" / f"{root}_1m.parquet")
    hold.to_parquet(out_dir / "holdout" / (holdout_name or f"{root}_1m.parquet"))  # a new name keeps a spent holdout file untouched
    rolls.to_parquet(out_dir / "clean" / f"{root}_rolls.parquet")
    report = {
        "root": root, **info,
        "holdout": {"months": holdout_months, "last_development_day": cutoff.date().isoformat(), "bars": len(hold), "days": int(hold["trading_day"].nunique())},
        "development": {"bars": len(dev), "days": int(dev["trading_day"].nunique())},
        "rolls": {"count": len(rolls), "largest_abs_gap": float(rolls["gap"].abs().max()) if len(rolls) else None, "missing_gap": int(rolls["gap"].isna().sum())},
        "quality": quality(bars),
    }
    (out_dir / "clean" / f"{root}_report.json").write_text(json.dumps(report, indent=2, default=str))
    return report


def load_clean(clean_dir: Path | str, root: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Development bars and the roll table. The holdout is not reachable from here."""
    clean_dir = Path(clean_dir)
    return pd.read_parquet(clean_dir / f"{root}_1m.parquet"), pd.read_parquet(clean_dir / f"{root}_rolls.parquet")


def load_holdout(holdout_dir: Path | str, root: str, *, final_evaluation: bool, name: str | None = None) -> pd.DataFrame:
    """Only for the single final run at the end of Phase 2. Tuning against it makes it useless as a test."""
    if not final_evaluation:
        raise PermissionError("the holdout is for the final evaluation only; pass final_evaluation=True once the model is frozen")
    return pd.read_parquet(Path(holdout_dir) / (name or f"{root}_1m.parquet"))
