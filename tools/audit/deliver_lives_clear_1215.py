"""Bind shared clear measurements and use the guarded Downloads installer."""
import json,sys
from pathlib import Path
import study_lives_clear_1215 as C
import install_verified_nightly_v1 as D

ROOT=D.ROOT
OUTPUT=ROOT/'build/global-lag-1214'
PROOF=OUTPUT/'lives-clear-qualification-1215.json'
BASE='5217814e79b396feb2e1a0867e6d88045b594d4ec2a1273a56d9edaa6ff49099'
NEW='b984670e3d9fa0c9b88e81f2fc7de0b4952d4d6a34f0bff421ae2a591613fdfb'

def qualify():
    raw=C.Lives.ROM.read_bytes()
    candidate=C.compose(raw)
    assert C.H(raw)==BASE and C.H(candidate)==NEW
    assert C.inverse(candidate)==raw and C.compose(candidate)==candidate
    study=json.loads((ROOT/'build/shared-attribute-render-1214/receipt.json').read_bytes())['shared_lives_clear_1215']
    assert study['parent']==BASE and study['candidate']==NEW and len(study['rows'])==3
    for flag,old in enumerate((C.OLD,C.ROSTER)):
        for p in (0,1,36,100,255):
            left,a=C.trial(old,p,flag)
            right,b=C.trial(C.program(flag),p,flag)
            assert left==right and a>b
            assert (a,b)==tuple(study['costs'][flag][k] for k in ('old','new'))
    ledger=json.loads((OUTPUT/'dispatch.json').read_bytes())
    controls={}
    for name in ('MEGA MAN','SAMUS ARAN','LINK','BILL RIZER','MARIO'):
        before,after=ledger['lives_clear_native_1215'][NEW][name]
        assert before['rom']==BASE and after['rom']==NEW
        assert before['hold']==after['hold'] and before['stage']==after['stage']
        assert before['frames']-after['frames']==(0 if name=='MARIO' else 1 if name=='SAMUS ARAN' else 2)
        r=ledger['lives_native_foot'][NEW][name]['receipt']
        q=r['qm']
        assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
        assert r['native_execution']['ROM_SHA256']==NEW and r['launch_context']=='shared_private_candidate'
        assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
        assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3]==199
        parent=ledger['lives_native_foot'][BASE][name]
        prior=parent['receipt']['qm']
        assert parent['receipt']['passed'] and parent['receipt']['native_execution']['ROM_SHA256']==BASE
        assert prior['confirm_to_lives_frames']==before['frames'] and q['confirm_to_lives_frames']==after['frames']
        assert prior['lives_to_stage_frames']==q['lives_to_stage_frames'] and prior['stage_Main_costs']==q['stage_Main_costs']
        assert [i['SHA256'] for i in parent['images']]==[i['SHA256'] for i in ledger['lives_native_foot'][NEW][name]['images']]
        controls[name]=dict(parent=before,measurement=after,candidate=dict(
            confirm_to_lives_frames=q['confirm_to_lives_frames'],lives_to_stage_frames=q['lives_to_stage_frames'],
            stage_Main_costs=q['stage_Main_costs'],native_execution=r['native_execution'],
            canonical_menu_lives_HUD_and_bottom199_passed=True))
    sources=[]
    for file in (Path(__file__),Path(C.__file__),Path(D.__file__),Path(D.Lives.__file__),
                 ROOT/'tools/audit/check_lives_clear_native_1215.py',ROOT/'tools/audit/study_prince_byte_group_1215.py'):
        sources.append(dict(path=file.resolve().relative_to(ROOT).as_posix(),SHA256=C.H(file.read_bytes())))
    proof=dict(qualified=True,installed=False,parent_SHA256=BASE,image_SHA256=NEW,
        sources=sources,private_native_controls=controls,source=study,
        scope='Two fixed-size PRG10 clears. Exact ordered target writes and CPU return state, five native controls. No roster-wide timing claim.')
    PROOF.write_text(json.dumps(proof,indent=2)+'\n')
    print('Qualified',NEW)

if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        D.install(ROOT/'docs/qa'/PROOF.name,C,OUTPUT,'lives-clear-delivery-1215.json')
    else:
        qualify()
