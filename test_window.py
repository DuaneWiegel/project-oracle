import unittest
from datetime import datetime, date, timedelta, timezone

from elo import Config, State
from window import forecast, split


class WindowTests(unittest.TestCase):
    def setUp(self):
        clubs = list(map(str, range(20)))
        self.rows = []
        start = date(2026, 8, 15)
        for i in range(38):
            for j in range(10):
                h, a = clubs[j], clubs[-1-j]
                if i >= 19:
                    h, a = a, h
                row = dict(date=str(start+timedelta(days=i*7)), team1=h, team2=a)
                if i <= 1:
                    row["score"] = {"ft": [2, 1]}
                self.rows.append(row)
            clubs = clubs[:1]+clubs[2:]+clubs[1:2]
        self.cutoff = start + timedelta(days=7)
        self.end = start + timedelta(days=21)

    def test_fixed(self):
        past, fixtures = split(self.rows, 2026, self.cutoff, self.end)
        self.assertEqual((len(past), len(fixtures)), (10, 20))
        s = State(Config(), .25)
        s.replay(past)
        ratings = s.rating.copy()
        now = datetime(2026, 8, 22, 14, tzinfo=timezone.utc)
        rows = list(forecast(s, fixtures, 2026, "v1", "data", now))
        self.assertEqual(s.rating, ratings)
        self.assertEqual(len({r["id"] for r in rows}), 20)
        for r in rows:
            self.assertEqual(r["cutoff"], "2026-08-22T00:00:00Z")
            self.assertEqual(r["home_elo"], ratings[r["home"]])
            self.assertAlmostEqual(r["H"]+r["D"]+r["A"], 1)

    def test_stale(self):
        del self.rows[0]["score"]
        with self.assertRaisesRegex(ValueError, "lack valid"):
            split(self.rows, 2026, self.cutoff, self.end)

    def test_future(self):
        self.rows[-1]["score"] = {"ft": [0, 0]}
        with self.assertRaisesRegex(ValueError, "future"):
            split(self.rows, 2026, self.cutoff, self.end)
