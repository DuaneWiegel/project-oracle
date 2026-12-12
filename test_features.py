import unittest

from features import generate, standings


def match(i, h="A", a="B", score=(1, 0), year=2019):
    return dict(date=f"{year}-08-{i:02}", season=year, home=h, away=a,
                hg=score[0], ag=score[1])


class FeatureTests(unittest.TestCase):
    def test_partial_and_complete_windows(self):
        rows = [match(1, score=(0, 3)), match(2, "B", "A", (1, 1))]
        rows.extend(match(i) for i in range(3, 8))
        first, *_, end = generate(reversed(rows))
        self.assertIsNone(first["home_ppg"])
        self.assertEqual(end["home_played"], 6)
        self.assertEqual(end["home_ppg"], 13 / 5)
        self.assertEqual(end["home_scored"], 1)
        self.assertEqual(end["home_conceded"], 0.2)
        self.assertEqual(end["away_gd"], -0.8)
        self.assertEqual(end["home_win"], 0.8)
        self.assertEqual(end["home_venue_ppg"], 12 / 5)

    def test_invariance(self):
        rows = [match(1), match(2), match(2, "C", "D")]
        changed = [match(1), match(2, score=(0, 5)), rows[2], match(3)]
        self.assertEqual(list(generate(rows)), list(generate(changed))[:3])
        with self.assertRaises(ValueError):
            list(generate([match(1), match(1, "C", "A")]))

    def test_reset(self):
        _, row = generate([match(1), match(1, "A", "C", year=2020)])
        self.assertEqual(row["home_played"], 0)
        self.assertEqual(row["home_rest_days"], 366)
        self.assertEqual(row["home_promoted"], 0)
        self.assertEqual(row["away_promoted"], 1)
        self.assertIsNone(row["home_last_points"])

    def test_rank_ignores_same_day_results(self):
        rows = [match(1, str(i), str(i+10)) for i in range(10)]
        out = list(generate(rows + [match(2, "0", "11"), match(2, "1", "12")]))
        self.assertIsNone(out[9]["home_rank"])
        for row in out[-2:]:
            self.assertEqual((row["home_rank"], row["away_rank"]), (1, 11))
        self.assertFalse(standings({}))
