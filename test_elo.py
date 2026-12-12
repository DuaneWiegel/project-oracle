import unittest
from dataclasses import replace
from elo import Config, Match, State, distribution


class EloTests(unittest.TestCase):
    cfg = Config("davidson", 32, 0, .7, -100, True, .24)
    opener = Match(2021, "2021-08-01", "A", "B", 2, 0)
    concurrent = Match(2021, "2021-08-01", "C", "D", 1, 1)
    later = Match(2021, "2021-08-07", "A", "D", 0, 0)

    def test_probabilities(self):
        for family in ["fixed", "margin", "davidson"]:
            cfg = replace(self.cfg, family=family)
            for x in [-1e8, -200, 0, 200, 1e8]:
                p, e = distribution(cfg, x, .24)
                self.assertTrue(all(0 < v < 1 for v in p))
                self.assertAlmostEqual(sum(p), 1)
                self.assertAlmostEqual(distribution(cfg, -x, .24)[0][0], p[2])
                self.assertAlmostEqual(distribution(cfg, -x, .24)[1], 1-e)

    def test_day(self):
        state = State(self.cfg, .25)
        gen = state.days([self.opener, self.concurrent, self.later])
        _, h, a, p = next(gen)
        self.assertEqual((h, a), (1500, 1500))
        self.assertAlmostEqual(p[1], .24)
        next(gen)
        self.assertFalse(state.rating)
        self.assertEqual(next(gen)[1:3], (1516, 1500))
        self.assertEqual(state.rating["B"], 1484)

    def test_season(self):
        for carry in [True, False]:
            state = State(replace(self.cfg, carry_return=carry), .25)
            state.replay([self.opener])
            self.assertAlmostEqual(state.before(2022, "A"), 1511.2)
            self.assertEqual(state.before(2022, "C"), 1400)
            state.replay([self.concurrent._replace(season=2022, date="2022-08-01")])
            self.assertAlmostEqual(state.before(2023, "A"), 1511.2 if carry else 1400)

    def test_future(self):
        def replay(rows):
            return [(h, a, p) for _, h, a, p in State(self.cfg, .25).days(rows)]
        base = [self.opener, self.later]
        self.assertEqual(replay(base), replay(base))
        changed = [self.opener, self.later._replace(hg=5),
                   self.opener._replace(date="2021-08-14")]
        self.assertEqual(replay(base), replay(changed)[:2])
        for bad in [base[::-1], [self.opener]*2]:
            with self.assertRaises(ValueError):
                replay(bad)
