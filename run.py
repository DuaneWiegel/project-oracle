"""Research entry point. Separate processes for selection and evaluation."""
import argparse
import csv
import hashlib
import itertools
import json
from dataclasses import asdict
from pathlib import Path

from elo import Config, State, frequency, load
from metrics import report, summary

OUT = Path("local")
DATA = OUT / "matches.csv"
LOCK = OUT / "locked.json"


def grid(family):
    draws = [.25] if family == "fixed" else [.24, .28, .32]
    for values in itertools.product([12, 20, 32], [35, 60, 85], [1., .7],
                                    [0, -100], [True, False], draws):
        yield Config(family, *values)


def fold(rows, year, cfg, model="selected", compact=False):
    prior = [m for m in rows if year-2 <= m.season < year]
    test = [m for m in rows if m.season == year]
    if len(prior) != 760 or len(test) != 380 or prior[-1].date >= test[0].date:
        raise ValueError("incomplete or overlapping fold")
    freq = frequency(prior)
    state = State(cfg, freq[1])
    state.replay(prior)
    previous = state.clubs[year-1]
    for m, h, a, p in state.days(test):
        if model == "frequency":
            p = freq
        row = dict(zip("HDA", p), actual="HDA"[m.y])
        if not compact:
            row.update(model=model, season=year, date=m.date, home=m.home, away=m.away,
                       promoted=not {m.home, m.away} <= previous,
                       home_rating=h, away_rating=a, diff=h-a,
                       home_delta5=sum(state.changes[m.home]),
                       away_delta5=sum(state.changes[m.away]))
        yield row


def write(name, rows):
    with (OUT/name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def select(rows):
    results, finalists = [], []

    def score(cfg, years, phase):
        predictions = [r for y in years for r in fold(rows, y, cfg, compact=True)]
        s = summary(predictions)
        results.append(dict(phase=phase, **asdict(cfg), **s))
        return s["log_loss"], s["brier"]

    for family in ("fixed", "davidson", "margin"):
        finalists.append(min(grid(family), key=lambda c: score(c, range(2021, 2024), "dev")))
    winner = min(finalists, key=lambda c: score(c, [2024], "validation"))
    write("search.csv", results)
    LOCK.write_text(json.dumps(asdict(winner), indent=2)+"\n")
    print(winner)


def evaluate(rows, cfg):
    output = []
    for year in range(2021, 2026):
        selected = list(fold(rows, year, cfg))
        output.extend(selected)
        for label, other in [("frequency", Config()), ("simple", Config(home=0)),
                             ("fixed", Config())]:
            for ref, r in zip(selected, fold(rows, year, other, label), strict=True):
                r["diff"] = ref["diff"]  # common stratification
                if label == "frequency":
                    for k in ("home_rating","away_rating","home_delta5","away_delta5"):
                        r[k] = None
                output.append(r)
    write("predictions.csv", output)
    report(output, OUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["select", "evaluate"])
    phase = parser.parse_args().phase
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != "dd9ef49ad2a8b97e1db00f70e8c2e245257349589d28eccc932bcc21aff8d8b9":
        raise ValueError("unregistered input")
    if phase == "select":
        select([m for m in load(DATA) if m.season < 2025])
    else:
        if LOCK.read_bytes() != Path("forecast-v1.json").read_bytes():
            raise ValueError("configuration differs from research lock")
        evaluate(load(DATA), Config(**json.loads(LOCK.read_text())))
