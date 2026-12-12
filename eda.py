"""Reproducible development notebook equivalent. Run after features.py."""
import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, pstdev

from features import KEY


def development(name):
    with Path(f"local/{name}.csv").open(newline="") as src:
        rows = [r for r in csv.DictReader(src) if 2019 <= int(r["season"]) <= 2023]
    indexed = {tuple(r[k] for k in KEY): r for r in rows}
    if len(indexed) != len(rows) or len(rows) != 1900:
        raise ValueError(f"Unexpected development coverage for {name}")
    return indexed


def bars(panels):
    """Horizontal proportional lengths within each panel, with direct labels."""
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="820" height="700" '
             'viewBox="0 0 820 700" font-family="DejaVu Sans" fill="#163246">',
             '<rect width="820" height="700" fill="white"/>']
    y = 33
    for title, rates, color in panels:
        parts.append(f'<text x="20" y="{y}" font-size="18" font-weight="bold">{title}</text>')
        y += 14
        for label, rate in rates:
            width = 490 * rate / 0.6
            parts.extend([f'<text x="20" y="{y+15}" font-size="15">{label}</text>',
                          f'<rect x="208" y="{y}" width="{width}" height="18" fill="{color}"/>',
                          f'<text x="{218+width}" y="{y+15}" font-size="15">{rate:.1%}</text>'])
            y += 29
        y += 31
    parts.append('<text x="20" y="680" font-size="14">OpenFootball EPL • 2019/20–2023/24 • ORACLE development sample</text></svg>')
    Path("local/eda.svg").write_text("\n".join(parts))


def explore():
    matches = development("matches")
    features = development("features")
    if matches.keys() != features.keys():
        raise ValueError("Unmatched fixtures")
    years = defaultdict(list)
    goals = Counter()
    team = defaultdict(list)
    cohorts = defaultdict(list)
    recent = defaultdict(list)
    for key, row in matches.items():
        year = row["season"]
        h, a = int(row["hg"]), int(row["ag"])
        years[year].append((h, a))
        goals[h+a] += 1
        snapshot = features[key]
        for side, gf, ga in (("home", h, a), ("away", a, h)):
            points = 3 if gf > ga else int(gf == ga)
            team[year, row[side]].append(points)
            if snapshot[side + "_promoted"]:
                cohorts[snapshot[side + "_promoted"]].append(points)
        if min(int(snapshot[s + "_played"]) for s in ("home", "away")) >= 5:
            gap = round(5 * (float(snapshot["home_ppg"]) - float(snapshot["away_ppg"])))
            recent[-1 if gap <= -3 else 1 if gap >= 3 else 0].append(h > a)
    if len(team) != 100 or any(len(v) != 38 for v in team.values()):
        raise ValueError("Incomplete club-seasons")
    if len(cohorts["1"]) != 456 or len(cohorts["0"]) != 2584:
        raise ValueError("Unexpected promotion counts")

    report = ["# EPL development sample", "",
              "Each season has 380 fixtures. Scores are full-time goals. "
              "Points here reflect match outcomes only.", "",
              "Season | H | D | A | Goals per home side | Goals per away side | Club PPG SD",
              "---|---:|---:|---:|---:|---:|---:"]
    rates = []
    for year, games in sorted(years.items()):
        h = sum(x > y for x, y in games)
        d = sum(x == y for x, y in games)
        gf, ga = map(mean, zip(*games))
        sd = pstdev(mean(v) for (s, _), v in team.items() if s == year)
        report.append(f"{year} | {h} | {d} | {len(games)-h-d} | {gf:.2f} | {ga:.2f} | {sd:.2f}")
        rates.append((year + "/" + str(int(year[2:])+1), h/len(games)))
    report.extend(["", "Club PPG SD is the population standard deviation of season points "
                   "per match across the 20 teams. New entrants are absent from the previous "
                   "EPL season, including returning clubs. The first year has unknown status.", ""])
    for code, label in [("1", "New entrants"), ("0", "Incumbents")]:
        values = cohorts[code]
        report.append(f"* {label} averaged {mean(values):.3f} points per game across "
                      f"{len(values)} team appearances in 2020/21–2023/24.")
    counts = [(f"{n} goals", goals[n]/1900) for n in range(6)]
    counts.append(("6 or more", sum(c for n, c in goals.items() if n >= 6)/1900))
    labels = ["Behind by 3+", "Within 2", "Ahead by 3+"]
    form = [(f"{label} (n={len(recent[i])})", mean(recent[i]))
            for i, label in zip((-1, 0, 1), labels)]
    bars([("Home wins by season • share of matches", rates, "#17625c"),
          ("Total goals • share of 1,900 matches", counts, "#34558a"),
          ("Home wins by prior five-game points gap • home minus away", form, "#17625c")])
    eligible = sum(map(len, recent.values()))
    report.extend(["", f"The last panel covers {eligible} fixtures. It excludes {1900-eligible} "
                   "when either team had fewer than five matches that season. Each bar uses "
                   "matches in that group as the denominator. The points gap can reflect persistent "
                   "team strength and schedule difficulty. Overlapping windows and opponents make "
                   "these descriptive comparisons dependent.", "", "![EPL development distributions](eda.svg)"])
    Path("local/eda.md").write_text("\n".join(report) + "\n")


if __name__ == "__main__":
    explore()
