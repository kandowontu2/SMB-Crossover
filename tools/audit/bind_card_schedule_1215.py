"""Tie shared screen scheduling to the installed ROM and real native evidence."""
import json
import sys
from pathlib import Path
import install_verified_nightly_v1 as D
import study_card_schedule_1215 as trial
import check_card_window_1215 as windows
import check_card_schedule_1215 as check
import check_card_dispatch_1215 as dispatch
import check_card_isr_1215 as irq

OUT = D.ROOT/'build/global-lag-1214'
PROOF = 'card-schedule-qualification-1215.json'
PARENT = 'ca7d1cc1f7e7be7497f6edef6495e6f1264446e145658c151a90f0c7471b41a2'
CHILD = '45b6e440c7994d07471f546851ce4818fefcea2efeb2deb8ba475404fa951ad5'


def qualify():
    raw = D.T.B.ROM.read_bytes()
    image = trial.compose(raw)
    assert D.H(raw)==PARENT and D.H(image)==CHILD and trial.inverse(image)==raw
    check.source(raw,image)
    check.compare(raw,image)
    dispatch.check()
    assert not windows.audit(True)
    data = json.loads((OUT/'dispatch.json').read_bytes())
    pairs,controls={},{}
    starts=data['lives_native_foot']
    for name,row in starts[CHILD].items():
        a,b=(check.read(starts[key][name],key)['frames'] for key in (PARENT,CHILD))
        assert all(y<=x for x,y in zip(a,b,strict=True)) and b[1:3]==[0,0]
        pairs[name]=[a,b]
        if name in ('MARIO','MEGA MAN','PROTO MAN','MINI MARIO','GRANT','BURNS','MR GIMMICK','SMB3 BOWSER'):
            r=row['receipt']
            q=r['qm']
            controls[name]=dict(candidate=dict(native_execution=r['native_execution'],
                canonical_menu_lives_HUD_and_bottom199_passed=True,stage_Main_costs=q['stage_Main_costs'],
                confirm_to_lives_frames=q['confirm_to_lives_frames'],lives_to_stage_frames=q['lives_to_stage_frames']))
    assert len(controls)==8 and sum(not any(b) for a,b in pairs.values())==51
    audio=data['stage_queue_physical_audio_1215']
    checks={}
    for name,b in audio[CHILD].items():
        a=audio[PARENT][name]
        assert b['compared_with']==PARENT and a['queue']==b['queue']
        assert a['ticks']==b['ticks'] and len(b['ticks'])==64,name
        assert a['total']==b['total']==b['identical_prefix_writes'],name
        checks[name]=dict(writes=a['total'],scripts=[a['script'],b['script']])
    assert len(checks)>=15
    water=[]
    for key in (PARENT,CHILD):
        entry=data['stage_pipe_music_1215'][key]
        v=entry['results'][0]
        assert entry['passed'] and v['down'] and v['theme']==v['driver']==2 and v['ticks']==180
        assert [c[:3] for c in v['cues']]==[[128,1,0],[1,1,1],[128,0,0],[2,0,1]]
        water.append(v)
    game=data['lives_respawn_native_1215'][CHILD]['receipt']
    assert game['passed'] and game['ROM_SHA256']==CHILD and game['game_over_frames']>=8
    assert [v['lives_counter'] for v in game['lives']]==[2,1,0,2]
    assert all(v['name_matches'] and v['visible_sprites'] for v in game['lives'])
    repeats={}
    for name,entry in data['lives_init_repeat'][CHILD].items():
        maps=entry['maps']
        assert [m['lives'] for m in maps]==[2,1,0] and maps[-1]['play']==120
        assert all(m['early']==0 and m['written']==([0]*5 if not m.get('indexedStoreReads') else [416]*5) for m in maps),name
        repeats[name]=dict(cards=[m['card'] for m in maps],script=entry['script'])
    assert len(repeats)>=12 and 'MR GIMMICK' in repeats
    mega,_=irq.run('MEGA MAN')
    mario,flags=irq.run('MARIO')
    assert flags and flags==irq.run('MARIO',True)[1]
    assert {key[0] for key in mega|mario}=={start for _,start,_ in irq.SITES}
    files=[Path(x.__file__) for x in (D,D.Lives,trial,trial.fill,trial.roster,trial.phase,trial.split,
            trial.palette,trial.fill.L,trial.fill.F,windows,windows.window,windows.maps,check,dispatch,irq)]
    files+=[Path(__file__),Path(__file__).with_name('check_card_restart_1215.py')]
    proof=dict(qualified=True,installed=False,parent_SHA256=PARENT,image_SHA256=CHILD,
        sources=[dict(path=p.resolve().relative_to(D.ROOT).as_posix(),SHA256=D.H(p.read_bytes())) for p in files],
        private_native_controls=controls,paired_misses=pairs,physical_audio=checks,water=water,
        repeats=repeats,game_over_restart=game,interrupt_points=[len(mega),len(mario)],
        scope='101 initial controller starts through four Main returns. Matched images, 11 overlap controls. Remaining pre-card and early gameplay misses persist. No full-playthrough claim.')
    (OUT/PROOF).write_text(json.dumps(proof,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        D.install(D.ROOT/'docs/qa'/PROOF,trial,OUT,'card-schedule-delivery-1215.json')
    else:
        qualify()
