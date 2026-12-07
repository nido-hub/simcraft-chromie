import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sim_runner as runner


class TestEnhancement(unittest.TestCase):
    def test_rotations_match_imbues_and_target(self):
        rotations = []
        for imbue in ('WindfuryWeapon', 'FlametongueWeapon'):
            req = runner.build_raid_sim_request({'class':'SHAMAN', 'spec':'enhancement'}, {'enhancementMainHand':imbue})
            self.assertEqual(req['encounter']['targets'][0]['stats'], [0]*20+[10643])
            player = req['raid']['parties'][0]['players'][0]
            options = player['enhancementShaman']['options']
            self.assertEqual((options['imbueMh'], options['imbueOh']), (imbue, 'FlametongueWeapon'))
            self.assertTrue(player['rotation']['priorityList'])
            rotations.append(player['rotation'])
        self.assertNotEqual(*rotations)

    def test_spellpower_mace_not_caster_trinket_or_sword(self):
        items = [dict(id=i, tags=t, isCaster=True) for i,t in [(45612,'#h3#, #w6#'), (45518,'#s14#'), (1,'#w10#')]]
        bosses = runner.filter_bosses_for_class([{'items':items}], 'SHAMAN','enhancement')
        self.assertEqual(bosses[0]['items'], items[:1])
