"""Synthetic and cache-only tests. No network calls."""
from datetime import date, timedelta
from pathlib import Path
import tempfile
import unittest

from ingest import canonical, fetch, normalize


class TestIngest(unittest.TestCase):
    def setUp(self):
        names = [f"Club {i} FC" for i in range(20)]
        self.games = []
        for gap in range(1, 20):
            # Pair games on each date with disjoint teams, including reverse legs.
            step = 3 if gap in (1, 19) else 1
            for i in range(20):
                day = date(2025, 8, 1) + timedelta(days=len(self.games) // 2)
                self.games.append(dict(
                    team1=names[(i * step) % 20], team2=names[(i * step + gap) % 20],
                    score={"ft": [2, 1]}, round=f"Matchday {len(self.games) // 10 + 1}",
                    date=day.isoformat(), time="15:00"))

    def test_order_and_arrays(self):
        self.games[0]["score"] = [0, 0]
        rows = normalize(2025, self.games)
        self.assertEqual(len(rows), 380)
        self.assertEqual(rows[0][-2:], (0, 0))
        self.assertEqual(normalize(2025, self.games[::-1]), rows)

    def test_collision(self):
        self.games[0]["team1"] = "Club 0"
        with self.assertRaisesRegex(ValueError, "alias"):
            normalize(2025, self.games)

    def test_aliases(self):
        self.assertEqual(canonical(" AFC Bournemouth "), "Bournemouth")
        self.assertEqual(canonical("Sunderland AFC"), "Sunderland")
        self.assertEqual(canonical("Brighton & Hove Albion FC"), "Brighton & Hove Albion")

    def test_schema(self):
        for key, value in [("time", "24:01"), ("date", "2024-01-31"), ("score", [1, 0]),
                           ("score", {"ft": [False, 1]}), ("score", {"ft": [-1, 0]}),
                           ("team2", ""), ("round", None)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                normalize(2025, [dict(self.games[0], **{key: value})] + self.games[1:])

    def test_cache_integrity(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder) / "data"
            cache.write_bytes(b"corrupted")
            with self.assertRaisesRegex(ValueError, "unexpected"):
                fetch(cache, "", "0" * 40)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            normalize(2025, [self.games[0]] + self.games)
