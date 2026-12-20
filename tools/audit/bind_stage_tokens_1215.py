"""Bind the roster, soundtrack, pipe and repeat-life checks to the installed parent."""
import json
from pathlib import Path
import sys
import install_verified_nightly_v1 as D
import check_stage_tokens_1215 as test
import check_stage_cache_1215 as cache

OUT = D.ROOT/'build/global-lag-1214'
PROOF = 'stage-tokens-qualification-1215.json'
CHILD = 'ca7d1cc1f7e7be7497f6edef6495e6f1264446e145658c151a90f0c7471b41a2'
PARENT = test.IMAGE
REPEAT = ('MEGA MAN','BURNS','SCROOGE MCDUCK','CELESTE MARIO','FF FIGHTER',
          'MINI MARIO','SUNNY','SMB3 BOWSER','SMB1 BOWSER','MR GIMMICK')


def qualify():
    data = json.loads((OUT/'dispatch.json').read_bytes())
    raw = D.T.B.ROM.read_bytes()
    assert D.H(raw) == PARENT and D.H(test.trial.compose(raw)) == CHILD
    cache.run()
    pairs = test.review(data)
    assert all(all(a>=b for a,b in zip(old,new,strict=True)) for old,new in pairs.values())
    assert all(not any(new[1:3]) for old,new in pairs.values())
    assert sum(old[3]-new[3] for old,new in pairs.values()) == 20
    audio = data['stage_queue_physical_audio_1215']
    checks = {}
    for name,b in audio[CHILD].items():
        a = audio[PARENT][name]
        assert len(a['ticks']) == len(b['ticks']) == 64
        assert a['queue'] == b['queue'] and b['first'] == a['first']-1
        assert b['compared_with'] == PARENT and b['identical_prefix_writes'] == a['total']
        x,y = a['ticks'],b['ticks']
        if name == 'MR GIMMICK':
            assert [t[0] for t in x[:4]] == [0,4,0,20] and y[1][0] == 24
            assert x[4:] == y[2:62] and a['total'] == sum(t[0] for t in y[:62])
        else:
            assert x == y and a['total'] == b['total']
        checks[name] = dict(writes=[a['total'],b['total']],identical_prefix=b['identical_prefix_writes'],
                            scripts=[a['script'],b['script']])
    assert set(REPEAT)-{'SMB1 BOWSER','MINI MARIO'} <= checks.keys() and len(checks) >= 18
    water = data['stage_pipe_music_1215']
    for key,task in ((PARENT,2),(CHILD,1)):
        r = water[key]
        v = r['results'][0]
        assert r['passed'] and v['down'] and v['theme']==v['driver']==2 and v['ticks']>=90
        assert [c[:3] for c in v['cues']] == [[128,1,0],[1,1,task],[128,0,0],[2,0,task]]
    game = data['lives_respawn_native_1215'][CHILD]['receipt']
    assert game['passed'] and game['ROM_SHA256']==CHILD and game['game_over_frames']>=8
    assert [v['lives_counter'] for v in game['lives']]==[2,1,0]
    assert all(v['name_matches'] and v['visible_sprites'] for v in game['lives'])
    repeats = {}
    for name in REPEAT:
        entry = data['lives_init_repeat'][CHILD][name]
        maps = entry['maps']
        assert [m['lives'] for m in maps] == [2,1,0] and maps[-1]['play']==120
        assert all(m['early']==0 and m['written']==([0]*5 if name=='CELESTE MARIO' else [416]*5) for m in maps), name
        repeats[name] = dict(cards=[m['card'] for m in maps], deaths=[m['dead'] for m in maps[:2]], script=entry['script'])
    controls = {}
    for name in ('MARIO','MR GIMMICK','MEGA MAN','SCROOGE MCDUCK','CELESTE MARIO','SMB3 BOWSER'):
        row = data['lives_native_foot'][CHILD][name]
        r = row['receipt']
        v = r['qm']
        controls[name] = dict(candidate=dict(native_execution=r['native_execution'],
            canonical_menu_lives_HUD_and_bottom199_passed=True, stage_Main_costs=v['stage_Main_costs'],
            confirm_to_lives_frames=v['confirm_to_lives_frames'],lives_to_stage_frames=v['lives_to_stage_frames'],
            images=[i['SHA256'] for i in row['images']]))
    files = [Path(x.__file__) for x in (D,D.Lives,test,cache,test.trial,test.trial.parent,
        test.trial.parent.queue,test.trial.parent.queue.music,test.trial.parent.cache,
        test.trial.parent.cache.refill,cache.pack,cache.pack.P)]
    files += [Path(__file__).with_name(n+'.py') for n in ('bind_stage_tokens_1215',
        'check_stage_queue_audio_1215','check_lives_music_start_1215','check_gimmick_repeat_1215',
        'check_stage_pipe_1215','check_stage_queue_calls_1215','study_lives_phase_cost_1215',
        'audit_lives_respawn_native_1215','check_gimmick_windows_1215')]
    proof = dict(qualified=True, installed=False, parent_SHA256=PARENT,image_SHA256=CHILD,
        sources=[dict(path=p.resolve().relative_to(D.ROOT).as_posix(),SHA256=D.H(p.read_bytes())) for p in files],
        private_native_controls=controls,phases=test.PHASES,paired_misses=pairs,physical_audio=checks,
        water=[water[k]['results'][0] for k in (PARENT,CHILD)], repeats=repeats,
        scope='101 canonical starts through four gameplay updates. 10 current controls, 91 pre-Bowser reset controls. Gimmick still misses three reads over eight gameplay frames. No zero-lag claim.')
    (OUT/PROOF).write_text(json.dumps(proof,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        D.install(D.ROOT/'docs/qa'/PROOF,test.trial,OUT,'stage-tokens-delivery-1215.json')
    else:
        qualify()
