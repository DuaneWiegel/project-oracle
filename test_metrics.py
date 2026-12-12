import json
import math
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree

import metrics


def sample():
    return [dict(model=m, season=2024, id=i, date=(date(2024, 8, 1) + timedelta(days=7*i)).isoformat(),
                 actual="HDAH"[i % 4], H=.5, D=.25, A=.25, diff=50, promoted=i == 0)
            for i in range(12) for m in ("selected", "frequency")]


class MetricsTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)

    def test_manual(self):
        summary = metrics.report(sample(), self.path)["2024"]["selected"]
        self.assertAlmostEqual(summary["log_loss"], 1.5 * math.log(2))
        self.assertAlmostEqual(summary["brier"], (.375 + .875) / 2)
        self.assertEqual(summary["accuracy"], .5)
        self.assertEqual(summary["precision"], dict(H=.5, D=None, A=None))
        self.assertEqual(summary["recall"], dict(H=1, D=0, A=0))
        self.assertEqual(summary["confusion"]["A"]["H"], 3)
        self.assertEqual(summary["by_diff"]["[50,150)"]["n"], 12)
        self.assertEqual(summary["by_promotion"]["either"]["n"], 1)
        self.assertEqual(summary["by_outcome"]["H"]["n"], 6)
        for curve in summary["calibration"].values():
            self.assertEqual(curve["ece"], 0)

    def test_bins(self):
        rows = [dict(sample()[0], H=1., D=0., A=0.), dict(sample()[0], actual="A")]
        cal = metrics.diagnostics(rows)["calibration"]["H"]
        self.assertEqual([x["index"] for x in cal["bins"]], [5, 9])
        self.assertEqual(cal["bias"], .25)
        self.assertEqual(cal["ece"], .25)
        self.assertEqual(metrics.pick(dict(A=.4, H=.4, D=.2)), "H")

    def test_paired(self):
        rows = sample()
        for r in rows:
            if r["model"] == "selected":
                r.update(H=1/3, D=1/3, A=1/3)
        result = metrics.report(rows, self.path)
        paired = result["2024"]["paired"]["frequency"]
        self.assertEqual(paired["valid_draws"], 2000)
        # Each contiguous four-week block has exactly the same outcome proportions.
        expected = math.log(3) - 1.5 * math.log(2)
        for x in paired["log_loss"]["ci95"]:
            self.assertAlmostEqual(x, expected)
        self.assertAlmostEqual(paired["brier"]["delta"], 2/3 - .625)
        self.assertEqual(result, metrics.report(rows[::-1], self.path))
        self.assertEqual(result, json.loads((self.path / "metrics.json").read_text()))
        for name in ("performance", "calibration"):
            root = ElementTree.parse(self.path / f"{name}-2024.svg")
            self.assertTrue(root.findall(".//{*}text"))
            self.assertTrue(root.findall(".//{*}circle" if name == "calibration" else ".//{*}rect"))

    def test_reject(self):
        rows = sample()
        for bad in ([], rows[1:], rows + rows[:1]):
            with self.assertRaises(ValueError):
                metrics.report(bad, self.path)
        for change in (dict(actual="D"), dict(H=float("nan")), dict(H=.4),
                       dict(H=0, A=.75), dict(H=1, A=-.25), dict(cutoff="later"),
                       dict(diff=30), dict(promoted="False"), dict(date="2024-08-03")):
            with self.assertRaises(ValueError):
                metrics.report([dict(rows[0], **change)] + rows[1:], self.path)
