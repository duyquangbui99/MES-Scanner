"""Daily study (one trade a day): what the open and the overnight session say about the day, and the overnight hold after it.

Two targets, each with features that are known when the trade is placed:
  rth        buy/sell the 8:30 AM CT open, flat at the 3 PM CT open.  Features known at 8:30: the gap, the overnight move and range,
             yesterday's session, recent trend, recent volatility, weekday.
  overnight  buy/sell the 3 PM CT open, flat at the next trading day's 8:30 open.  Features known at 15:00: today's session.
Every feature uses only data before the trade. Rolls: a day whose neighbouring prices come from a different contract has no
gap or overnight return (blank), never a price difference across contracts. Costs are the baseline's: 1 point a round trip.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from quant import features as qf

RTH_FEATURES = ["gap", "on_ret", "on_range", "on_pos", "prev_rth_ret", "prev_range", "ret5", "vol20", "gap_z", "dow1", "dow2", "dow3", "dow4"]
ON_FEATURES = ["rth_ret", "gap", "pos_in_range", "range", "ret5", "vol20", "dow1", "dow2", "dow3", "dow4"]


def daily_table(bars: pd.DataFrame, cfg) -> pd.DataFrame:
    """One row per trading day: the 8:30 open, the 15:00 open, the session range, the overnight range, and everything derived."""
    mod = qf.minute_of_day(bars.index)
    day = bars["trading_day"]
    open_830 = bars[(mod >= 510) & (mod < 540)].groupby(day).first()
    at_1500 = bars[(mod >= 900) & (mod < 960)].groupby(day).first()
    rth = bars[(mod >= 510) & (mod < 900)].groupby(day).agg(h=("h", "max"), l=("l", "min"))
    on = bars[(mod < 510) | (mod >= 1020)]
    on_g = on.groupby(day)
    d = pd.DataFrame({"segment": bars.groupby(day)["segment"].first(), "o830": open_830["o"], "c15": at_1500["o"], "rth_h": rth["h"], "rth_l": rth["l"],
                      "on_open": on_g["o"].first(), "on_h": on_g["h"].max(), "on_l": on_g["l"].min()}).dropna(subset=["o830", "c15", "on_open"])
    same_prev = d["segment"].eq(d["segment"].shift())
    same_next = d["segment"].eq(d["segment"].shift(-1))
    d["prev_c15"] = d["c15"].shift().where(same_prev)
    d["next_o830"] = d["o830"].shift(-1).where(same_next)
    d["rth_pts"], d["on_pts"] = d["c15"] - d["o830"], d["next_o830"] - d["c15"]
    d["rth_ret"] = d["rth_pts"] / d["o830"]
    d["range"] = (d["rth_h"] - d["rth_l"]) / d["o830"]
    d["gap"] = (d["o830"] - d["prev_c15"]) / d["o830"]
    d["close_to_close"] = d["c15"] / d["prev_c15"] - 1
    # the same-contract overnight (5 PM to 8:30 AM), which exists even on a roll day
    d["on_ret"] = (d["o830"] - d["on_open"]) / d["o830"]
    d["on_range"] = (d["on_h"] - d["on_l"]) / d["o830"]
    d["on_pos"] = ((d["o830"] - d["on_l"]) / (d["on_h"] - d["on_l"]).replace(0, np.nan)).clip(0, 1)
    d["pos_in_range"] = ((d["c15"] - d["rth_l"]) / (d["rth_h"] - d["rth_l"]).replace(0, np.nan)).clip(0, 1)
    # trend and volatility: today's own values are excluded for the 8:30 features (shifted) and included for the 15:00 ones
    d["prev_rth_ret"], d["prev_range"] = d["rth_ret"].shift(), d["range"].shift()
    d["ret5_incl"] = d["close_to_close"].rolling(5, min_periods=4).sum()
    d["vol20_incl"] = d["range"].rolling(20, min_periods=15).mean()
    d["ret5"], d["vol20"] = d["ret5_incl"].shift(), d["vol20_incl"].shift()
    d["gap_z"] = d["gap"] / d["vol20"]
    for k in range(1, 5):
        d[f"dow{k}"] = (d.index.day_of_week == k).astype(float)  # Tuesday .. Friday; Monday is the baseline
    return d


def target_set(d: pd.DataFrame, which: str) -> pd.DataFrame:
    """Rows that can be traded and scored for one target, with features, outcome in points and in return, and the day the outcome is known."""
    if which == "rth":
        t = d[RTH_FEATURES + ["rth_pts", "rth_ret"]].rename(columns={"rth_pts": "pts", "rth_ret": "ret"})
        t["resolved"] = d.index
        feats = RTH_FEATURES
    else:
        t = d.copy()
        t["ret5"], t["vol20"] = d["ret5_incl"], d["vol20_incl"]  # known at 15:00 on the same day
        t["pts"], t["ret"] = d["on_pts"], d["on_pts"] / d["c15"]
        t = t[ON_FEATURES + ["pts", "ret"]]
        t["resolved"] = pd.Series(d.index, index=d.index).shift(-1)  # the next trading day's open
        feats = ON_FEATURES
    t = t.dropna(subset=feats + ["pts", "ret", "resolved"])
    t.attrs["features"] = feats
    return t


def walk_forward(t: pd.DataFrame, make_model, kind: str, first_test_year: int = 2022, shuffle: np.random.Generator | None = None) -> pd.Series:
    """Out-of-sample prediction for every day from `first_test_year` on: each calendar year is predicted by a model fitted only on
    earlier days whose outcome was already known before that year began. `shuffle` permutes the training outcomes (a null control)."""
    feats = t.attrs["features"]
    preds = []
    for year in sorted(set(t.index.year[t.index.year >= first_test_year])):
        start = pd.Timestamp(f"{year}-01-01")
        train = t[(t["resolved"] < start)]
        test = t[(t.index >= start) & (t.index < pd.Timestamp(f"{year + 1}-01-01"))]
        if len(train) < 300 or test.empty:
            continue
        y = (train["ret"] * 100).to_numpy() if kind == "ridge" else (train["ret"] > 0).to_numpy().astype(int)
        if shuffle is not None:
            y = shuffle.permutation(y)
        m = make_model()
        m.fit(train[feats].to_numpy(), y)
        p = m.predict(test[feats].to_numpy()) if kind == "ridge" else m.predict_proba(test[feats].to_numpy())[:, 1] - 0.5
        preds.append(pd.Series(p, index=test.index))
    return pd.concat(preds) if preds else pd.Series(dtype=float)


def pnl(t: pd.DataFrame, side: pd.Series, cost: float) -> pd.Series:
    """Net points per day for a +1/-1/0 position (0 = no trade), costs charged only when a trade is taken."""
    side = side.reindex(t.index).fillna(0)
    return side * t["pts"] - np.where(side != 0, cost, 0.0)
