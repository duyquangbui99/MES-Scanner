"""Build config/news_events.yaml from official calendars: CPI and Employment Situation (BLS) and FOMC decisions (Federal Reserve).

    uv run python scripts/fetch_news_events.py

bls.gov blocks scripted requests, so BLS schedule pages are read from Wayback Machine copies of bls.gov taken at many dates.
Later copies win, which is how the autumn-2025 shutdown revisions come through. Raw pages are cached in data/news_raw/.
Times are written in America/Chicago: BLS releases at 8:30 AM Eastern (7:30 CT), the FOMC statement at 2:00 PM Eastern (13:00 CT).
Not included: unscheduled FOMC meetings (2020-03-03 and 2020-03-15) and notation votes.
"""

from __future__ import annotations

import datetime as dt
import html
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "news_raw"
FIRST = dt.date(2019, 4, 1)
UA = {"User-Agent": "Mozilla/5.0"}
MONTHS = "January February March April May June July August September October November December".split()
ABBR = {m[:3]: i for i, m in enumerate(MONTHS, 1)}

RELEASES = {"cpi": "CPI", "empsit": "Employment Situation (jobs report)"}
SNAPSHOTS = ([f"{y}1231" for y in range(2018, 2027)] + [f"{y}0630" for y in range(2019, 2026)]
             + ["20190301", "20190601", "20190831", "20251130", "20260131", "20260315", "20260415", "20260515", "20260715", "20260815", "20261001", "20261115"])
FOMC_PAGES = [f"https://www.federalreserve.gov/monetarypolicy/fomchistorical{y}.htm" for y in (2019, 2020)] + ["https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"]


def fetch(url: str, name: str) -> str:
    path = CACHE / name
    if path.exists() and path.stat().st_size > 1000:
        return path.read_text(errors="ignore")
    CACHE.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            body = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "ignore")
            path.write_text(body)
            return body
        except Exception as e:  # network hiccup: retry, then skip this snapshot (others cover the same months)
            err = e
            time.sleep(2)
    print(f"  skipped {name}: {err}")
    return ""


def plain(page: str) -> str:
    page = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))


def bls(kind: str) -> dict[tuple[str, int], tuple[str, str]]:
    """(reference month, year) -> (release date, release time ET), from the newest snapshot that covers that month.

    A snapshot lists a window of reference months. If the newest one whose window spans a month leaves it out, the release
    was cancelled (the October 2025 CPI, in the shutdown), even though older snapshots still scheduled it."""
    row = re.compile(r"\b(" + "|".join(MONTHS) + r") (20\d\d) ([A-Z][a-z]{2})\.? (\d{1,2}), (20\d\d) (\d\d:\d\d [AP]M)")
    snaps: dict[str, dict[tuple[str, int], tuple[str, str]]] = {}
    for snap in SNAPSHOTS:
        text = plain(fetch(f"https://web.archive.org/web/{snap}/https://www.bls.gov/schedule/news_release/{kind}.htm", f"{kind}_{snap}.html"))
        rows = {(m, int(y)): (dt.date(int(yr), ABBR[mon], int(day)).isoformat(), at) for m, y, mon, day, yr, at in row.findall(text)}
        if rows:
            snaps[snap] = rows
    order = lambda k: (k[1], MONTHS.index(k[0]))
    keys = {k for rows in snaps.values() for k in rows}
    out = {}
    for k in keys:
        covering = [s for s, rows in snaps.items() if order(min(rows, key=order)) <= order(k) <= order(max(rows, key=order))]
        newest = max(covering)
        if k in snaps[newest]:
            out[k] = snaps[newest][k]
    return out


MONTH_TOKEN = r"(?:" + "|".join(m[:3] for m in MONTHS) + r")[a-z]*"


def month_number(token: str) -> int:
    """'April/May' and 'Jan/Feb' name the two months of a meeting that crosses a month end; the decision is in the last one."""
    return ABBR[token.split("/")[-1][:3]]


def fomc() -> list[tuple[dt.date, str]]:
    """Statement day (the last day of each scheduled meeting), skipping unscheduled meetings, cancelled ones and notation votes."""
    out: set[dt.date] = set()
    tag = r"\*?( \((?:unscheduled|cancelled|notation vote)\))?"
    day = rf"\b({MONTH_TOKEN}(?:/{MONTH_TOKEN})?) (\d{{1,2}})(?:-(?:({MONTH_TOKEN}) )?(\d{{1,2}}))?"
    for url in FOMC_PAGES:
        text = plain(fetch(url, url.rsplit("/", 1)[1]))
        if "fomchistorical" in url:
            year = int(re.search(r"fomchistorical(\d{4})", url).group(1))
            spans = [(m, a, m2, b, year, t) for m, a, m2, b, t in re.findall(day + tag + " Meeting - " + str(year), text)]
        else:
            spans = []
            for y in range(2021, 2028):
                i = text.find(f"{y} FOMC Meetings")
                if i < 0:
                    continue
                j = text.find("FOMC Meetings", i + 20)
                seg = text[i:j if j > 0 else None]
                seg = seg.split(" Note:")[0]  # the last year carries a footnote naming a 2028 meeting
                spans += [(m, a, m2, b, y, t) for m, a, m2, b, t in re.findall(day + tag + r"(?![\d,\-])", seg)]
        for month, a, month2, b, y, flag in spans:
            if flag.strip():
                continue
            out.add(dt.date(y, month_number(month2 or month), int(b or a)))
    return sorted(d for d in out if d >= FIRST)


def main() -> None:
    events: list[tuple[dt.date, str, str]] = []
    for kind, label in RELEASES.items():
        got = bls(kind)
        for (ref_m, ref_y), (date, at) in got.items():
            d = dt.date.fromisoformat(date)
            if d >= FIRST:
                assert at == "08:30 AM", (kind, ref_m, ref_y, at)  # every release is 8:30 ET = 7:30 CT
                events.append((d, "07:30", f"{label}, {ref_m} {ref_y}"))
        print(f"{label}: {sum(1 for e in events if e[2].startswith(label))} releases")
    meetings = fomc()
    events += [(d, "13:00", "FOMC decision") for d in meetings]
    print(f"FOMC: {len(meetings)} scheduled decisions, {meetings[0]} -> {meetings[-1]}")
    events.sort()
    lines = [
        "# CPI, Employment Situation and FOMC decisions, April 2019 on. Times are America/Chicago.",
        "# GENERATED by scripts/fetch_news_events.py from the BLS release schedules (read from Wayback Machine copies of bls.gov;",
        "# later copies win, so the autumn-2025 shutdown revisions are in) and the Federal Reserve's FOMC calendars. Do not hand-edit.",
        "# Not included: unscheduled FOMC meetings (2020-03-03 and 2020-03-15) and notation votes.",
        f"# Generated {dt.date.today().isoformat()}. {len(events)} events.",
        "events:",
    ]
    for d, t, name in events:
        lines.append(f'  - {{date: {d.isoformat()}, time: "{t}", name: "{name}"}}')
    (ROOT / "config" / "news_events.yaml").write_text("\n".join(lines) + "\n")
    print(f"wrote config/news_events.yaml: {len(events)} events")


if __name__ == "__main__":
    main()
