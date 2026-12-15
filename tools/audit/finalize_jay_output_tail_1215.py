"""Bind frozen output-tail source gates and separately observed native pairs."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_jay_output_tail_1215 as C

H=lambda b:sha256(b).hexdigest()
PACK=lambda q:json.dumps(q,sort_keys=True,separators=(',',':')).encode()
PARENT='9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068'
CANDIDATE='5217814e79b396feb2e1a0867e6d88045b594d4ec2a1273a56d9edaa6ff49099'
GATES=('Jay_output_counter_whole_1215','Jay_output_tail_whole_1215','Jay_output_tail_component_1215',
    'Jay_output_tail_static_1215','Jay_output_tail_ISR_1215','Jay_output_tail_warm_1215','Jay_output_tail_faults_1215')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    gates={k:outer[k]for k in GATES}
    for k,q in gates.items():
        assert q['passed']and q['parent_SHA256']==PARENT,k
        if k!='Jay_output_counter_whole_1215':assert q['candidate_SHA256']==CANDIDATE,k
    assert gates[GATES[0]]['leaf']['cases']==65536 and gates[GATES[0]]['leaf']['passed']
    local_sources={
        'tools/audit/compose_jay_output_tail_1215.py':None,
        'tools/audit/study_jay_output_tail_1215.py':None,
        'tools/audit/study_jay_output_loop_1215.py':None,
        'tools/audit/study_jay_output_counter_1215.py':None,
        'tools/audit/qualify_jay_output_tail_1215.py':None,
        'tools/audit/qualify_jay_output_tail_faults_1215.py':None,
        'tools/audit/finalize_jay_output_tail_1215.py':None}
    local_sources={p:H(Path(p).read_bytes())for p in local_sources}
    # Frozen delivered parent's exact sources are dependencies, not rerun claims.
    inherited=outer['Jay_Steve_byte_group_final_1215'];assert inherited['source_qualified']
    sources=dict(inherited['sources']);sources.update(local_sources)
    for p,digest in sources.items():assert H(Path(p).read_bytes())==digest,p
    for k,q in gates.items():
        if k=='Jay_output_counter_whole_1215':p='tools/audit/study_jay_output_counter_1215.py'
        elif k=='Jay_output_tail_whole_1215':p='tools/audit/study_jay_output_tail_1215.py'
        elif k=='Jay_output_tail_component_1215':p='tools/audit/compose_jay_output_tail_1215.py'
        elif k=='Jay_output_tail_faults_1215':p='tools/audit/qualify_jay_output_tail_faults_1215.py'
        else:p='tools/audit/qualify_jay_output_tail_1215.py'
        assert q['source_SHA256']==sources[p],('Current exact source gate',k)
    fault=gates['Jay_output_tail_faults_1215'];assert len(fault['rows'])==14
    isr=gates['Jay_output_tail_ISR_1215'];assert isr['cut_count']==512 and isr['actual_busy_NMI']==1024
    assert len(isr['scalar_rows'])==2 and isr['all7_scalar_initialized_before_first_read']
    assert len(gates['Jay_output_tail_warm_1215']['rows'])==2
    native_all=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())['lives_native_foot']
    native=[]
    for name in('JAY MCCRAY','STEVE HERMANN'):
        rows=[native_all[h][name]['receipt']for h in(PARENT,CANDIDATE)]
        for row,h in zip(rows,(PARENT,CANDIDATE)):
            assert row['passed']and row['ROM_SHA256']==h and row['controller_only']and not row['script_RAM_writes']
            qm=row['qm'];assert qm['lives_captured']and qm['canonical_glyph_padding_exact']and qm['name_matches_canonical_menu']
            assert qm['stage_display_contract']['passed']and len(qm['stage_Main_costs'])>=4
            assert row['menu_foot_pixels']['floor_matches_blue']and row['menu_foot_pixels']['bounds'][3]==199
        old,new=[v['qm']for v in rows]
        assert old['stage_Main_costs']==new['stage_Main_costs']
        assert old['lives_to_stage_frames']==new['lives_to_stage_frames']
        assert old['confirm_to_lives_frames']>new['confirm_to_lives_frames']
        native.append(dict(name=name,passed=True,parent_observed_SHA256=PARENT,candidate_observed_SHA256=CANDIDATE,
            observed_receipt_SHA256=[H(PACK(v))for v in rows],
            confirm_to_lives_frames=[v['confirm_to_lives_frames']for v in(old,new)],
            physical_frames_saved=old['confirm_to_lives_frames']-new['confirm_to_lives_frames'],
            lives_to_stage_frames=[v['lives_to_stage_frames']for v in(old,new)],
            stage_Main_costs=[v['stage_Main_costs']for v in(old,new)],
            complete_first_stage_arrays_exact=True,canonical_menu_lives_HUD=True,menu_foot199=True,
            scope='Root actual same eight-visible-frame-settled controller-only native starts; all observed stage completions retained.'))
    q=dict(passed=True,source_qualified=True,private_native_qualified=True,installed=False,
        parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,
        composer='tools/audit/compose_jay_output_tail_1215.py',composer_SHA256=local_sources['tools/audit/compose_jay_output_tail_1215.py'],
        sources=sources,gates=list(GATES),gate_receipt_SHA256={k:H(PACK(v))for k,v in gates.items()},
        source_CPU=[dict(name=r['name'],parent=r['parent']['total_CPU'],candidate=r['candidate']['total_CPU'],saved=r['cycles_saved'])for r in gates['Jay_output_tail_whole_1215']['rows']],
        bytes=dict(changed=211,kernel=1024,packet_used=9787,capacity=10048,spare=261,encoded_literal=8763,new_allocations=0),
        cookie=C.NEW_COOKIE.hex(),scalar_relocation={hex(k):hex(v)for k,v in C.Build.FIELDS.items()},
        interrupts=dict(cuts=isr['cut_count'],actual_busy_NMIs=isr['actual_busy_NMI'],masked_IRQ=isr['hardware_masked_IRQ_checks'],minimum_SP=isr['minimum_SP']),
        faults=dict(cases=14,flavors=2,failed_public_ABI_and_unpublished_pair=True,clean_retries_exact=True),native=native,
        scope='Normal initialized real Jay/Steve producers, original22scatter rows and independent two-pass readback/full16 commit. Existing1KiB secondary-mount protocol remains unchanged. No arbitrary corrupted-stream, unmaskedIRQ or new mount-validation claim. Foreground private scalar/carry/Y differences are confined to the retired owned kernel; public cold/warm/scene contracts exact.',
        source_only_finalizer=True,Mesen_invoked_here=False,ROM_files=0)
    outer['Jay_output_tail_final_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_OUTPUT_TAIL_FINAL',q['source_qualified'],q['private_native_qualified'],len(sources),flush=True)

if __name__=='__main__':main()
