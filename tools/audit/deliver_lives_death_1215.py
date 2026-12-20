"""Require two real deaths and paired native cards before replacing Downloads."""
import json,sys
from pathlib import Path
import check_lives_death_1215 as Check
import install_verified_nightly_v1 as D

R=Check.D
OUT=D.ROOT/'build/global-lag-1214'
PROOF='lives-death-qualification-1215.json'
FIXED=('MINI MARIO','BURNS','SMITH','IRON','BEANS')

def qualify():
    ledger=json.loads((OUT/'dispatch.json').read_bytes())
    deaths={}
    for name in (*FIXED,'MARIO','LUIGI','MEGA MAN','BILL RIZER','LINK','SAMUS ARAN','PRINCE PERSIA'):
        row=ledger['lives_init_repeat'][R.NEW][name]
        maps=row['maps']
        assert [m['lives'] for m in maps]==[2,1,0]
        cards=[m['card'] for m in maps]
        assert cards[0]<cards[1]<cards[2]
        frames=[m['dead'] for m in maps[:2]]
        assert frames[0]==frames[1]>0
        if name in FIXED:assert frames==[168,168]
        assert maps[2]['play']==120 and maps[2]['buttons']==193 and maps[2]['terminal'][:5]==[1,3,12,8,0]
        deaths[name]=dict(cards=cards,death_frames=frames,script=row['script'])
    controls={}
    for name in (*FIXED,'MARIO','MEGA MAN'):
        pair={}
        for key,digest in [('parent',R.BASE),('candidate',R.NEW)]:
            row=ledger['lives_native_foot'][digest][name]
            r=row['receipt'];q=r['qm']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['native_execution']['ROM_SHA256']==digest
            assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
            assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3]==199
            pair[key]=dict(confirm_to_lives_frames=q['confirm_to_lives_frames'],
                before_free=q['controller_frame_phases']['before_lives']['input_free_frames'],
                lives_to_stage_frames=q['lives_to_stage_frames'],stage_Main_costs=q['stage_Main_costs'],
                screenshots=[i['SHA256'] for i in row['images']],native_execution=r['native_execution'],
                canonical_menu_lives_HUD_and_bottom199_passed=True)
        a,b=pair.values()
        assert len(a['screenshots'])==2 and len(b['stage_Main_costs'])>=4
        for field in ('screenshots','lives_to_stage_frames','confirm_to_lives_frames','before_free','stage_Main_costs'):
            assert a[field]==b[field],(name,field,a[field],b[field])
        controls[name]=pair
    irq=Check.run()
    assert irq['heads']==47 and irq['cuts']==dict(IRQ=130,NMI=130)
    files=[Path(__file__),*(Path(mod.__file__) for mod in (R,R.M,Check,Check.P,D,D.Lives))]
    proof=dict(qualified=True,installed=False,parent_SHA256=R.BASE,image_SHA256=R.NEW,
        sources=[dict(path=f.resolve().relative_to(D.ROOT).as_posix(),SHA256=D.H(f.read_bytes())) for f in files],
        private_native_controls=controls,interrupts=irq,respawns=deaths,
        scope='PRG1 A49B..<A4FE. 512 dispatch cases. Twelve double-death controls, seven matched menu and lives pairs. No cold loading speedup.')
    (OUT/PROOF).write_text(json.dumps(proof,indent=2)+'\n')

if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        D.install(D.ROOT/'docs/qa'/PROOF,R,OUT,'lives-death-delivery-1215.json')
    else:qualify()
