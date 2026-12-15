"""Compact binding of frozen current CF440B cold qualification stages."""
from pathlib import Path
import argparse,json
import compose_cf_cold_put_loops_1215 as Change

ROOT=Path(__file__).resolve().parents[2]
FILES=('profile_current_cf_cold_1215.py','study_cf_cold_put_loops_1215.py','qualify_cf_cold_put_loops_1215.py',
    'qualify_cf_cold_put_actual_faults_1215.py','qualify_cf_cold_put_isr_1215.py','compose_cf_cold_put_loops_1215.py')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--isr-json');a=ap.parse_args()
    raw=Change.Prototype.T.ROM.read_bytes();image=Change.compose(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    if a.isr_json:
        isr=json.loads(a.isr_json)
        assert isr['source_SHA256']==Change.H((ROOT/'tools/audit/qualify_cf_cold_put_isr_1215.py').read_bytes())
        outer['CF_cold_put_ISR_1215']=isr
    base=outer['CF_current_cold_profile_1215'];positive=outer['CF_cold_put_loops_prototype_1215']
    tests=outer['CF_cold_put_loops_qualification_1215'];fault=outer['CF_cold_put_actual_faults_1215'];isr=outer['CF_cold_put_ISR_1215']
    parent,candidate=Change.H(raw),Change.H(image)
    assert base['binding']['parent_SHA256']==parent and base['source_SHA256']==Change.H((ROOT/'tools/audit'/FILES[0]).read_bytes())
    for q,name in((positive,FILES[1]),(tests,FILES[2]),(fault,FILES[3]),(isr,FILES[4])):
        assert q['source_SHA256']==Change.H((ROOT/'tools/audit'/name).read_bytes())
        assert q['parent_SHA256']==parent and q['prototype_SHA256']==candidate
    assert positive['passed']and positive['saved_cycles']==1046925 and positive['complete_native_SMC_live_stack_and_ordered_hardware_equal']
    assert tests['kernel']['passed']and len(tests['kernel']['cases'])==13 and tests['kernel']['persistent_readback_faults']==9
    assert tests['forms']['passed']and len(tests['forms']['rows'])==4
    assert fault['passed']and len(fault['rows'])==5
    assert isr['passed']and len(isr['rows'])==4 and isr['failure']['passed']and len(isr['failure']['failure_heads'])==5
    assert all(r['passed']for r in isr['rows'])
    assert Change.inverse(image)==raw and Change.compose(image)==image and Change.inverse(raw)==raw
    changed=[i for i,(x,y)in enumerate(zip(raw,image,strict=True))if x!=y]
    assert changed and all(Change.AT<=i<Change.AT+480 for i in changed)
    assert image[Change.AT:Change.AT+313]==raw[Change.AT:Change.AT+313]
    nmi_at=16+127*8192+0x33c;assert raw[nmi_at:nmi_at+12]==bytes.fromhex('488a489848ada17d48ad3901')
    all_isr=isr['rows']+[isr['failure']]
    q=dict(source_qualified=True,parent_SHA256=parent,candidate_SHA256=candidate,
        source_SHA256=Change.H(Path(__file__).read_bytes()),sources={name:Change.H((ROOT/'tools/audit'/name).read_bytes())for name in FILES},
        changes=dict(physical_CHR=935,prefix_bytes=512,old_code=351,new_code=440,old_literal_prefix=313,
            directory_state_init_half_open=[0xa1e0,0xa200],actual_changed_bytes=len(changed),all_changed_bytes_before_directory=True),
        current_binding=base['binding'],resident_full_cold_CPU=[5220484,4173559],cycles_saved=1046925,
        store_and_independent_readbacks_each=23296,PPUDATA_reads=29473,
        full_native_8WRAM_live_stack_SMC_hardware_PPU_maps_publicflags_exact=True,
        kernel_cases=13,persistent_kernel_readback_failures=9,actual_resident_failures_and_clean_retries=5,
        public15_constructors=4,actual_retire_full_reloads=4,
        actual_initialized_owners=['BURNS','SMITH','IRON','BEANS'],
        reached_ISR_cuts=sum(r['reached_cuts']for r in all_isr),actual_busy_NMIs=sum(r['actual_NMI_executions']for r in all_isr),
        masked_hardware_IRQ_checks=sum(r['masked_IRQ_checks']for r in all_isr),minimum_SP=min(r['minimum_SP']for r in all_isr),
        interrupt_scope='Four genuine current menu/Select/Start cold contexts, both passes/allC destinations, source-wrap callers, and actual mismatchCLV/PLA/PLA/CLC/RTS unwind. Actual I=1: hardware IRQ masked, not an unmasked IRQ execution claim.',
        flags='OldBITMode forcesV0 for every output; newCLV on success and mismatch exits retains the exact private/public flags. V-only plus AX/C incoming-state NMI pairs have identical hardware/APU/state/timing. N/Z are overwritten at exact resident NMI ingress before its first branch.',
        preservation='All original PRG, compressed/art bytes, directory/state/init addresses and full v7 payload/header/retire/commit semantics remain literal. No new allocation, decoder archive re-encode or cookie change. Temporary prefix is erased/readbackFF before unchanged final publication.',
        composer='compose_cf_cold_put_loops_1215.compose/inverse; strict currentv7 local preimages, accepts disjoint descendants. Undo prefix layer before older CF archive/art/tail layers.',
        source_only=True,Mesen=False,ROM_files=0,scope='Current initialized typed CF cold/readback/retire contract. No arbitrary source corruption, old savestate or new native delivery claim.')
    outer['CF_cold_put_loops_final_1215']=q;tests['source_qualified']=True;tests['final_binding']='CF_cold_put_loops_final_1215'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CF_COLD_SOURCE_QUALIFIED '+json.dumps({k:q[k]for k in('candidate_SHA256','cycles_saved','actual_busy_NMIs','minimum_SP')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
