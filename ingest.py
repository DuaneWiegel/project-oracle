"""Reconstruct the approved private historical data in local/ from Git objects."""
import csv
from datetime import date, time
from hashlib import sha1
import json
from pathlib import Path
import re
import subprocess

BLOBS = {
    2019: "f1af09cf49fb2ac69d17acfe76c030c67ae9c1dc",
    2020: "081509058af75c0c012d64e980dc4fa53720d933",
    2021: "5eadd9d91c71d45634f3969192ad908653681b23",
    2022: "0b6230e60d8cd7402810a5f515f6762d8b385b74",
    2023: "f62b11dfaf06cffd1236c2777caebb880a0cfea1",
    2024: "504f2e732fbc3c9caeb98e4382b13b094453b840",
    2025: "41e223ee5954e6b634beb4bc70d7188b3183c665",
}


def canonical(name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("invalid club")
    club = re.sub(r" (?:AFC|FC)$", "", name.strip().removeprefix("AFC ")).strip()
    if not club:
        raise ValueError("empty club")
    return club


def normalize(year, matches):
    rows, pairs, played, clubs = [], set(), set(), {}
    if not isinstance(matches, list):
        raise ValueError("expected matches array")
    for m in matches:
        if not isinstance(m, dict) or not {"team1", "team2", "score", "date", "time", "round"} <= m.keys():
            raise ValueError(f"invalid schema at row {len(rows)}")
        h, a = canonical(m["team1"]), canonical(m["team2"])
        if h == a or (h, a) in pairs:
            raise ValueError(f"duplicate or self fixture {h}, {a}")
        pairs.add((h, a))
        if not re.fullmatch(r"Matchday ([1-9]|[12][0-9]|3[0-8])", str(m["round"])):
            raise ValueError("invalid round")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(m["date"])) or not re.fullmatch(
                r"\d{2}:\d{2}", str(m["time"])):
            raise ValueError("invalid date or time")
        day = date.fromisoformat(m["date"])
        if year == 2019 and (day.year, day.month) == (2019, 7):
            day = day.replace(year=2020)
        if not date(year, 8, 1) <= day < date(year + 1, 8, 1):
            raise ValueError("out-of-season date")
        time.fromisoformat(str(m["time"]))
        for club, raw in [(h, m["team1"]), (a, m["team2"])]:
            if clubs.setdefault(club, raw) != raw or (day, club) in played:
                raise ValueError(f"club alias collision or double booking: {club}")
            played.add((day, club))
        score = m["score"]
        if isinstance(score, dict):
            score = score.get("ft")
        elif year != 2025 or score != [0, 0]:
            raise ValueError("unapproved score variant")
        if not isinstance(score, list) or len(score) != 2 or any(type(x) is not int or x < 0 for x in score):
            raise ValueError("invalid full-time result")
        rows.append((year, day.isoformat(), h, a, *score))
    if len(clubs) != 20 or len(rows) != 380:
        raise ValueError("incomplete season")
    return sorted(rows)


SOURCE = "https://raw.githubusercontent.com/openfootball"
JSON_COMMIT = "3b8066e9c5825a84536185b8f11482cee3c7cb97"
TEXT_COMMIT = "6e4993ec11ef5f5951ad0d6406f2c98eafa57c34"
CHECKS = {
    2019: "4b44db26e2c031aae680ef003649b20afa2a4273",
    2025: "918adf1c0af4f613c73530cb528ab0df72461cfb",
}


def fetch(path, url, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = path.read_bytes() if path.exists() else subprocess.check_output(
        ["curl", "-fsSL", "--max-time", "45", url])
    if sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != blob:
        raise ValueError(f"unexpected {path} bytes, restore Git blob {blob}")
    if not path.exists():
        path.write_bytes(data)
    return data.decode("utf-8")


def acquire(year, blob):
    url = f"{SOURCE}/football.json/{JSON_COMMIT}/{year}-{year-1999}/en.1.json"
    return json.loads(fetch(Path(f"local/raw/{year}.json"), url, blob))["matches"]


def crosscheck(year, rows):
    """Compare every corrected fixture with the same publisher's compact archive."""
    url = f"{SOURCE}/england/{TEXT_COMMIT}/{year}-{year-1999}/1-premierleague.txt"
    data = fetch(Path(f"local/raw/{year}.txt"), url, CHECKS[year])
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    found = []
    for line in data.splitlines():
        stamp = re.fullmatch(r"[A-Z][a-z]{2} (\w{3}) (\d+)(?: \d{4})?\s*", line)
        if stamp:
            month = months.index(stamp[1]) + 1
            day = date(year + int(month < 8), month, int(stamp[2]))
        fixture = re.fullmatch(
            r"\s*(?:\d\d:\d\d\s+)?([A-Za-z].+?)\s+(\d+)-(\d+)(?: \(\d+-\d+\))?\s+(.+?)\s*", line)
        if fixture:
            h, hg, ag, a = fixture.groups()
            found.append((year, day.isoformat(), canonical(h), canonical(a), int(hg), int(ag)))
    if sorted(found) != rows:
        raise ValueError(f"{year} archive reconciliation failed ({len(found)} matches)")


def main():
    rows = []
    previous = set()
    for year, blob in BLOBS.items():
        matches = acquire(year, blob)
        season = normalize(year, matches)
        if year in CHECKS:
            crosscheck(year, season)
        rounds = [int(m["round"].split()[-1]) for m in matches]
        days = [m["date"].replace("2019-07", "2020-07") for m in matches]
        starts = {n: min(d for d, r in zip(days, rounds) if r == n) for n in range(1, 39)}
        late = sum(any(d > starts[n] for n in range(r + 1, 39)) for d, r in zip(days, rounds))
        print("Date inversions", late, "score arrays", sum(isinstance(m["score"], list) for m in matches),
              "year repairs", sum(m["date"].startswith("2019-07") for m in matches))
        clubs = {m[2] for m in season}
        if previous and len(previous & clubs) != 17:
            raise ValueError("check club churn")
        print(year, season[0][1], season[-1][1], len(season), sorted(clubs - previous), sorted(previous - clubs))
        previous = clubs
        rows.extend(season)
    with open("local/matches.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("season date home away hg ag".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
