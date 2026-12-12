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
        if not isinstance(m, dict) or not {"team1","team2","score","date","time","round"} <= m.keys():
            raise ValueError(f"invalid schema at row {len(rows)}")
        h, a = canonical(m["team1"]), canonical(m["team2"])
        if h == a or (h,a) in pairs:
            raise ValueError(f"duplicate or self fixture {h}, {a}")
        pairs.add((h,a))
        day = date.fromisoformat(str(m["date"]))
        if year == 2019 and (day.year, day.month) == (2019, 7):
            day = day.replace(year=2020)
        if not date(year,8,1) <= day < date(year+1,8,1):
            raise ValueError("out-of-season date")
        time.fromisoformat(str(m["time"]))
        for club, raw in [(h,m["team1"]), (a,m["team2"])]:
            if clubs.setdefault(club, raw) != raw or (day,club) in played:
                raise ValueError(f"club alias collision or double booking: {club}")
            played.add((day,club))
        score = m["score"]
        if isinstance(score, dict):
            score = score.get("ft")
        elif year != 2025 or score != [0,0]:
            raise ValueError("unapproved score variant")
        if not isinstance(score,list) or len(score)!=2 or any(type(x) is not int or x<0 for x in score):
            raise ValueError("invalid full-time result")
        rows.append((year,day.isoformat(),h,a,*score))
    if len(clubs)!=20 or len(rows)!=380:
        raise ValueError("incomplete season")
    return sorted(rows)


def acquire(year, blob):
    path = Path(f"local/raw/{year}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://raw.githubusercontent.com/openfootball/football.json/master/{year}-{year-1999}/en.1.json"
    data = path.read_bytes() if path.exists() else subprocess.check_output(
        ["curl","-fsSL","--max-time","45",url])
    if sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=blob:
        raise ValueError(f"unexpected {year} bytes, restore Git blob {blob}")
    if not path.exists():
        path.write_bytes(data)
    return json.loads(data)["matches"]


def main():
    rows = []
    previous = set()
    for year, blob in BLOBS.items():
        matches = acquire(year, blob)
        season = normalize(year,matches)
        clubs = {m[2] for m in season}
        if previous and len(previous & clubs)!=17:
            raise ValueError("check club churn")
        print(year, season[0][1], season[-1][1], len(season), sorted(clubs-previous), sorted(previous-clubs))
        previous = clubs
        rows.extend(season)
    with open("local/matches.csv","w",newline="",encoding="utf-8") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow("season date home away hg ag".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
