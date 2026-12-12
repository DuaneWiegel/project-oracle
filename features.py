"""Model-independent snapshots for completed, normalized EPL histories."""
import csv
from collections import defaultdict
from datetime import date
from itertools import groupby
from operator import itemgetter
from pathlib import Path
from statistics import mean

KEY = ("season", "date", "home", "away")


def profile(games, day, last, rank, promoted, venue):
    """games contains (points, scored, conceded, venue) in chronological order."""
    recent = games[-5:]
    at_venue = [g[0] for g in games if g[3] == venue][-5:]
    points = [g[0] for g in recent]
    return dict(
        played=len(games),
        progression=len(games) / 38,
        rest_days=(day - last).days if last else None,
        promoted=promoted,
        rank=rank,
        last_points=points[-1] if points else None,
        ppg=mean(points) if points else None,
        scored=mean(g[1] for g in recent) if recent else None,
        conceded=mean(g[2] for g in recent) if recent else None,
        gd=mean(g[1] - g[2] for g in recent) if recent else None,
        win=points.count(3) / len(points) if points else None,
        draw=points.count(1) / len(points) if points else None,
        loss=points.count(0) / len(points) if points else None,
        venue_n=len(at_venue),
        venue_ppg=mean(at_venue) if at_venue else None,
    )


def standings(games):
    if len(games) < 20:
        return {}
    totals = {
        club: (sum(g[0] for g in rows), sum(g[1] - g[2] for g in rows),
               sum(g[1] for g in rows))
        for club, rows in games.items()
    }
    return {club: 1 + sum(other > score for other in totals.values())
            for club, score in totals.items()}


def generate(rows):
    """Emit one feature vector per input match in date and team order."""
    previous = None
    last = {}
    ordered = sorted(rows, key=itemgetter("date", "home", "away"))
    current = None
    for stamp, batch in groupby(ordered, key=itemgetter("date")):
        day = date.fromisoformat(stamp)
        fixtures = list(batch)
        season = int(fixtures[0]["season"])
        if season != current:
            if current is not None:
                if season != current + 1:
                    raise ValueError("Nonconsecutive season")
                previous = set(games)
            current = season
            games = defaultdict(list)
        ranks = standings(games)
        updates = {}
        for match in fixtures:
            if season != int(match["season"]):
                raise ValueError("Overlapping seasons")
            features = {key: match[key] for key in KEY}
            for side, gf, ga in (("home", "hg", "ag"), ("away", "ag", "hg")):
                club = match[side]
                if club in updates:
                    raise ValueError(f"{club} appears twice on {stamp}")
                promoted = int(club not in previous) if previous is not None else None
                values = profile(games.get(club, []), day, last.get(club),
                                 ranks.get(club), promoted, side)
                features.update({f"{side}_{k}": v for k, v in values.items()})
                scored, allowed = int(match[gf]), int(match[ga])
                points = 3 if scored > allowed else int(scored == allowed)
                updates[club] = (points, scored, allowed, side)
            yield features
        for club, result in updates.items():
            games[club].append(result)
            last[club] = day


if __name__ == "__main__":
    with Path("local/matches.csv").open(newline="") as src:
        snapshots = list(generate(csv.DictReader(src)))
    with Path("local/features.csv").open("w", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=list(snapshots[0]))
        writer.writeheader()
        writer.writerows(snapshots)
