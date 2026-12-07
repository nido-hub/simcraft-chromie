import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from droptimizer import process_saved_variables_file
from report import generate_html_report
from sv_io import read_saved_variables

SAMPLE_RESULTS = {
    "timestamp": 1733590000,
    "raidKey": "Ulduar25",
    "raidLabel": "Ulduar 25",
    "characterName": "Ragnarök",
    "class": "WARRIOR",
    "spec": "fury",
    "baselineDps": 8412.3,
    "items": [
        {
            "itemId": 45609,
            "itemName": "Comet's Trail",
            "slot": "Trinket1",
            "boss": "Algalon",
            "dps": 8691.5,
            "deltaDps": 279.2,
            "deltaPct": 3.32,
        },
        {
            "itemId": 45611,
            "itemName": "Épée <Test>",
            "slot": "Wrist",
            "boss": "Algalon",
            "dps": 8350.0,
            "deltaDps": -62.3,
            "deltaPct": -0.74,
        },
    ],
    "byBoss": [
        {
            "name": "Algalon",
            "items": [
                {
                    "itemId": 45609,
                    "itemName": "Comet's Trail",
                    "slot": "Trinket1",
                    "boss": "Algalon",
                    "dps": 8691.5,
                    "deltaDps": 279.2,
                    "deltaPct": 3.32,
                },
                {
                    "itemId": 45611,
                    "itemName": "Épée <Test>",
                    "slot": "Wrist",
                    "boss": "Algalon",
                    "dps": 8350.0,
                    "deltaDps": -62.3,
                    "deltaPct": -0.74,
                },
            ],
        }
    ],
}


class TestEndToEnd(unittest.TestCase):
    def test_generate_html_report(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "report.html")
            generate_html_report(SAMPLE_RESULTS, out)
            with open(out, "r", encoding="utf-8") as f:
                html = f.read()
            self.assertIn("Ulduar 25", html)
            self.assertIn("Ragnarök", html)
            self.assertIn("Algalon", html)
            self.assertIn("Comet&#x27;s Trail", html)
            self.assertIn("Épée &lt;Test&gt;", html)
            self.assertIn("+279.2", html)
            self.assertIn("8412.3", html)

    def test_process_saved_variables_once(self):
        with tempfile.TemporaryDirectory() as td:
            sv_path = os.path.join(td, "Simulationcraft.lua")
            report_path = os.path.join(td, "report.html")
            with open(sv_path, "w", encoding="utf-8") as f:
                f.write(
                    """
SimulationCraftDB = {
    ["global"] = {
        ["droptimizerRequest"] = {
            ["timestamp"] = 1733590000,
            ["raidKey"] = "Ulduar25",
            ["raidLabel"] = "Ulduar 25",
            ["character"] = { ["name"] = "Ragnarök", ["class"] = "WARRIOR", ["spec"] = "fury" },
            ["bosses"] = { { ["name"] = "Algalon", ["items"] = { { ["id"] = 45609, ["name"] = "Comet's Trail" } } } },
        },
    },
}
"""
                )

            with patch("droptimizer.run_droptimizer", return_value=SAMPLE_RESULTS):
                processed = process_saved_variables_file(
                    sv_path,
                    bin_dir=td,
                    report_path=report_path,
                    config={"openBrowser": False},
                )
            self.assertTrue(processed)
            self.assertTrue(os.path.exists(report_path))
            db = read_saved_variables(sv_path)
            res = db["global"]["droptimizerResults"]
            self.assertAlmostEqual(res["baselineDps"], 8412.3)
            self.assertEqual(res["topUpgrades"][0]["itemName"], "Comet's Trail")


if __name__ == "__main__":
    unittest.main()
