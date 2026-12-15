"""Bind frozen local WWF code, finite source gates and root's native6.

Read-only cartridge/native evidence; append one compact existing aggregate.
No emulator, installer, ROM writer, source mutation or allocation.
"""
from pathlib import Path
from hashlib import sha256
import argparse,inspect,json
import qualify_wwf_cold_pair_copy_1215 as Q

H=lambda b:sha256(b).hexdigest()
PARENT=Q.PIN
CANDIDATE='62834bf087f64dac6a5d4a7c585dfb6dd83fa55ca1d6715ee9245dde74dc5354'
FUNCTIONS=dict(recipe=('recipe',),public=('public','seed','arena','execute','compare','direct','pair'),
    faults=('faults','seed','arena','execute','compare','direct','pair'),isr=('interrupts','probe','seed','arena','execute'))


def function_binding(stage):
    text='\n'.join(inspect.getsource(getattr(Q,n))for n in FUNCTIONS[stage])
    return H((inspect.getsource(Q.Bus)+inspect.getsource(Q.CPU)+text).encode())


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Q.I.ROM.read_bytes();assert H(raw)==PARENT
    image=Q.C.compose(raw);assert H(image)==CANDIDATE and Q.C.inverse(image)==raw
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    source=outer['WWF_cold_pair_copy_qualification_1215'];assert source['passed']
    assert(source['parent_SHA256'],source['candidate_SHA256'])==(PARENT,CANDIDATE)
    assert H(Path(Q.C.__file__).read_bytes())==source['composer_SHA256']==Q.COMPOSER
    assert H(Path(Q.Study.__file__).read_bytes())==source['prototype_SHA256']==Q.PROTOTYPE
    for stage in FUNCTIONS:
        row=source['stages'][stage]
        assert row['passed']and row['active_function_SHA256']==function_binding(stage)
    assert len(source['stages']['public']['rows'])==6 and len(source['stages']['faults']['rows'])==9
    assert all(r['saved_cycles']==61441 for r in source['stages']['public']['rows'])
    native_path=Path(__file__).resolve().parents[2]/'build/global-lag-1214/dispatch.json'
    native=json.loads(native_path.read_bytes())['lives_native_foot'];rows=[]
    for name in Q.NAMES:
        before=native[PARENT][name]['receipt'];after=native[CANDIDATE][name]['receipt']
        assert before['passed']and after['passed']
        assert(before['ROM_SHA256'],after['ROM_SHA256'])==(PARENT,CANDIDATE)
        x,y=before['qm'],after['qm']
        assert(x['confirm_to_lives_frames'],y['confirm_to_lives_frames'])==(54,52)
        assert x['lives_to_stage_frames']==y['lives_to_stage_frames']
        assert x['stage_Main_costs']==y['stage_Main_costs'] and len(y['stage_Main_costs'])==4
        for key in('canonical_glyph_padding_exact','name_matches_canonical_menu','stage_name_matches_canonical_menu','lives_captured'):
            assert x[key]and y[key]
        for key in('menu_name_tiles','stage_top_name_row','stage_hud_values'):
            assert x[key]==y[key]
        assert {k:v for k,v in x['lives'].items()if k!='frame'}=={k:v for k,v in y['lives'].items()if k!='frame'}
        rows.append(dict(name=name,passed=True,confirm_to_lives_frames=[54,52],
            lives_to_stage_frames=y['lives_to_stage_frames'],stage_Main_costs_exact=True,
            canonical_menu_lives_HUD_first4Main=True))
    isr=source['stages']['isr'];cuts=sum(r['reached_cuts']for r in isr['rows'])+len(isr['failure']['reached_heads'])
    bindings={Path(p).name:H(Path(p).read_bytes())for p in(__file__,Q.__file__,Q.C.__file__,Q.Study.__file__)}
    q=dict(passed=True,status='SOURCE_AND_PRIVATE_NATIVE_QUALIFIED_NOT_INSTALLED',source_qualified=True,
        private_native_qualified=True,installed=False,source_only=True,Mesen_run_by_this_worker=False,
        parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,physical_PRG=96,CPU_C_half_open=[Q.C.START,Q.C.END],
        owned_bytes=70,old70_SHA256=Q.C.OLD_SHA,new70_SHA256=Q.C.NEW_SHA,new_storage=0,SMC=False,
        exact_inverse_local_and_disjoint=True,whole_core_CPU=[865502,804061],saved_cycles=61441,
        source_public_owners=6,public_raw_P_cases=4,fault_positions=[1,12289,24576],fault_kinds=['copy','write','readback'],
        failure_and_clean_retry_pairs=9,retire_auth_reject_reload_owners=6,
        busy_NMI_cuts=cuts,masked_IRQ_checks=cuts,minimum_ISR_SP=min(r['minimum_SP']for r in isr['rows']+[isr['failure']]),
        original_mapper_handoff_scope=isr['failure']['original_failure_mapper_pair_contract'],
        private_dead_stack_scope='Only relocated DE21/DEFA JSR return low bytes below the live public frame may differ; byteordered private writes and full live stack/rawreturn remain exact. No arbitrary interior entry or old savestate contract.',
        unchanged='All24KiB source bytes, independent second PPUDATA pass/first failing byte/header-last publication, six variant patch validators, music drivers/scores/timers and gameplay callbacks.',
        native_receipt='build/global-lag-1214/dispatch.json',native_namespace='lives_native_foot',native_rows=rows,
        source_receipt='build/ff-main-hot-lag-1214/receipt.json',source_namespace='WWF_cold_pair_copy_qualification_1215',
        source_gate_bindings={k:dict(active_function_SHA256=v['active_function_SHA256'],observed_qualifier_SHA256=v['observed_qualifier_SHA256'])for k,v in source['stages'].items()},
        bindings=bindings,scope='Normal initialized current six-owner cold producers and published wrappers; genuine maskedIRQ/busyNMI cuts. Native evidence is root-owned pairedsettled8 Downloads-parent vs privatecandidate; no install or delivery claim.')
    outer['WWF_cold_pair_copy_final_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Q.I.ROM.read_bytes()==raw
    print('WWF_COLD_PAIR_FINAL '+json.dumps({k:q[k]for k in('passed','source_qualified','private_native_qualified','candidate_SHA256','busy_NMI_cuts','minimum_ISR_SP','bindings')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
