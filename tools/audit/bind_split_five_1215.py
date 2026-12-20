"""Bind all roster pairs and representative repeat lives to the reset candidate."""
import json
import sys
from pathlib import Path
import install_verified_nightly_v1 as D
import study_bowser_respawn_1215 as trial
from study_split_five_1215 import first
from check_lives_phase_cost_1215 import PHASES
from check_lives_reset_comparison_1215 import read

OUT = D.ROOT / 'build/global-lag-1214'
PROOF = 'split-five-qualification-1215.json'
BASE = '40011eb0cbd9a3106c73bd2dca81461a49eff5d480923f7f988f247a9b253b3d'
RESET = '9ebca48f74ad3264c537948874a7b811c9882d3132f9430f83fba22254e390a0'
IMAGE = 'f0213d461dd69448b82bf7ca2a981ab3101203772516c2b14916c029cbdabf7a'
REPRESENTATIVES = ['MARIO', 'MINI MARIO', 'SMB3 BOWSER', 'SMB1 BOWSER', 'SCROOGE MCDUCK', 'CELESTE MARIO', 'BURNS', 'SUNNY', 'MEGA MAN']


def qualify():
    raw = D.T.B.ROM.read_bytes()
    image = trial.compose(raw)
    assert D.H(raw) == BASE and D.H(image) == IMAGE and trial.inverse(image) == raw
    reset = trial.five.compose(raw)
    assert D.H(reset) == RESET and trial.change(image,True) == reset
    trial.sunny.Map.check_dispatch(trial.blocks()[1], (23,27,31,41))
    first.compare(raw, reset, True)
    first.compare(raw, image)
    ledger = json.loads((OUT / 'dispatch.json').read_bytes())
    death = ledger['lives_respawn_native_1215'][IMAGE]['receipt']
    assert death['passed'] and death['ROM_SHA256'] == IMAGE and death['game_over_frames'] >= 8
    assert [v['lives_counter'] for v in death['lives']] == [2,1,0]
    assert all(v['name_matches'] and v['visible_sprites'] > 0 for v in death['lives'])
    repeats = {}
    for name in REPRESENTATIVES[1:]:
        trace = ledger['lives_init_repeat'][IMAGE][name]
        maps = trace['maps']
        assert [v['lives'] for v in maps] == [2,1,0] and maps[-1]['play'] == 120
        assert all(v['early'] == 0 for v in maps)
        if name == 'CELESTE MARIO':
            control = ledger['lives_init_repeat'][BASE][name]['maps']
            for old,new in zip(control,maps,strict=True):
                for key in ('written','early','indexedStoreReads','skippedClear','dead','lives','play','maxScroll'):
                    assert old.get(key) == new.get(key), (key,old.get(key),new.get(key))
                assert new['skippedClear'] and new['written'] == [0]*5
        else:
            assert all(v['written'] == [416]*5 for v in maps)
        repeats[name] = dict(script=trace['script'], cards=[v['card'] for v in maps],
                             death_frames=[v['dead'] for v in maps[:2]])
        if name.endswith('BOWSER'):
            assert repeats[name]['death_frames'] == [150,150]
    pairs = {}
    for name in D.T.Q.R.PREV.roster(raw):
        pair = {}
        versions = [('parent', BASE), ('reset', RESET)]
        if name in ledger['lives_native_foot'][IMAGE]:
            versions.append(('candidate', IMAGE))
        for key, sha in versions:
            row = ledger['lives_native_foot'][sha][name]
            audit = read(row, sha)
            r = row['receipt']
            q = r['qm']
            pair[key] = dict(confirm_to_lives_frames=q['confirm_to_lives_frames'],
                lives_to_stage_frames=q['lives_to_stage_frames'], stage_Main_costs=q['stage_Main_costs'],
                native_execution=r['native_execution'], canonical_menu_lives_HUD_and_bottom199_passed=True,
                screenshots=audit['images'], misses=dict(zip(PHASES, audit['frames'], strict=True)))
        a, b = pair['parent'], pair['reset']
        if 'candidate' in pair:
            final = pair['candidate']
            for key in ('misses','screenshots','confirm_to_lives_frames','lives_to_stage_frames'):
                assert final[key] == b[key], (name,key)
        assert all(a['misses'][p] >= b['misses'][p] for p in PHASES), name
        assert a['confirm_to_lives_frames'] >= b['confirm_to_lives_frames'], name
        pairs[name] = pair
    files = [Path(module.__file__) for module in (D, D.Lives, trial, trial.five, trial.sunny, first, first.parent,
             first.reset, first.reset.Old)]
    files += [Path(__file__).with_name(n+'.py') for n in ('bind_split_five_1215',
        'check_split_zero_isr_1215','check_lives_reset_comparison_1215','study_lives_phase_cost_1215',
        'study_lives_map_init_1215','audit_lives_respawn_native_1215','check_lives_phase_cost_1215','check_lives_death_1215')]
    proof = dict(qualified=True, installed=False, parent_SHA256=BASE, image_SHA256=IMAGE,
        sources=[dict(path=f.resolve().relative_to(D.ROOT).as_posix(), SHA256=D.H(f.read_bytes())) for f in files],
        private_native_controls={n:pairs.pop(n) for n in REPRESENTATIVES}, other_native_pairs=pairs,
        repeats=repeats, mario_game_over=death['game_over_frames'],
        reset_SHA256=RESET,
        scope='101 paired reset starts through four stage Main returns. Combined death fix tested on ten starts, nine repeat routes including both Bowsers. No zero-lag claim.')
    (OUT / PROOF).write_text(json.dumps(proof, separators=(',',':'))+'\n')


if __name__ == '__main__':
    if sys.argv[1:] == ['--install']:
        D.install(D.ROOT/'docs/qa'/PROOF, trial, OUT, 'split-five-delivery-1215.json')
    else:
        qualify()
