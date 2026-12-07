"""Diagnostic manuel : python Tools/Droptimizer/tests/scenarios_dps.py (Windows, Internet)."""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sim_runner as runner

BASE = 'https://raw.githubusercontent.com/wowsims/wotlk/v0.1.92/ui/'


def upstream(path):
    with urlopen(BASE + path, timeout=30) as response:
        return json.load(response)


def profile(cls, spec, race, talents, folder, gear):
    return runner.build_raid_sim_request(dict(name='Test', level=80, **{'class': cls}, spec=spec,
        race=race, talents=talents, gear=upstream(f'{folder}/gear_sets/{gear}.gear.json')),
        {'duration': 180, 'iterations': 500})


def player(request):
    return request['raid']['parties'][0]['players'][0]


def measure(label, request):
    exe = Path(runner.__file__).parent / 'bin' / 'wowsimcli.exe'
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'request.json'
        path.write_text(json.dumps(request), encoding='utf-8')
        run = subprocess.run([exe, 'sim', '--infile', path], capture_output=True, timeout=180, check=True)
    data = json.loads(run.stdout)
    if data.get('errorResult'):
        raise RuntimeError(data['errorResult'])
    metrics = data['raidMetrics']['parties'][0]['players'][0]['dps']
    print(f"{label:35} {metrics['avg']:8.1f} DPS   (SD {metrics['stdev']:.0f})", flush=True)
    return metrics['avg']


def main():
    cat = profile('DRUID', 'feral', 'NightElf', '-543202132322010053120030310511-203503012', 'feral_druid', 'p2')
    enh = profile('SHAMAN', 'enhancement', 'Orc', '053030152-30405003105021333031131031051', 'enhancement_shaman', 'p2_wf')
    for label, req in [('Feral', cat), ('Enh', enh)]:
        actual = measure(label + ' runner defaults', req)
        print('target stats (index,value):', [(i,v) for i,v in enumerate(req['encounter']['targets'][0]['stats']) if v])
        req['encounter'] = copy.deepcopy(req['encounter'])  # runner shares the nested target across requests
        req['encounter']['targets'][0]['stats'] = [0]*20 + [10643]  # StatArmor in common.proto v0.1.92
        if label == 'Enh':
            player(req)['rotation'] = upstream('enhancement_shaman/apls/default_wf.apl.json')
        baseline = measure(label + ' reference', req)
        assert abs(baseline - actual) < 1, (label, actual, baseline)
        for stat, idx in [('SP', 5), ('AP', 11)]:
            trial = copy.deepcopy(req)
            player(trial)['bonusStats'] = {'stats': [0]*idx + [200]}
            value = measure(label + ' +200 ' + stat, trial)
            print('delta:', round(value-baseline, 1))
    cat_weapon = copy.deepcopy(cat)
    original = player(cat_weapon)['equipment']['items'][14]
    print('Feral MH reference:', original)
    original['id'] = 40388  # Journey's End; retain no gems for the comparison below
    original.pop('gems', None)
    measure('Feral staff 40388 (no gems)', cat_weapon)
    original['id'] = 45498
    measure('Feral polearm 45498 (no gems)', cat_weapon)
    ft = copy.deepcopy(enh)
    player(ft)['rotation'] = upstream('enhancement_shaman/apls/default_ft.apl.json')
    player(ft)['enhancementShaman']['options']['imbueMh'] = 'FlametongueWeapon'
    measure('Enh FT/FT physical MH', ft)
    mh = player(ft)['equipment']['items'][14]
    mh['id'] = 45612  # Constellus, P2 FT preset; keep enchant and gem unchanged
    measure('Enh FT/FT spellpower MH', ft)
    loot = [{'name':'Algalon', 'items':[{'id':45612, 'tags':'=ds=#h3#, #w6#', 'isCaster':True, 'isMelee':False}]}]
    assert runner.filter_bosses_for_class(loot, 'SHAMAN', 'enhancement'), 'Constellus excluded'


if __name__ == '__main__':
    main()
