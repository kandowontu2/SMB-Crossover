"""Bind frozen CF480 machine, finite source gates and root's actual native4.

Append one existing aggregate; no emulator, installer or cartridge output.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import qualify_cf_cold_source_fast_1215 as Q
import qualify_cf_cold_source_fast_isr_1215 as ISR

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
digest=lambda q:H(json.dumps(q,sort_keys=True,separators=(',',':')).encode())
PARENT='67fc429e9990498aae489b458688fc39e4aff0b85d0a5ef9c43a153198a3d078'
CANDIDATE='9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068'
NAMES=('BURNS','SMITH','IRON','BEANS')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Q.Batch.T.ROM.read_bytes();assert H(raw)==PARENT
    image=Q.C.compose(raw);assert H(image)==CANDIDATE and Q.C.inverse(image)==raw
    assert H(Path(Q.C.__file__).read_bytes())==Q.COMPOSER
    assert H(Path(Q.Change.__file__).read_bytes())==Q.C.PROTOTYPE_SHA
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    gate=outer['CF_cold_source_fast_qualification_1215'];irq=outer['CF_cold_source_fast_ISR_1215']
    assert gate['passed']and irq['passed']
    assert(gate['parent_SHA256'],gate['candidate_SHA256'])==(PARENT,CANDIDATE)
    assert(irq['parent_SHA256'],irq['candidate_SHA256'])==(PARENT,CANDIDATE)
    assert irq['source_SHA256']==H(Path(ISR.__file__).read_bytes())
    assert irq['unchanged_ISR_checker_SHA256']==H(Path(ISR.Prior.__file__).read_bytes())
    assert set(gate['stages'])=={'recipe','forms','callers','faults'}
    for row in gate['stages'].values():
        assert row['passed']and row['observed_qualifier_SHA256']==H(Path(Q.__file__).read_bytes())
    assert len(gate['stages']['forms']['rows'])==4
    assert all(r['cold_CPU']==[3958851,3785193]and r['cold_saved']==r['reload_saved']==173658 for r in gate['stages']['forms']['rows'])
    assert gate['stages']['callers']['remaining_source_reads']==14532
    assert len(gate['stages']['faults']['rows'])==5 and gate['stages']['faults']['history_failure_boundary_cases']==14
    assert len(irq['rows'])==4 and len(irq['failures'])==2
    native_path=ROOT/'build/global-lag-1214/dispatch.json'
    native=json.loads(native_path.read_bytes())['lives_native_foot'];rows=[]
    for name in NAMES:
        before=native[PARENT][name]['receipt'];after=native[CANDIDATE][name]['receipt']
        assert before['passed']and after['passed']
        assert(before['ROM_SHA256'],after['ROM_SHA256'])==(PARENT,CANDIDATE)
        x,y=before['qm'],after['qm']
        assert(x['confirm_to_lives_frames'],y['confirm_to_lives_frames'])==(198,192)
        assert x['lives_to_stage_frames']==y['lives_to_stage_frames']
        for key in('name_matches_canonical_menu','stage_name_matches_canonical_menu','lives_captured'):
            assert x[key]and y[key]
        assert x['canonical_glyph_padding_exact']==y['canonical_glyph_padding_exact']
        assert x['stage_display_contract']['passed']and y['stage_display_contract']['passed']
        for key in('menu_name_tiles','stage_top_name_row','stage_hud_values'):
            assert x[key]==y[key]
        costs=[x['stage_Main_costs'],y['stage_Main_costs']]
        assert len(costs[0])==len(costs[1])>=4
        delta=[b-a for a,b in zip(*costs)];assert max(map(abs,delta))<=4
        rows.append(dict(name=name,passed=True,confirm_to_lives_frames=[198,192],
            lives_to_stage_frames=y['lives_to_stage_frames'],stage_Main_costs=costs,stage_Main_cost_deltas=delta,
            observed_canonical_padding_flags=[x['canonical_glyph_padding_exact'],y['canonical_glyph_padding_exact']],
            canonical_menu_lives_HUD_first4Main=True,stage_cycles_claim='Measured arrays retained literally; not byteexact cycles.'))
    files=(__file__,Q.__file__,ISR.__file__,Q.C.__file__,Q.Change.__file__,Q.Forms.__file__,Q.Faults.__file__,Q.History.__file__,ISR.Prior.__file__,Q.Base.Current.__file__,Q.Base.Profile.__file__)
    sources={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in files}
    receipt='build/ff-main-hot-lag-1214/receipt.json'
    pergate={k:dict(receipt=receipt,namespace='CF_cold_source_fast_qualification_1215.stages.'+k,SHA256=digest(v))for k,v in gate['stages'].items()}
    pergate['ISR']=dict(receipt=receipt,namespace='CF_cold_source_fast_ISR_1215',SHA256=digest(irq))
    native_bound={h:{n:native[h][n]['receipt']for n in NAMES}for h in(PARENT,CANDIDATE)}
    pergate['root_native']=dict(receipt='build/global-lag-1214/dispatch.json',namespace='lives_native_foot[parent/candidate][four names].receipt',
        parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,names=list(NAMES),SHA256=digest(native_bound),images_excluded=True)
    cuts=sum(r['reached_cuts']for r in irq['rows']+irq['failures'])
    q=dict(passed=True,status='SOURCE_AND_PRIVATE_NATIVE_QUALIFIED_NOT_INSTALLED',source_qualified=True,
        private_native_qualified=True,installed=False,source_only=True,Mesen_run_by_this_worker=False,
        parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,source_parent_SHA256=PARENT,native_parent_SHA256=PARENT,
        source_native_bridge='All final forms/caller/fault/ISR gates run directly on67fc, matching native parent. Initial prototype timing used b27; finalfour-form67fc independently reproduces3958851->3785193. No0a43 reference normalization/lift used.',
        physical_CHR=935,prefix_bytes=512,code_bytes_before_after=[476,480],directory_state_init_fixed=[0xa1e0,0xa200],
        old_prefix_SHA256=Q.C.OLD_SHA,new_prefix_SHA256=Q.C.NEW_SHA,new_storage=0,new_SMC=False,
        codec_PRG_streams_body_shot_cookie_footer_literal=True,whole_constructor_CPU=[3958851,3785193],saved_cycles=173658,
        source_GetByte_reads=14532,nonwrapping_inlined_reads=14472,wrapping_helper_reads=60,caller_cases=16,
        private_live_frame_contract=gate['stages']['callers']['live_frame_scope'],
        actual_public_forms_and_retire_reload=4,real_resident_fault_reject_retry_pairs=5,history_failure_boundary_cases=14,
        reached_interrupt_cuts=cuts,busy_NMI_executions=3*cuts,masked_IRQ_checks=3*cuts,
        minimum_ISR_SP=min(r['minimum_SP']for r in irq['rows']+irq['failures']),
        IRQ_scope='ActualI1/NDFF cold; hardwareIRQ masked. No unmaskedIRQ or arbitrarycorrupttuple theorem.',
        failure_scope=gate['stages']['faults']['source_reader_scope'],
        preservation='Rawpublic/callerAXYP/SP/PC, all8WRAM/native33SMC/live stack,14,463 compressedbytes read twice,23,296 stores and independentreadbacks,1280FF restore/readback before full magic; exact byteorder/PPU/maps/hardware retained.',
        native_rows=rows,native_cost_scope='All four native loading waits198->192; original visibleholds unchanged. Actual stage costs vary -4..+4cycles and are preserved as measured; no exactcyclearray claim.',
        local_inverse_idempotent_disjoint=True,inverse_order='UndoCF480 child beforeCF476 historybatch; noinstalledparent read.',
        sources=sources,per_gate_receipt_SHA256=pergate,
        receipt=receipt,qualification_namespace='CF_cold_source_fast_qualification_1215',ISR_namespace='CF_cold_source_fast_ISR_1215',
        native_receipt='build/global-lag-1214/dispatch.json',native_namespace='lives_native_foot',
        scope='Normal initialized fourCF public/callback/cold contracts; source plus rootprivate native controls. Existing512Bcode grant only, frozenpreviousCF/WWF unchanged. Not a Downloads/Drive delivery claim.')
    outer['CF_cold_source_fast_final_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Q.Batch.T.ROM.read_bytes()==raw
    print('CF_SOURCE_FAST_FINAL '+json.dumps({k:q[k]for k in('passed','source_qualified','private_native_qualified','candidate_SHA256','reached_interrupt_cuts','minimum_ISR_SP','sources')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
