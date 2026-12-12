"""Independent R1 checks from normalized matches, using only the standard library."""
import csv
import json
from math import log, isclose
from pathlib import Path
from statistics import mean

ROOT = Path("local")


def read(name):
    with (ROOT / name).open(newline="") as src:
        return list(csv.DictReader(src))


def key(row):
    return int(row["season"]), row["date"], row["home"], row["away"]


def check(x, y):
    if not isclose(float(x), y, abs_tol=1e-10, rel_tol=0):
        raise ValueError(f"{x} disagrees with {y}")


def verify():
    matches = {key(r): int(r["hg"]) - int(r["ag"]) for r in read("matches.csv")}
    if len(matches) != 2660:
        raise ValueError("Unexpected match count")
    features = read("features.csv")
    if len(features) != len(matches) or set(map(key, features)) != set(matches):
        raise ValueError("Feature alignment")
    for row in features:
        year, stamp, h, a = key(row)
        for club, side in ((h, "home"), (a, "away")):
            prior = sorted((d, margin if club == home else -margin)
                           for (s, d, home, away), margin in matches.items()
                           if s == year and d < stamp and club in (home, away))
            check(row[side + "_played"], len(prior))
            if prior:
                check(row[side + "_ppg"], mean(3*(m > 0) + (m == 0) for d, m in prior[-5:]))
                check(row[side + "_gd"], mean(m for d, m in prior[-5:]))
            elif row[side + "_ppg"] or row[side + "_gd"]:
                raise ValueError("Nonempty cold start")

    config = json.loads((ROOT / "locked.json").read_text())
    if config != dict(family="davidson", k=32, home=85, retain=1,
                      entrant=-100, carry_return=True, draw=.24):
        raise ValueError("This independent implementation is specific to R1")
    rows = read("predictions.csv")
    forecasts = {(r["model"], key(r)): r for r in rows}
    if len(rows) != len(forecasts) or len(rows) != 7600:
        raise ValueError("Forecast keys")
    results = json.loads((ROOT / "metrics.json").read_text())
    for year in range(2021, 2026):
        prior = [m for (s, *_), m in matches.items() if year-2 <= s < year]
        rate = (sum(x > 0 for x in prior)/760, prior.count(0)/760,
                sum(x < 0 for x in prior)/760)
        for model in ["selected", "fixed", "simple", "frequency"]:
            ratings, used = {}, set()
            loss, quadratic, hits = [], [], []
            gaps = [[], [], []]
            for k, margin in sorted(matches.items()):
                s, stamp, h, a = k
                if not year-2 <= s <= year:
                    continue
                # Immediate updates are equivalent only because no team plays twice per day.
                for team in (h, a):
                    if (stamp, team) in used:
                        raise ValueError("Date conflict")
                    used.add((stamp, team))
                    ratings.setdefault(team, 1400 if s > year-2 and model == "selected" else 1500)
                home, away = ratings[h], ratings[a]
                actual = 1 - int(margin > 0) + int(margin < 0)
                if model == "selected":
                    u, v = 10**((home+85)/400), 10**(away/400)
                    tie = (u*v)**.5 * 12/19
                    probs = (u/(u+tie+v), tie/(u+tie+v), v/(u+tie+v))
                    change = 16*((1-actual) - (probs[0]-probs[2]))
                else:
                    odds = 10**((home-away+(60 if model == "fixed" else 0))/400)
                    dh = rate[1]
                    probs = rate if model == "frequency" else (
                        (1-dh)*odds/(1+odds), dh, (1-dh)/(1+odds))
                    change = 20*(1/(1+odds) - actual/2)
                ratings[h] += change
                ratings[a] -= change
                if s < year:
                    continue
                row = forecasts[model, k]
                if row["actual"] != "HDA"[actual]:
                    raise ValueError("Result mismatch")
                if model != "frequency":
                    check(row["home_rating"], home)
                    check(row["away_rating"], away)
                for i, label in enumerate("HDA"):
                    check(row[label], probs[i])
                    gaps[i].append(probs[i] - (i == actual))
                loss.append(log(1/probs[actual]))
                quadratic.append(1 + sum(p*p for p in probs) - 2*probs[actual])
                hits.append(probs.index(max(probs)) == actual)
            ref = results[str(year)][model]
            check(ref["log_loss"], mean(loss))
            check(ref["brier"], mean(quadratic))
            check(ref["accuracy"], mean(hits))
            for i, label in enumerate("HDA"):
                check(ref["calibration"][label]["bias"], mean(gaps[i]))
    print("R1 checks passed: 2660 feature rows and 7600 forecasts")


if __name__ == "__main__":
    verify()
