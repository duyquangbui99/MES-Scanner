import numpy as np
import pandas as pd
import pytest

from quant import research as rs


def grid_from(O, H, L, first=0, end=None):
    g = rs.Grid.__new__(rs.Grid)
    g.O, g.H, g.L = np.asarray(O, float), np.asarray(H, float), np.asarray(L, float)
    g.days = pd.Index(pd.to_datetime(["2026-03-02"] * len(g.O)) + pd.to_timedelta(np.arange(len(g.O)), unit="D"))
    g.first_slot = np.full(len(g.O), first)
    g.end_slot = np.full(len(g.O), rs.DAY_LEN if end is None else end)
    return g


def ramp_grid():
    i = np.arange(rs.DAY_LEN)
    p = 100 + 0.1 * i
    return grid_from([p], [p + 0.1], [p - 0.05])


# --- the grid and the outcomes ------------------------------------------------------------------------------------------------------


def test_forward_returns_excursions_and_first_passage_on_a_ramp():
    g = ramp_grid()
    o = rs.outcomes(g, np.array([0]), np.array([10])).iloc[0]
    assert o["ret_5"] == pytest.approx(0.5) and o["ret_60"] == pytest.approx(6.0)        # the open k minutes later minus the entry open
    assert o["mu_15"] == pytest.approx(1.5) and o["md_15"] == pytest.approx(-0.05)       # highest high of slots 10..24, lowest low
    assert o["fp_2"] == 1 and o["fp_5"] == 1 and o["fp_10"] == 0 and o["fp_20"] == 0     # +2 and +5 reached, +10 not reached within 60 minutes


def test_first_passage_codes_for_down_first_and_both_in_one_bar():
    n = rs.DAY_LEN
    flat = np.full(n, 100.0)
    H, L = flat.copy(), flat.copy()
    L[13] = 97.5                 # three minutes in, -2.5 is reached with nothing above
    g = grid_from([flat], [H], [L])
    assert rs.outcomes(g, np.array([0]), np.array([10]))["fp_2"].iloc[0] == -1
    H2, L2 = flat.copy(), flat.copy()
    H2[15], L2[15] = 103.0, 97.0  # one bar reaches both +2 and -2
    assert rs.outcomes(grid_from([flat], [H2], [L2]), np.array([0]), np.array([10]))["fp_2"].iloc[0] == 2
    H3, L3 = flat.copy(), flat.copy()
    H3[12], L3[12] = 102.5, 99.9; H3[14], L3[14] = 100, 97.0    # up first, down later
    assert rs.outcomes(grid_from([flat], [H3], [L3]), np.array([0]), np.array([10]))["fp_2"].iloc[0] == 1


def test_a_window_that_does_not_fit_the_day_is_refused():
    with pytest.raises(AssertionError):
        rs.outcomes(ramp_grid(), np.array([0]), np.array([rs.DAY_LEN - 30]))


def test_the_grid_never_fills_from_the_future_and_drops_windows_outside_the_session():
    idx = pd.date_range("2026-03-03 08:30", periods=450, freq="1min", tz="America/Chicago").tz_convert("UTC")
    p = 100 + 0.1 * np.arange(450)
    bars = pd.DataFrame({"o": p, "h": p + 0.1, "l": p - 0.05, "c": p + 0.05}, index=idx)
    bars["trading_day"] = pd.Timestamp("2026-03-03")
    late_start = bars.drop(bars.index[:3])                                   # no trades 8:30-8:32
    g = rs.Grid(late_start)
    assert np.isnan(g.O[0, :3]).all() and g.first_slot[0] == 3               # left empty, not back-filled with 8:33's price
    rows = pd.DataFrame({"trading_day": [pd.Timestamp("2026-03-03")] * 3, "decision_mod": [510, 513, 840]})
    out = rs.with_outcomes(rows, g)
    assert out["decision_mod"].tolist() == [513, 840] and out.attrs["dropped_outside_session"] == 1


def test_an_early_close_day_ends_the_grid_at_the_halt():
    idx = pd.date_range("2026-11-27 08:30", periods=225, freq="1min", tz="America/Chicago").tz_convert("UTC")  # the day after Thanksgiving
    p = np.full(225, 100.0)
    bars = pd.DataFrame({"o": p, "h": p, "l": p, "c": p}, index=idx)
    bars["trading_day"] = pd.Timestamp("2026-11-27")
    g = rs.Grid(bars)
    assert g.end_slot[0] == 12 * 60 + 15 - rs.DAY_OPEN                       # halts 12:15 CT
    rows = pd.DataFrame({"trading_day": [pd.Timestamp("2026-11-27")] * 2, "decision_mod": [660, 680]})  # 11:00 fits, 11:20 would run past 12:15
    assert rs.with_outcomes(rows, g)["decision_mod"].tolist() == [660]


def test_the_grid_carries_a_missing_minute_forward_as_a_flat_bar():
    idx = pd.date_range("2026-03-03 08:30", periods=450, freq="1min", tz="America/Chicago").tz_convert("UTC")
    p = 100 + 0.1 * np.arange(450)
    bars = pd.DataFrame({"o": p, "h": p + 0.1, "l": p - 0.05, "c": p + 0.05}, index=idx)
    bars["trading_day"] = pd.Timestamp("2026-03-03")
    gap = bars.drop(bars.index[12])
    g = rs.Grid(gap)
    assert g.O[0, 12] == g.H[0, 12] == g.L[0, 12] == pytest.approx(p[11] + 0.05)   # the previous close
    assert g.O[0, 13] == pytest.approx(p[13])                                       # k slots later is still k minutes later


def test_directional_flips_a_short_and_counts_a_two_sided_bar_as_a_loss():
    t = pd.DataFrame({"side": [1, -1, -1, 1], "ret_60": [3.0, 3.0, -3.0, 0.5], "fp_2": [1, 1, 1, 2], "fp_5": [0, 0, 0, 0]})
    for h in rs.HORIZONS:
        t[f"ret_{h}"] = t["ret_60"]
    for w in rs.EXCURSION_WINDOWS:
        t[f"mu_{w}"], t[f"md_{w}"] = 4.0, -1.0
    for x in rs.LEVELS:
        if f"fp_{x}" not in t:
            t[f"fp_{x}"] = 0
    d = rs.directional(t)
    assert d["x_ret_60"].tolist() == [3.0, -3.0, 3.0, 0.5]
    assert d["fav_2"].tolist() == [1, 0, 0, 0] and d["adv_2"].tolist() == [0, 1, 1, 0] and d["both_2"].tolist() == [0, 0, 0, 1]
    assert d["fpedge_2"].tolist() == [1, -1, -1, 0]
    assert d["brk_2"].tolist() == [2.0, -2.0, -2.0, -2.0]        # +X, -X, -X, and 'both' as a loss
    assert d["brk_5"].tolist() == [3.0, -3.0, 3.0, 0.5]          # neither level reached: the 60-minute exit
    assert d["mfe_15"].tolist() == [4.0, 1.0, 1.0, 4.0] and d["mae_15"].tolist() == [1.0, 4.0, 4.0, 1.0]  # a short's best move is down


# --- conditions with no look-ahead -----------------------------------------------------------------------------------------------


def frame_of_days(vols, atrs):
    rows = []
    for i, (v, a) in enumerate(zip(vols, atrs)):
        rows.append({"trading_day": pd.Timestamp("2026-01-01") + pd.Timedelta(days=i), "open_mod": 600, "decision_mod": 605, "v": v, "atr": a, "ema_slope3": 1.0})
    return pd.DataFrame(rows)


def test_relative_volume_uses_only_earlier_sessions_and_needs_ten_of_them():
    f = rs.add_research_columns(frame_of_days([100] * 25 + [1000] + [100] * 4, [2.0] * 30))
    assert f["rel_vol"].iloc[:10].isna().all() and f["rel_vol"].iloc[10] == pytest.approx(1.0)
    assert f["rel_vol"].iloc[25] == pytest.approx(10.0)                     # today's 1000 against the prior 100s
    assert f["rel_vol"].iloc[26] == pytest.approx(100 / ((19 * 100 + 1000) / 20))  # the spike enters tomorrow's baseline, not its own
    changed = rs.add_research_columns(frame_of_days([100] * 25 + [1000] + [5000] * 4, [2.0] * 30))
    assert changed["rel_vol"].iloc[25] == f["rel_vol"].iloc[25]             # the future cannot move an earlier value


def test_buckets():
    f = rs.add_research_columns(frame_of_days([100] * 14 + [100, 100, 100], [2.0] * 14 + [1.0, 2.0, 3.0]))
    assert f["vol_bucket"].iloc[14:].tolist() == [0, 1, 2] and f["vol_bucket"].iloc[0] == -1


# --- statistics ----------------------------------------------------------------------------------------------------------------------


def test_benjamini_hochberg_q_values():
    q = rs.bh_fdr(np.array([0.01, 0.04, 0.03, 0.005]))
    assert q == pytest.approx([0.02, 0.04, 0.04, 0.02])
    assert rs.bh_fdr(np.array([0.5]))[0] == 0.5


def test_cluster_bootstrap_widens_when_days_share_a_shock_and_detects_a_real_shift():
    rng = np.random.default_rng(0)
    days = np.repeat(np.arange(100), 20)
    shock = np.repeat(rng.normal(0, 1, 100), 20)
    x = shock + rng.normal(0, 0.1, 2000)
    clustered = rs.cluster_stats(x, days, reps=1000)
    naive = rs.cluster_stats(x, np.arange(2000), reps=1000)
    assert (clustered["hi"] - clustered["lo"]) > 3 * (naive["hi"] - naive["lo"])
    assert rs.cluster_stats(rng.normal(0.5, 1, 2000), np.arange(2000), reps=1000)["p"] < 0.01


def synthetic_pool(days=250, seed=0):
    rng = np.random.default_rng(seed)
    steps = rng.normal(0, 0.4, (days, rs.DAY_LEN))
    p = 4000 + np.cumsum(steps, axis=1)
    O = p
    H, L = p + np.abs(rng.normal(0, 0.2, p.shape)), p - np.abs(rng.normal(0, 0.2, p.shape))
    g = grid_from(O, H, L)
    m = np.tile(np.arange(0, 331, 5), days)
    rows = pd.DataFrame({"trading_day": np.repeat(g.days, 67), "decision_mod": rs.DAY_OPEN + m})
    rows["time_bucket"] = m // 30
    rows["vol_bucket"], rows["trend_sign"] = rng.integers(0, 3, len(rows)), rng.integers(-1, 2, len(rows))
    rows["atr_rel"] = rng.lognormal(0, 0.3, len(rows))
    pool = rs.with_outcomes(rows, g)
    pool["key"] = rs.strata_key(pool["time_bucket"], pool["vol_bucket"], pool["trend_sign"])
    return pool


def test_random_events_are_not_flagged_more_often_than_chance():
    """Calibration: events drawn at random from the pool, with random directions, must show no effect against the matched baseline."""
    pool = synthetic_pool()
    base = rs.baseline_table(pool)
    rng = np.random.default_rng(5)
    hits, effects = 0, []
    for trial in range(80):
        ev = pool.iloc[rng.choice(len(pool), 400, replace=False)].copy()
        ev["side"] = rng.choice([-1, 1], len(ev))
        ev = rs.attach_baseline(ev, base)
        t = rs.effect_tests(ev, reps=600, seed=trial).set_index("test")
        hits += t.loc["ret_30", "p"] < 0.05
        effects.append(t.loc["ret_30", "mean"])
    assert hits / 80 <= 0.15                      # nominal 5%; the bootstrap is slightly liberal with 400 events
    assert abs(np.mean(effects)) < 0.05           # no systematic effect


def test_an_event_with_a_planted_edge_is_found():
    pool = synthetic_pool(seed=2)
    base = rs.baseline_table(pool)
    rng = np.random.default_rng(1)
    ev = pool.iloc[rng.choice(len(pool), 1500, replace=False)].copy()
    ev["side"] = 1
    ev["ret_30"] += 0.8                            # a built-in drift after the event
    t = rs.effect_tests(rs.attach_baseline(ev, base), reps=1000).set_index("test")
    assert t.loc["ret_30", "p"] < 0.01 and t.loc["ret_30", "mean"] == pytest.approx(0.8, abs=0.25)
    assert t.loc["ret_1", "p"] > 0.01              # nothing planted at one minute


def test_random_baseline_draws_center_on_the_matched_baseline():
    pool = synthetic_pool(days=120, seed=4)
    ev = pool.sample(500, random_state=1).copy()
    ev["side"] = 1
    draws = rs.random_baseline_draws(ev, pool, reps=300)
    expected = rs.attach_baseline(ev, rs.baseline_table(pool))["b_x_ret_30"].mean()
    assert draws["x_ret_30"].mean() == pytest.approx(expected, abs=0.1)


def test_the_baseline_can_leave_the_event_out_and_matches_on_finer_volatility():
    pool = synthetic_pool(days=600, seed=9)  # about 120 random entries per finer stratum, so none falls back
    pool["ret_30"] = pool["ret_30"] + 3.0 * (pool["atr_rel"] > np.quantile(pool["atr_rel"], 0.9))  # the most volatile tenth drifts up
    ev = pool[pool["atr_rel"] > np.quantile(pool["atr_rel"], 0.9)].sample(300, random_state=2).copy()
    ev["side"] = 1
    coarse_only = rs.attach_baseline(ev, {**rs.baseline_table(pool), "edges": np.array([np.inf] * 9)})  # every row in one decile: coarse
    fine = rs.attach_baseline(ev, rs.baseline_table(pool))
    assert (fine["x_ret_30"] - fine["b_x_ret_30"]).mean() == pytest.approx(0, abs=0.3)      # the decile baseline sees the same drift
    assert (coarse_only["x_ret_30"] - coarse_only["b_x_ret_30"]).mean() > 1.5               # three buckets cannot, and invent an effect
    mask = np.zeros(len(pool), bool)
    mask[pool.index.get_indexer(ev.index)] = True
    out = rs.baseline_table(pool, exclude=mask)
    assert out[1]["fine_n"].sum() == len(pool) - len(ev)                                    # the events are not in their own baseline


def test_clusters_are_whole_weeks():
    days = pd.to_datetime(["2026-03-02", "2026-03-06", "2026-03-09", "2026-03-13", "2026-03-16"])
    assert rs.cluster_codes(days).tolist() == [0, 0, 1, 1, 2] and rs.cluster_codes(days, "day").tolist() == [0, 1, 2, 3, 4]


# --- volatility expansion ----------------------------------------------------------------------------------------------------------


def with_atr(pool):
    pool = pool.copy()
    pool["atr"] = 1.0
    return pool


def test_range_ratio_recovers_a_planted_expansion_and_is_zero_for_random_entries():
    pool = with_atr(synthetic_pool(seed=6))
    base = rs.baseline_table(pool)
    rng = np.random.default_rng(2)
    ev = pool.iloc[rng.choice(len(pool), 1500, replace=False)].copy()
    ev["side"] = rng.choice([-1, 1], len(ev))
    null = rs.attach_baseline(ev, base)
    assert abs(rs.range_ratio(null).mean()) < 0.03                                  # random entries: no expansion against their own baseline
    grown = ev.copy()
    for w in rs.EXCURSION_WINDOWS:
        grown[f"mu_{w}"], grown[f"md_{w}"] = ev[f"mu_{w}"] * 1.2, ev[f"md_{w}"] * 1.2   # every excursion 20% larger
    r = rs.range_ratio(rs.attach_baseline(grown, base))
    assert r.mean() == pytest.approx(0.2, abs=0.04)
    stats = rs.cluster_stats(r, pd.factorize(grown["trading_day"])[0], reps=1000)
    assert stats["lo"] > 0.1 and stats["p"] < 0.01


def test_stop_touch_rate_uses_the_adverse_side_of_each_direction():
    t = pd.DataFrame({"side": [1, -1, 1, -1], "md_60": [-3.0, -3.0, -0.5, -0.5], "mu_60": [0.5, 3.0, 0.5, 3.0], "atr": 2.0})
    assert rs.stop_touch_rate(t, 1.5).tolist() == [1.0, 1.0, 0.0, 1.0]   # long: down 3 >= 1.5 ATR (3.0) yes; short: up 3.0 yes; long: down 0.5 no; short: up 3.0 yes
    assert rs.stop_touch_rate(t, 1.6).tolist() == [0.0, 0.0, 0.0, 0.0]


def test_stop_touch_baseline_matches_the_pool_rate_for_random_events():
    pool = with_atr(synthetic_pool(seed=8))
    ev = pool.sample(2000, random_state=3).copy()
    ev["side"] = 1
    b = rs.stop_touch_baseline(ev, pool, 3.0)
    assert abs(rs.stop_touch_rate(ev, 3.0).mean() - b.mean()) < 0.02
