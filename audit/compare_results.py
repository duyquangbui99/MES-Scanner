"""Before/after the audit remediation: every published result, old (git tag `pre-remediation`) against new (working tree).

    uv run python audit/compare_results.py      # writes reports/audit/remediation_changes_tables.md
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAG = "pre-remediation"


def old(path: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{TAG}:{path}"], capture_output=True, text=True, check=True).stdout


def new(path: str) -> str:
    return (ROOT / path).read_text()


def md_tables(text: str) -> list[pd.DataFrame]:
    """Every pipe table in a markdown text, as data frames (first column as index)."""
    out, block = [], []
    for line in text.splitlines() + [""]:
        if line.startswith("|"):
            block.append(line)
        elif block:
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in block if not set(r.replace("|", "").strip()) <= set(":- ")]
            df = pd.DataFrame(rows[1:], columns=rows[0])
            df = df.set_index(df.columns[0])
            for c in df.columns:
                num = pd.to_numeric(df[c], errors="coerce")
                if num.notna().sum() == df[c].replace("", np.nan).notna().sum():
                    df[c] = num
            out.append(df)
            block = []
    return out


def section(title: str, df: pd.DataFrame, note: str = "") -> str:
    return f"## {title}\n\n{note}\n\n{df.to_markdown()}\n" if note else f"## {title}\n\n{df.to_markdown()}\n"


def main() -> None:
    parts = ["# Published results before and after the audit remediation", "",
             f"Old: git tag `{TAG}`. New: this working tree. Points per contract unless stated.", ""]

    # 1. edge catalog (MES development data, 1 contract, net of the baseline's $2.50 commission and slippage)
    rows = []
    for d in sorted((ROOT / "reports" / "edges").iterdir()):
        if not (d / "stats.json").exists():
            continue
        try:
            o = json.loads(old(f"reports/edges/{d.name}/stats.json"))
        except subprocess.CalledProcessError:
            continue
        n = json.loads((d / "stats.json").read_text())
        rows.append({"edge": d.name, "trades": f"{o['trades']} -> {n['trades']}", "P/L $ before": round(o["total_usd"]), "P/L $ after": round(n["total_usd"]),
                     "PF before": round(o["profit_factor"], 2), "PF after": round(n["profit_factor"], 2), "status": f"{o['status']} -> {n['status']}"})
    e = pd.DataFrame(rows).set_index("edge")
    parts.append(section("Edge catalog (MES 2019-05 to 2026-03, net of costs)", e,
                         f"Status changes: {int((e['status'].str.split(' -> ').str[0] != e['status'].str.split(' -> ').str[1]).sum())} of {len(e)}."))

    # 2. the five trader rules (points, net of slippage, before commission)
    o_t, n_t = md_tables(old("reports/user_rules.md")), md_tables(new("reports/user_rules.md"))
    rows = []
    for k, ds in ((0, "MES"), (3, "ES")):
        for rule in n_t[k].index:
            rows.append({"rule": rule, "data": ds, "net pts/trade before": o_t[k].loc[rule, "net pts/trade"], "after": n_t[k].loc[rule, "net pts/trade"],
                         "trades before": o_t[k].loc[rule, "taken"], "after ": n_t[k].loc[rule, "taken"]})
    parts.append(section("The five trader rules (points, net of slippage, before commission)", pd.DataFrame(rows).set_index(["rule", "data"])))

    # 3. rule search rounds 1-6 (MES development data): net expectancy in discovery and validation
    rows = []
    for r in range(1, 7):
        o_r, n_r = md_tables(old(f"reports/rules_round{r}.md"))[0], md_tables(new(f"reports/rules_round{r}.md"))[0]
        for rule in n_r.index:
            rows.append({"round": r, "rule": rule, "exp disc before": o_r.loc[rule, "exp_dis"], "after": n_r.loc[rule, "exp_dis"],
                         "exp val before": o_r.loc[rule, "exp_val"], "after ": n_r.loc[rule, "exp_val"], "qualifies": f"{o_r.loc[rule, 'qualifies']} -> {n_r.loc[rule, 'qualifies']}"})
    rr = pd.DataFrame(rows).set_index(["round", "rule"])
    rr["largest change"] = np.maximum((rr["after"] - rr["exp disc before"]).abs(), (rr["after "] - rr["exp val before"]).abs())
    parts.append(section("Rule search, rounds 1-6 (net points per trade)", rr,
                         f"Largest change in any rule's expectancy: {rr['largest change'].max():.3f} pts; rules qualifying before / after: "
                         f"{int((rr['qualifies'].str.startswith('True')).sum())} / {int((rr['qualifies'].str.endswith('True')).sum())}."))

    # 4. ES retest and the daily study
    o_e, n_e = md_tables(old("reports/retest_es.md"))[0], md_tables(new("reports/retest_es.md"))[0]
    parts.append(section("ES 2010-19 retest of the four closest candidates", pd.DataFrame({"ES net before": o_e["ES net"], "after": n_e["ES net"], "ES trades before": o_e["ES n"], "after ": n_e["ES n"],
                                                                                          "confirmed": o_e["confirmed"].astype(str) + " -> " + n_e["confirmed"].astype(str)})))
    o_d, n_d = md_tables(old("reports/daily_study.md")), md_tables(new("reports/daily_study.md"))
    dd = pd.concat([pd.DataFrame({"net pts/day before": o_d[i]["net_pts"], "after": n_d[i]["net_pts"]}) for i in (0, 2)])
    parts.append(section("Daily study (net points per day)", dd))

    # 5. event research
    T0 = pd.read_csv(io.StringIO(old("reports/research/tests.csv")))
    T1 = pd.read_csv(ROOT / "reports" / "research" / "tests.csv")
    acc = []
    for (period, fam), a in T0.groupby(["period", "family"]):
        b = T1[(T1["period"] == period) & (T1["family"] == fam)]
        acc.append({"period": period, "family": fam, "p<0.05 before": int((a["p"] < 0.05).sum()), "after": int((b["p"] < 0.05).sum()),
                    "q<0.05 before": int((a["q"] < 0.05).sum()), "after ": int((b["q"] < 0.05).sum())})
    m = T0.merge(T1, on=["period", "event", "test", "family"], suffixes=("_old", "_new"))
    m["change"] = m["mean_new"] - m["mean_old"]
    beh = m[m["family"] == "behaviour"]
    verdict = lambda t: [l for l in t.splitlines() if l.startswith("- behaviours") or l.startswith("- tradable") or l.startswith("- candidates")]
    parts.append(section("Event research: tests significant before and after", pd.DataFrame(acc).set_index(["period", "family"]),
                         "Verdict before: " + " / ".join(verdict(old("reports/research/summary.md"))) + "\n\nVerdict after: " + " / ".join(verdict(new("reports/research/summary.md")))))
    big = beh.reindex(beh["change"].abs().sort_values(ascending=False).index).head(10)[["period", "event", "test", "mean_old", "mean_new", "p_old", "p_new"]]
    parts.append(section("Event research: the ten behaviour effects that moved most", big.set_index(["period", "event", "test"]).round(4),
                         f"Median absolute change of a behaviour effect: {beh['change'].abs().median():.4f}; of a tradable result: {m[m['family'] == 'tradable']['change'].abs().median():.4f}."))

    # 6. baseline backtest with the news filter
    keep = lambda t: [l for l in t.splitlines() if l.startswith("n=") or "95% range of expectancy" in l or l.startswith("- net expectancy")]
    parts.append("## Baseline backtest with the news filter (reports/baseline_news/report.md)\n\nBefore:\n```\n" + "\n".join(keep(old("reports/baseline_news/report.md"))) +
                 "\n```\nAfter:\n```\n" + "\n".join(keep(new("reports/baseline_news/report.md"))) + "\n```\n")
    out = ROOT / "reports" / "audit" / "remediation_changes_tables.md"
    out.write_text("\n".join(parts))
    print("\n".join(parts))


if __name__ == "__main__":
    sys.exit(main())
