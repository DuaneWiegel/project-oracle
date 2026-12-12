"""Daily EPL replay. State contains only observations already settled."""
import csv
import math
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from itertools import groupby
from typing import NamedTuple


class Match(NamedTuple):
    season: int
    date: str
    home: str
    away: str
    hg: int
    ag: int

    @property
    def y(self):
        return 0 if self.hg > self.ag else 1 if self.hg == self.ag else 2


def load(path):
    with open(path, encoding="utf8") as f:
        rows = [Match(int(r["season"]), r["date"], r["home"], r["away"],
                      int(r["hg"]), int(r["ag"])) for r in csv.DictReader(f)]
    return sorted(rows)


def frequency(rows):
    counts = Counter(m.y for m in rows)
    if len(counts) != 3:
        raise ValueError("need history with all outcomes")
    return tuple(counts[i]/len(rows) for i in range(3))


@dataclass(frozen=True)
class Config:
    family: str = "fixed"
    k: int = 20
    home: int = 60
    retain: float = 1.
    entrant: int = 0
    carry_return: bool = True
    draw: float = 0.25


def distribution(cfg, gap, historical):
    x = max(-32., min(32., gap * math.log(10)/400))
    q = 1/(1+math.exp(-x))
    if cfg.family == "fixed":
        return ((1-historical)*q, historical, (1-historical)*(1-q)), q
    if cfg.family not in ("davidson", "margin"):
        raise ValueError(cfg.family)
    w = math.exp(x/2), 2*cfg.draw/(1-cfg.draw), math.exp(-x/2)
    p = tuple(v/sum(w) for v in w)
    return p, p[0]+p[1]/2


class State:
    def __init__(self, cfg, draw):
        if not (0 < draw < 1 and 0 < cfg.draw < 1):
            raise ValueError("invalid draw probability")
        self.cfg, self.draw = cfg, draw
        self.rating = {}
        self.clubs = defaultdict(set)
        self.changes = defaultdict(lambda: deque(maxlen=5))
        self.start = self.year = self.last = None

    def before(self, year, club):
        if self.year is None:
            return 1500.
        if year < self.year:
            raise ValueError("backwards season")
        if club in self.clubs[year]:
            return self.rating[club]
        new = club not in self.clubs[year-1] and year != self.start
        if new and (club not in self.rating or not self.cfg.carry_return):
            return 1500. + self.cfg.entrant
        return 1500. + self.cfg.retain*(self.rating.get(club, 1500.)-1500.)

    def predict(self, year, home, away):
        h, a = self.before(year, home), self.before(year, away)
        return h, a, distribution(self.cfg, h-a+self.cfg.home, self.draw)[0]

    def days(self, rows):
        for date, matches in groupby(rows, lambda m: m.date):
            if self.last and date <= self.last:
                raise ValueError("non-increasing day")
            pending = {}
            for m in matches:
                if m.home == m.away or pending.keys() & {m.home, m.away}:
                    raise ValueError("team repeated on day")
                h, a = self.before(m.season, m.home), self.before(m.season, m.away)
                p, expected = distribution(self.cfg, h-a+self.cfg.home, self.draw)
                yield m, h, a, p
                weight = 1.
                if self.cfg.family == "margin":
                    weight += .5*math.log(max(1, abs(m.hg-m.ag)))
                delta = self.cfg.k*weight*(1-m.y/2-expected)
                pending[m.home] = h, delta
                pending[m.away] = a, -delta
            self.start = self.start or m.season
            self.year, self.last = m.season, date
            for club, (rating, delta) in pending.items():
                self.rating[club] = rating+delta
                self.changes[club].append(delta)
                self.clubs[self.year].add(club)

    def replay(self, rows):
        for _ in self.days(rows):
            pass
