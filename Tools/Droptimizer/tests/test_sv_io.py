import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sv_io import (
    find_saved_variables_files,
    parse_lua_table,
    read_saved_variables,
    serialize_lua_value,
    write_droptimizer_results,
)

SAMPLE_SV = """
SimulationCraftDB = {
	["profileKeys"] = {
		["Ragnarök - ChromieCraft"] = "Ragnarök - ChromieCraft",
	},
	["global"] = {
		["droptimizerRequest"] = {
			["timestamp"] = 1733590000,
			["raidKey"] = "Ulduar25",
			["raidLabel"] = "Ulduar 25",
			["character"] = {
				["name"] = "Ragnarök",
				["class"] = "WARRIOR",
				["spec"] = "fury",
				["level"] = 80,
				["gear"] = {
					["items"] = {
						{ ["id"] = 45472, ["enchant"] = 3817, ["gems"] = { 41285, 40003 } },
						{ ["__json_null"] = true },
					},
				},
			},
			["bosses"] = {
				{
					["name"] = "Algalon",
					["items"] = {
						{ ["id"] = 45609, ["name"] = "Épée de l'écuyer" },
					},
				},
			},
		},
	},
	["profiles"] = {
		["Ragnarök - ChromieCraft"] = {
			["minimap"] = {
				["hide"] = false,
			},
		},
	},
}
"""


class TestSavedVariablesIO(unittest.TestCase):
    def test_parse_and_roundtrip_utf8(self):
        with tempfile.TemporaryDirectory() as td:
            sv_path = os.path.join(td, "Simulationcraft.lua")
            with open(sv_path, "w", encoding="utf-8") as f:
                f.write(SAMPLE_SV)

            db = read_saved_variables(sv_path)
            req = db["global"]["droptimizerRequest"]
            self.assertEqual(req["timestamp"], 1733590000)
            self.assertEqual(req["character"]["name"], "Ragnarök")
            self.assertEqual(req["bosses"][0]["items"][0]["name"], "Épée de l'écuyer")
            self.assertEqual(req["character"]["gear"]["items"][0]["gems"], [41285, 40003])

            results = {
                "timestamp": 1733590000,
                "raidLabel": "Ulduar 25",
                "characterName": "Ragnarök",
                "spec": "fury",
                "baselineDps": 8412.3,
                "topUpgrades": [
                    {
                        "itemId": 45609,
                        "itemName": "Épée de l'écuyer",
                        "slot": "Trinket1",
                        "boss": "Algalon",
                        "deltaDps": 279.2,
                        "deltaPct": 3.32,
                    }
                ],
            }
            write_droptimizer_results(sv_path, results)

            db2 = read_saved_variables(sv_path)
            # Preserves existing profiles and request
            self.assertIn("Ragnarök - ChromieCraft", db2["profiles"])
            self.assertEqual(db2["profiles"]["Ragnarök - ChromieCraft"]["minimap"]["hide"], False)
            self.assertEqual(db2["global"]["droptimizerRequest"]["timestamp"], 1733590000)
            # Wrote results accurately
            res2 = db2["global"]["droptimizerResults"]
            self.assertAlmostEqual(res2["baselineDps"], 8412.3)
            self.assertEqual(res2["topUpgrades"][0]["itemName"], "Épée de l'écuyer")

    def test_find_multiple_accounts(self):
        with tempfile.TemporaryDirectory() as td:
            for acc in ("ACC1", "ACC2"):
                p = os.path.join(td, "WTF", "Account", acc, "SavedVariables")
                os.makedirs(p)
                with open(os.path.join(p, "Simulationcraft.lua"), "w", encoding="utf-8") as f:
                    f.write("SimulationCraftDB = {}\n")
            found = find_saved_variables_files(td)
            self.assertEqual(len(found), 2)


if __name__ == "__main__":
    unittest.main()
