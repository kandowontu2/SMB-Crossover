"""Bind the standalone CF timing change, excluding private shared-clear trials."""
from pathlib import Path
import json,sys
import qualify_cf_history_cursor_1215 as Q
import install_verified_nightly_v1 as D

R=Q.Trial
OUT=D.ROOT/'build/global-lag-1214'
PROOF='cf-history-qualification-1215.json'

def qualify():
    base=D.T.B.ROM.read_bytes()
    image=R.compose(base)
    parent,new=D.H(base),D.H(image)
    assert parent=='f9f5e953b734579772dfce80b006b2f15ed3e0076953d95f578030135d29f375'
    assert new=='44cf561dedf14e71121292fc2c53a5fdf3331d8f90e8c84d43c1c7579dfcf7b1'
    assert R.inverse(image)==base and base[:R.AT]==image[:R.AT] and base[R.AT+480:]==image[R.AT+480:]
    R.run()
    data=json.loads((OUT/'dispatch.json').read_bytes())
    results=data['CF_history_cursor_1215'][new]
    names=('BURNS','SMITH','IRON','BEANS')
    assert set(results)=={'faults','forms','leaves',*('isr-'+n for n in (*names,'literal','history'))}
    for k,v in results.items():
        assert v['passed'] and v['parent']==parent and v['composer']==D.H(Path(R.__file__).read_bytes())
        if k.startswith('isr-'):
            assert v['busy_NMIs']==v['masked_IRQ_checks']==3*v['reached_cuts']>0
            assert v['minimum_SP']>=142
    assert results['leaves']['cases']==6576
    assert [x['form'] for x in results['forms']['rows']]==list(range(4))
    assert all(x['cold_saved']==x['reload_saved']==245878 for x in results['forms']['rows'])
    assert len(results['faults']['rows'])==5 and all(x['actual_admission_rejected_then_complete_retry_exact'] for x in results['faults']['rows'])
    controls={}
    for n in names:
        pair={}
        for label,h in [('parent',parent),('candidate',new)]:
            row=data['lives_native_foot'][h][n]
            r=row['receipt'];q=r['qm']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['native_execution']['ROM_SHA256']==h
            assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
            assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3]==199
            pair[label]=dict(confirm_to_lives_frames=q['confirm_to_lives_frames'],
                before_free=q['controller_frame_phases']['before_lives']['input_free_frames'],
                lives_to_stage_frames=q['lives_to_stage_frames'],stage_Main_costs=q['stage_Main_costs'],
                screenshots=[i['SHA256'] for i in row['images']],native_execution=r['native_execution'],
                canonical_menu_lives_HUD_and_bottom199_passed=True)
        a,b=pair.values()
        assert len(a['screenshots'])==2 and a['screenshots']==b['screenshots']
        assert a['lives_to_stage_frames']==b['lives_to_stage_frames']
        assert (a['before_free'],b['before_free'])==(174,165)
        assert (a['confirm_to_lives_frames'],b['confirm_to_lives_frames'])==(190,181)
        assert len(b['stage_Main_costs'])>=4 and max(abs(x-y) for x,y in zip(a['stage_Main_costs'],b['stage_Main_costs'],strict=True))<=5
        controls[n]=pair
    files=[Path(__file__),*(Path(m.__file__) for m in (R,R.Parent,R.F,R.F.Batch,Q,Q.ISR,Q.History,Q.Faults,Q.Faults.Q,D,D.Lives))]
    proof=dict(qualified=True,installed=False,parent_SHA256=parent,image_SHA256=new,
        sources=[dict(path=f.resolve().relative_to(D.ROOT).as_posix(),SHA256=D.H(f.read_bytes())) for f in files],
        private_native_controls=controls,tests=results,
        scope='Only CF existing CHR935 prefix, version 7. Successful history cursor is overwritten by both STA $87 and STA $88 before each next run, and old ZP restored at return. No storage expansion or change to other owners. Nine fewer input-free frames on cold start. No zero-lag claim.')
    (OUT/PROOF).write_text(json.dumps(proof,indent=2)+'\n')

if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        D.install(D.ROOT/'docs/qa'/PROOF,R,OUT,'cf-history-delivery-1215.json')
    else:qualify()
