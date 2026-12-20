"""Bind the E127 reset to ten matching native menu/card pairs."""
import json,sys
from pathlib import Path
import install_verified_nightly_v1 as D
import study_lives_reset_1215 as R

ROOT=D.ROOT
OUTPUT=ROOT/'build/global-lag-1214'
PROOF='lives-reset-qualification-1215.json'
BASE='b984670e3d9fa0c9b88e81f2fc7de0b4952d4d6a34f0bff421ae2a591613fdfb'
NEW='6bbd237498f324b4ae9184d1f71258da291b2fc8bd4ece585b7d950a591eb634'

def qualify():
    raw=D.T.B.ROM.read_bytes()
    image=R.compose(raw)
    assert D.H(raw)==BASE and D.H(image)==NEW and R.inverse(image)==raw
    R.run()
    ledger=json.loads((OUTPUT/'dispatch.json').read_bytes())
    death=ledger['lives_respawn_native_1215'][NEW]['receipt']
    assert death['passed'] and len(death['lives'])==3 and death['game_over_frames']>=8
    controls={}
    for name in ('MARIO','MEGA MAN','SAMUS ARAN','BILL RIZER','LINK','JAY MCCRAY',
                 'PRINCE PERSIA','BURNS','MR GIMMICK','MINI MARIO'):
        pair={}
        for key,digest in [('parent',BASE),('candidate',NEW)]:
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
        assert len(a['screenshots'])==2 and a['screenshots']==b['screenshots']
        assert a['lives_to_stage_frames']==b['lives_to_stage_frames']
        assert a['confirm_to_lives_frames']>=b['confirm_to_lives_frames']
        assert a['before_free']>=b['before_free']
        assert len(b['stage_Main_costs'])>=4
        assert max(abs(x-y) for x,y in zip(a['stage_Main_costs'],b['stage_Main_costs'],strict=True))<=(27 if name=='BURNS' else 0)
        controls[name]=pair
    assert controls['MARIO']['candidate']['before_free']==0
    files=[Path(__file__),Path(R.__file__),Path(D.__file__),Path(D.Lives.__file__),
           ROOT/'tools/audit/audit_lives_respawn_native_1215.py',ROOT/'tools/audit/study_prince_byte_group_1215.py']
    proof=dict(qualified=True,installed=False,parent_SHA256=BASE,image_SHA256=NEW,
        sources=[dict(path=f.resolve().relative_to(ROOT).as_posix(),SHA256=D.H(f.read_bytes())) for f in files],
        private_native_controls=controls,cpu=ledger['shared_reset_cpu_1215'],
        death_frames=death['physical_frames'],scope='Only E127 E410..E43C. All 256 starting Y values, ten native menu/lives pairs, Mario natural Game Over. Burns stage Main deltas -1,-1,+27,0. No roster-wide timing claim.')
    (OUTPUT/PROOF).write_text(json.dumps(proof,indent=2)+'\n')

if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        D.install(ROOT/'docs/qa'/PROOF,R,OUTPUT,'lives-reset-delivery-1215.json')
    else:qualify()
