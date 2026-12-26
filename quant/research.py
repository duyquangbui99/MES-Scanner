"""Event research engine: what does price do after an event, compared with what it does after a random entry in the same conditions?

No entries, stops or targets are assumed. For every occurrence of an event (quant/events.py) we measure, from the open of the 1-minute
bar after the event candle closes (the entry reference), in the event's implied direction:
  * forward return after 1, 3, 5, 10, 15, 30 and 60 minutes
  * MFE and MAE (best and worst excursion) over 15, 30 and 60 minutes
  * first-passage: whether +X or -X points is reached first within 60 minutes, X = 2, 5, 10, 20 (a bar that reaches both is 'both')
Every number is compared with the MATCHED random baseline: the average over all 5-minute closes in the same half-hour of the day, the same
volatility bucket and the same 15m trend sign, taken in the same direction. Effects are tested two-sided with a bootstrap that resamples
whole trading days (events on a day are not independent), and the family of tests is corrected for false discoveries (Benjamini-Hochberg).
Tradable outcomes subtract transaction costs. All thresholds below are fixed in advance.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from quant import calendar as cal
from quant import features as qf

HORIZONS = (1, 3, 5, 10, 15, 30, 60)
EXCURSION_WINDOWS = (15, 30, 60)
LEVELS = (2, 5, 10, 20)  # first-passage distances, in points
WINDOW = 60              # minutes: the first-passage and bracket window
DAY_OPEN, DAY_LEN = 510, 450  # the grid covers 8:30-16:00 CT, 450 one-minute slots
VOL_EDGES = (0.8, 1.25)  # ATR against its average at that time of day over the previous 20 sessions: low / normal / high
RV_EDGES = (0.7, 1.5)    # volume against the same: low / normal / high
HALF_HOUR = 30
N_VOL_DECILES = 10       # finer volatility matching for the baseline (audit finding 8)
MIN_STRATUM = 30         # a finer stratum with fewer random entries than this falls back to the three-bucket one
COARSE_TIMES = [("open 8:30-9:30", 510, 570), ("morning 9:30-11:00", 570, 660), ("midday 11:00-13:00", 660, 780), ("afternoon 13:00-14:00", 780, 840)]


# --- features known at each 5m close ------------------------------------------------------------------------------------------------


def add_research_columns(f: pd.DataFrame) -> pd.DataFrame:
    """Relative volume, relative volatility, the 15m trend sign and the time bucket of each 5m candle. Every baseline is the average of the
    same time-of-day slot over the PREVIOUS 20 sessions (at least 10 of them), so nothing from today or later leaks in."""
    f = f.copy()
    for col, name in (("v", "rel_vol"), ("atr", "atr_rel")):
        grid = f.pivot_table(index="trading_day", columns="open_mod", values=col, aggfunc="first")
        base = grid.rolling(20, min_periods=10).mean().shift(1).stack()
        keys = pd.MultiIndex.from_arrays([f["trading_day"], f["open_mod"]])
        f[name] = f[col].to_numpy() / base.reindex(keys).to_numpy()
    f["vol_bucket"] = np.select([f["atr_rel"].isna(), f["atr_rel"] < VOL_EDGES[0], f["atr_rel"] < VOL_EDGES[1]], [-1, 0, 1], 2)
    f["rv_bucket"] = np.select([f["rel_vol"].isna(), f["rel_vol"] < RV_EDGES[0], f["rel_vol"] < RV_EDGES[1]], [-1, 0, 1], 2)
    f["trend_sign"] = np.where(f["ema_slope3"].isna(), np.nan, np.sign(f["ema_slope3"]))
    f["time_bucket"] = (f["decision_mod"] - DAY_OPEN) // HALF_HOUR
    return f


def strata_key(time_bucket, vol_bucket, trend_sign) -> np.ndarray:
    return (np.asarray(time_bucket) * 100 + np.asarray(vol_bucket) * 10 + (np.asarray(trend_sign) + 1)).astype(int)


# --- the dense minute grid and the outcomes ---------------------------------------------------------------------------------------


class Grid:
    """8:30-16:00 CT one-minute open/high/low/close for every trading day, with a minute that had no trades carried forward as a flat bar
    at the previous close, so that 'k minutes later' is exactly k slots later. Nothing is ever filled from a LATER price: slots before the
    day's first trade stay empty (audit finding 1). `first_slot` is the first traded minute and `end_slot` the calendar halt
    (quant/calendar.py), so no window may start before the first trade or run past the halt (finding 4)."""

    def __init__(self, bars: pd.DataFrame):
        mod = qf.minute_of_day(bars.index)
        sel = bars[(mod >= DAY_OPEN) & (mod < DAY_OPEN + DAY_LEN)]
        self.days = pd.Index(sorted(sel["trading_day"].unique()))
        r = self.days.get_indexer(sel["trading_day"])
        c = qf.minute_of_day(sel.index) - DAY_OPEN
        shape = (len(self.days), DAY_LEN)
        arrays = {}
        for k in ("o", "h", "l", "c"):
            a = np.full(shape, np.nan)
            a[r, c] = sel[k].to_numpy()
            arrays[k] = a
        traded = ~np.isnan(arrays["c"])
        close = pd.DataFrame(arrays["c"]).ffill(axis=1).to_numpy()  # forward only
        for k in ("o", "h", "l"):
            arrays[k] = np.where(np.isnan(arrays[k]), close, arrays[k])
        self.O, self.H, self.L = arrays["o"], arrays["h"], arrays["l"]
        self.first_slot = np.where(traded.any(axis=1), traded.argmax(axis=1), DAY_LEN)
        self.end_slot = np.minimum(cal.halt_minute(self.days), DAY_OPEN + DAY_LEN) - DAY_OPEN

    def valid(self, d: np.ndarray, m: np.ndarray, window: int = WINDOW) -> np.ndarray:
        """True where a `window`-minute look-ahead from slot m fits between the day's first trade and its halt."""
        d, m = np.asarray(d), np.asarray(m)
        ok = d >= 0
        dd = np.where(ok, d, 0)
        return ok & (m >= self.first_slot[dd]) & (m + window <= self.end_slot[dd] - 1)

    def day_index(self, trading_day) -> np.ndarray:
        return self.days.get_indexer(pd.DatetimeIndex(trading_day))


def outcomes(grid: Grid, d: np.ndarray, m: np.ndarray, chunk: int = 20000) -> pd.DataFrame:
    """Forward behaviour from the 1-minute bar at grid slot `m` on day `d`, in the LONG convention (up is positive): the return after each
    horizon, the highest high and lowest low over each excursion window, and the first-passage code for each level
    (1 = +X first, -1 = -X first, 2 = both reached inside the same bar, 0 = neither within the window)."""
    d, m = np.asarray(d), np.asarray(m)
    assert grid.valid(d, m).all(), "every window must start at or after the day's first trade and end before its halt"
    n = len(d)
    cols = {f"ret_{h}": np.empty(n) for h in HORIZONS}
    cols.update({f"mu_{w}": np.empty(n) for w in EXCURSION_WINDOWS})
    cols.update({f"md_{w}": np.empty(n) for w in EXCURSION_WINDOWS})
    cols.update({f"fp_{x}": np.empty(n, dtype=np.int8) for x in LEVELS})
    offs = np.arange(WINDOW)
    for a in range(0, n, chunk):
        s = slice(a, a + chunk)
        dd, mm = d[s], m[s]
        entry = grid.O[dd, mm]
        for h in HORIZONS:
            cols[f"ret_{h}"][s] = grid.O[dd, mm + h] - entry
        up = grid.H[dd[:, None], mm[:, None] + offs] - entry[:, None]
        dn = grid.L[dd[:, None], mm[:, None] + offs] - entry[:, None]
        for w in EXCURSION_WINDOWS:
            cols[f"mu_{w}"][s] = up[:, :w].max(axis=1)
            cols[f"md_{w}"][s] = dn[:, :w].min(axis=1)
        for x in LEVELS:
            hit_up, hit_dn = up >= x, dn <= -x
            iu = np.where(hit_up.any(axis=1), hit_up.argmax(axis=1), WINDOW + 1)
            idn = np.where(hit_dn.any(axis=1), hit_dn.argmax(axis=1), WINDOW + 1)
            cols[f"fp_{x}"][s] = np.where(iu < idn, 1, np.where(idn < iu, -1, np.where(iu == WINDOW + 1, 0, 2)))
    return pd.DataFrame(cols)


def directional(t: pd.DataFrame) -> pd.DataFrame:
    """Re-express long-convention outcomes in each row's own direction (`side`): returns, MFE and MAE (both positive magnitudes), first-passage
    favourable/adverse/both indicators, the first-passage edge (favourable minus adverse), and the +/-X bracket result with a time exit at 60 minutes."""
    out = pd.DataFrame(index=t.index)
    d = t["side"].to_numpy()
    for h in HORIZONS:
        out[f"x_ret_{h}"] = d * t[f"ret_{h}"]
    for w in EXCURSION_WINDOWS:
        out[f"mfe_{w}"] = np.where(d > 0, t[f"mu_{w}"], -t[f"md_{w}"])
        out[f"mae_{w}"] = np.where(d > 0, -t[f"md_{w}"], t[f"mu_{w}"])
    for x in LEVELS:
        c = t[f"fp_{x}"].to_numpy()
        fav, adv = ((c == 1) & (d > 0)) | ((c == -1) & (d < 0)), ((c == -1) & (d > 0)) | ((c == 1) & (d < 0))
        out[f"fav_{x}"], out[f"adv_{x}"], out[f"both_{x}"] = fav.astype(float), adv.astype(float), (c == 2).astype(float)
        out[f"fpedge_{x}"] = fav.astype(float) - adv.astype(float)
        out[f"brk_{x}"] = np.where(fav, float(x), np.where(adv | (c == 2), -float(x), out["x_ret_60"]))  # a bar touching both counts as a loss
    return out


METRICS = [f"x_ret_{h}" for h in HORIZONS] + [f"fpedge_{x}" for x in LEVELS] + [f"brk_{x}" for x in LEVELS] + \
          [f"mfe_{w}" for w in EXCURSION_WINDOWS] + [f"mae_{w}" for w in EXCURSION_WINDOWS] + \
          [f"{k}_{x}" for k in ("fav", "adv", "both") for x in LEVELS]


# --- building the tables --------------------------------------------------------------------------------------------------------------


def decision_rows(f: pd.DataFrame, cfg) -> pd.DataFrame:
    """Every 5m close that could host an event: decision inside the entry window, ATR, relative volume and trend known, day not degraded."""
    until = cal.entry_until_minute(f["trading_day"], cfg.session.entry_until_min, cfg.session.flat_by_min)
    g = f[(f["decision_mod"] >= cfg.session.entry_from_min) & (f["decision_mod"] < until)]
    ok = g["atr"].notna() & g["rel_vol"].notna() & g["atr_rel"].notna() & g["trend_sign"].notna() & ~g["degraded_day"]
    return g[ok]


def with_outcomes(rows: pd.DataFrame, grid: Grid) -> pd.DataFrame:
    """Attach the long-convention outcomes to rows that carry `trading_day` and `decision_mod`."""
    d = grid.day_index(rows["trading_day"])
    m = rows["decision_mod"].to_numpy() - DAY_OPEN
    keep = grid.valid(d, m)
    rows, d, m = rows[keep], d[keep], m[keep]
    out = outcomes(grid, d, m)
    out.index = rows.index
    res = pd.concat([rows, out], axis=1)
    res.attrs["dropped_outside_session"] = int((~keep).sum())
    return res


def build_pool(f: pd.DataFrame, grid: Grid, cfg) -> pd.DataFrame:
    """All candidate random entries, with outcomes."""
    p = with_outcomes(decision_rows(f, cfg), grid)
    p["key"] = strata_key(p["time_bucket"], p["vol_bucket"], p["trend_sign"])
    return p


def build_events(f: pd.DataFrame, events: pd.DataFrame, grid: Grid, cfg) -> tuple[pd.DataFrame, int]:
    """Events with their conditions and outcomes. Returns (table, number dropped for missing conditions)."""
    feat = f[["segment", "avail", "decision_mod", "time_bucket", "vol_bucket", "rv_bucket", "trend_sign", "atr_rel", "rel_vol", "degraded_day"]]
    e = events.merge(feat, left_on=["segment", "decision"], right_on=["segment", "avail"], how="left").drop(columns="avail")
    ok = e[["time_bucket", "vol_bucket", "trend_sign"]].notna().all(axis=1) & (e["vol_bucket"] >= 0) & (e["rv_bucket"] >= 0)
    dropped = int((~ok).sum())
    e = e[ok].reset_index(drop=True)
    e = with_outcomes(e, grid)
    e["key"] = strata_key(e["time_bucket"], e["vol_bucket"], e["trend_sign"])
    return e, dropped


def fine_key(t: pd.DataFrame, edges: np.ndarray) -> np.ndarray:
    """Stratum on half-hour x relative-ATR decile (edges from the pool) x 15m trend sign."""
    dec = np.searchsorted(edges, t["atr_rel"].to_numpy())
    return (t["time_bucket"].to_numpy() * 1000 + dec * 10 + (t["trend_sign"].to_numpy() + 1)).astype(int)


def baseline_table(pool: pd.DataFrame, exclude: np.ndarray | None = None) -> dict:
    """Matched-baseline mean of every metric per stratum, for direction +1 and -1. `exclude` drops pool rows first (the event under test,
    so it is not part of its own baseline: audit finding 8). Strata are half-hour x relative-ATR decile x trend sign; a stratum with fewer
    than MIN_STRATUM entries falls back to half-hour x three volatility buckets x trend sign (`key`)."""
    p = pool if exclude is None else pool[~np.asarray(exclude)]
    edges = np.quantile(p["atr_rel"], np.linspace(0, 1, N_VOL_DECILES + 1)[1:-1])
    fine = fine_key(p, edges)
    out = {"edges": edges}
    for side in (1, -1):
        t = directional(p.assign(side=side))[METRICS]
        out[side] = {"fine": t.groupby(fine).mean(), "fine_n": pd.Series(fine).value_counts(), "coarse": t.groupby(p["key"].to_numpy()).mean()}
    return out


def attach_baseline(ev: pd.DataFrame, base: dict) -> pd.DataFrame:
    """Add the directional metrics, and b_<metric>: what a random entry in the same conditions and direction gets on average."""
    out = pd.concat([ev, directional(ev)], axis=1)
    fk = fine_key(out, base["edges"])
    b = np.empty((len(out), len(METRICS)))
    for side in (1, -1):
        m = out["side"].to_numpy() == side
        tab = base[side]
        fine = tab["fine"].reindex(fk[m]).to_numpy()
        enough = (tab["fine_n"].reindex(fk[m]).fillna(0).to_numpy() >= MIN_STRATUM)[:, None]
        coarse = tab["coarse"].reindex(out.loc[m, "key"].to_numpy()).to_numpy()
        b[m] = np.where(enough, fine, coarse)
    return pd.concat([out, pd.DataFrame(b, columns=[f"b_{c}" for c in METRICS], index=out.index)], axis=1)


# --- statistics ----------------------------------------------------------------------------------------------------------------------


def cluster_stats(x: np.ndarray, day_codes: np.ndarray, reps: int = 4000, seed: int = 1) -> dict:
    """Mean of x with a 95% range and a two-sided p-value, resampling whole trading days with replacement."""
    x = np.asarray(x, float)
    ok = ~np.isnan(x)
    x, day_codes = x[ok], np.asarray(day_codes)[ok]
    if len(x) < 2:
        return {"n": len(x), "mean": np.nan, "lo": np.nan, "hi": np.nan, "p": np.nan}
    _, inv = np.unique(day_codes, return_inverse=True)
    s, c = np.bincount(inv, weights=x), np.bincount(inv)
    rng = np.random.default_rng(seed)
    idx = rng.integers(len(s), size=(reps, len(s)))
    means = s[idx].sum(axis=1) / c[idx].sum(axis=1)
    p = 2 * (min((means <= 0).sum(), (means >= 0).sum()) + 1) / (reps + 1)
    return {"n": len(x), "mean": float(s.sum() / c.sum()), "lo": float(np.percentile(means, 2.5)), "hi": float(np.percentile(means, 97.5)), "p": float(min(p, 1.0))}


def cluster_codes(days, by: str = "week") -> np.ndarray:
    """Resampling units: whole weeks by default (volatility clusters across days, so days are not independent: audit finding 9), or days."""
    d = pd.DatetimeIndex(pd.to_datetime(days))
    return pd.factorize(d.to_period("W") if by == "week" else d)[0]


def bh_fdr(p: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg q-values: the false-discovery rate at which each test would just be accepted."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    ranked = p[order] * len(p) / (np.arange(len(p)) + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty_like(q)
    out[order] = np.minimum(q, 1.0)
    return out


def random_baseline_draws(ev: pd.DataFrame, pool: pd.DataFrame, reps: int = 200, seed: int = 3, edges: np.ndarray | None = None) -> pd.DataFrame:
    """The matched random-entry distribution of the mean directional return: every event is replaced, `reps` times, by a random pool entry from
    its own stratum (same half-hour, volatility bucket, trend sign) taken in the event's direction. Rows are draws, columns the horizons."""
    rng = np.random.default_rng(seed)
    rets = pool[[f"ret_{h}" for h in HORIZONS]].to_numpy()
    if edges is None:
        edges = np.quantile(pool["atr_rel"], np.linspace(0, 1, N_VOL_DECILES + 1)[1:-1])
    pf, ef = fine_key(pool, edges), fine_key(ev, edges)
    fine_groups, coarse_groups = pd.Series(range(len(pool))).groupby(pf).indices, pool.reset_index(drop=True).groupby("key").indices
    use_fine = np.array([len(fine_groups.get(k, ())) >= MIN_STRATUM for k in ef])
    ev_key = np.where(use_fine, ef, -ev["key"].to_numpy() - 1)  # negative keys mark a coarse stratum
    total = np.zeros((reps, len(HORIZONS)))
    n = 0
    for key, idx in pd.Series(range(len(ev))).groupby(ev_key).indices.items():
        pool_idx = fine_groups.get(key) if key >= 0 else coarse_groups.get(-key - 1)
        if pool_idx is None:
            continue
        side = ev["side"].to_numpy()[idx][None, :, None]
        draws = rets[pool_idx[rng.integers(len(pool_idx), size=(reps, len(idx)))]]  # reps x events x horizons
        total += (draws * side).sum(axis=1)
        n += len(idx)
    return pd.DataFrame(total / max(n, 1), columns=[f"x_ret_{h}" for h in HORIZONS])


# --- the tests --------------------------------------------------------------------------------------------------------------------


def effect_tests(ev: pd.DataFrame, reps: int = 4000, seed: int = 1, cluster: str = "week") -> pd.DataFrame:
    """Does the event differ from the matched random baseline? One two-sided test per forward-return horizon and per first-passage level
    (the first-passage edge is P(+X first) - P(-X first) in the event's direction). Resamples whole weeks (or days)."""
    codes = cluster_codes(ev["trading_day"], cluster)
    rows = []
    for metric in [f"x_ret_{h}" for h in HORIZONS] + [f"fpedge_{x}" for x in LEVELS]:
        r = cluster_stats((ev[metric] - ev[f"b_{metric}"]).to_numpy(), codes, reps, seed)
        rows.append({"test": metric.replace("x_ret_", "ret_").replace("fpedge_", "fp_"), "metric": metric, **r,
                     "event_mean": float(ev[metric].mean()), "baseline_mean": float(ev[f"b_{metric}"].mean())})
    return pd.DataFrame(rows)


def net_tests(ev: pd.DataFrame, cost: float, reps: int = 4000, seed: int = 1, cluster: str = "week") -> pd.DataFrame:
    """Tradable outcomes after `cost` points per round trip, against zero: a time exit after each horizon, and a +/-X bracket (stop and target
    X points away, a bar touching both counted as a loss, a time exit at 60 minutes if neither is reached)."""
    codes = cluster_codes(ev["trading_day"], cluster)
    rows = []
    for metric in [f"x_ret_{h}" for h in HORIZONS] + [f"brk_{x}" for x in LEVELS]:
        r = cluster_stats((ev[metric] - cost).to_numpy(), codes, reps, seed)
        rows.append({"test": "net_" + metric.replace("x_ret_", "ret_"), "metric": metric, **r})
    return pd.DataFrame(rows)


# --- volatility expansion (pre-registration v1) ---------------------------------------------------------------------------------------


def range_ratio(eb: pd.DataFrame, window: int = 60) -> np.ndarray:
    """Per event: the price range over the next `window` minutes (MFE + MAE, the highest high minus the lowest low) divided by the matched
    baseline's average range, minus 1. +0.2 means a 20% wider range than after a random entry in the same conditions."""
    return ((eb[f"mfe_{window}"] + eb[f"mae_{window}"]) / (eb[f"b_mfe_{window}"] + eb[f"b_mae_{window}"]) - 1).to_numpy()


def stop_touch_rate(t: pd.DataFrame, atr_multiple: float) -> np.ndarray:
    """Per row, in the row's own direction: did the adverse excursion within 60 minutes reach `atr_multiple` x ATR (a stop would have been touched)?"""
    adverse = np.where(t["side"].to_numpy() > 0, -t["md_60"].to_numpy(), t["mu_60"].to_numpy())
    return (adverse >= atr_multiple * t["atr"].to_numpy()).astype(float)


def stop_touch_baseline(ev: pd.DataFrame, pool: pd.DataFrame, atr_multiple: float) -> np.ndarray:
    """What share of matched random entries (same stratum, the event's direction) touch the same ATR-multiple stop within 60 minutes, per event."""
    out = np.empty(len(ev))
    for side in (1, -1):
        rate = stop_touch_rate(pool.assign(side=side), atr_multiple)
        table = pd.Series(rate, index=pool.index).groupby(pool["key"]).mean()
        m = ev["side"].to_numpy() == side
        out[m] = table.reindex(ev.loc[m, "key"]).to_numpy()
    return out
