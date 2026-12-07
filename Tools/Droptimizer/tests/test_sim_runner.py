import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sim_runner import build_raid_sim_request, build_replace_input, parse_bulk_csv


SAMPLE_CHAR = {
    "name": "Ragnarök",
    "realm": "ChromieCraft",
    "race": "Orc",
    "class": "WARRIOR",
    "spec": "fury",
    "level": 80,
    "talents": "302023102331-305053000520310053120500351",
    "glyphs": {
        "major": [{"spellID": 58370}, {"spellID": 58357}, {"spellID": 58385}],
        "minor": [{"spellID": 58095}],
    },
    "professions": [
        {"name": "Engineering", "level": 450},
        {"name": "Jewelcrafting", "level": 450},
    ],
    "gear": {
        "items": [
            {"id": 45472, "enchant": 3817, "gems": [41285, 40003]},
            {"id": 45459},
            {"id": 46149, "enchant": 3808, "gems": [39996]},
            {"id": 45461, "enchant": 3831},
            {"id": 46146, "enchant": 3832, "gems": [39996, 39996]},
            {"id": 45611, "enchant": 3845, "gems": [39996]},
            {"id": 46148, "enchant": 3604, "gems": [39996]},
            {"id": 45241, "gems": [39996, 39996, 39996]},
            {"id": 45536, "enchant": 3823, "gems": [39996, 39996, 39996]},
            {"id": 45599, "enchant": 3826, "gems": [39996, 39996]},
            {"id": 45608, "gems": [39996]},
            {"id": 45534, "gems": [39996]},
            {"id": 42987},
            {"id": 45931},
            {"id": 45516, "enchant": 3789, "gems": [39996, 39996]},
            {"id": 45516, "enchant": 3789, "gems": [39996, 39996]},
            {"id": 45296, "gems": [39996]},
        ]
    },
}

SAMPLE_BOSSES = [
    {
        "name": "Algalon",
        "items": [
            {"id": 45609, "name": "Comet's Trail"},
            {"id": 45611, "name": "Solar Bindings"},
        ],
    },
    {
        "name": "Yogg-Saron",
        "items": [
            {"id": 45536, "name": "Legguards of Cunning Deception"},
        ],
    },
]


class TestSimRunner(unittest.TestCase):
    def test_build_raid_sim_request_warrior_fury(self):
        req = build_raid_sim_request(SAMPLE_CHAR, {"iterations": 1000, "duration": 180})
        player = req["raid"]["parties"][0]["players"][0]
        self.assertEqual(player["class"], "ClassWarrior")
        self.assertEqual(player["race"], "RaceOrc")
        self.assertIn("warrior", player)
        self.assertEqual(player["talentsString"], SAMPLE_CHAR["talents"])
        self.assertEqual(len(player["equipment"]["items"]), 17)
        self.assertEqual(player["profession1"], "Engineering")
        self.assertEqual(player["profession2"], "Jewelcrafting")
        self.assertEqual(req["simOptions"]["iterations"], 1000)

    def test_build_raid_sim_request_other_classes(self):
        for cls, spec, expected_key in [
            ("PALADIN", "retribution", "retributionPaladin"),
            ("MAGE", "fire", "mage"),
            ("ROGUE", "combat", "rogue"),
            ("DEATHKNIGHT", "unholy", "deathknight"),
            ("PRIEST", "shadow", "shadowPriest"),
        ]:
            ch = dict(SAMPLE_CHAR, **{"class": cls, "spec": spec})
            req = build_raid_sim_request(ch, {})
            player = req["raid"]["parties"][0]["players"][0]
            self.assertIn(expected_key, player)

    def test_build_replace_input_dedupes(self):
        rep, boss_map = build_replace_input(SAMPLE_BOSSES, fast_mode=True)
        self.assertFalse(rep["combinations"])
        self.assertTrue(rep["fast_mode"])
        ids = [it["id"] for it in rep["Items"]]
        self.assertEqual(ids, [45609, 45611, 45536])
        self.assertEqual(boss_map[45609], ["Algalon"])

    def test_parse_bulk_csv_dedupes_dual_slots(self):
        csv_text = (
            "[Comet's Trail@ItemSlotTrinket1],8691.5\n"
            "[Comet's Trail@ItemSlotTrinket2],8650.2\n"
            "[Solar Bindings@ItemSlotWrist],8350.0\n"
            "[BASE RESULT],8412.3\n"
        )
        parsed = parse_bulk_csv(csv_text, SAMPLE_BOSSES)
        self.assertAlmostEqual(parsed["baselineDps"], 8412.3)
        # Comet's Trail should appear once, with its higher DPS slot (Trinket1)
        comet = [x for x in parsed["items"] if x["itemName"] == "Comet's Trail"]
        self.assertEqual(len(comet), 1)
        self.assertEqual(comet[0]["slot"], "Trinket1")
        self.assertAlmostEqual(comet[0]["deltaDps"], 279.2, places=1)
        self.assertEqual(comet[0]["boss"], "Algalon")
        # Solar Bindings is a downgrade
        solar = [x for x in parsed["items"] if x["itemName"] == "Solar Bindings"][0]
        self.assertLess(solar["deltaDps"], 0)


if __name__ == "__main__":
    unittest.main()
