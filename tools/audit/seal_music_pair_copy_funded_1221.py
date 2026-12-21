"""Prepare source-only sealing; run only after root approves the finite hash.

This binds the EB source model separately from the exact E55 packet rebase.
The operational native component and Pin are not compiled NES dependencies.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_music_pair_copy_funded_1221 as Study

Pin,ROOT=Study.Pin,Study.Pin.ROOT
H=lambda b:sha256(b).hexdigest()
KEY='Music_pair_copy_source_qualification_1221'
EB='eb201b4054cd091ac5a72ebd9c299730454b1b9c4dc263d6b89bb27a9f3287b5'
MODEL_CHILD='3da9e942c710ce4268df429e65a0fddab2021bca2cd5db22db06f399c231d7f5'
E55='e55aeec94f3626f87a65fa40a9eee53f781e0a7a5e24abd719ccedda1032dfec'
LOCAL_CHILD='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
PROOFS={
    'positive':('docs/qa/music-pair-copy-funded-positive-1221.json','e29aeaff4c787f886c7e8815053c2d5ca5d3437fb9c0bc35ca45735eabcab041'),
    'context':('docs/qa/music-pair-copy-context-1221.json','cc37c92b306909bbb5d842e3d3ecf3c70c1a4dcdff902e905a55881efc730654'),
    'runtime':('docs/qa/music-pair-copy-runtime-1221.json','14dc6b0e7b658a5f8b2d84a182b3a957d7e01fe6556dfefea4d529caa5f92283')}
FINITE_PATH='docs/qa/music-pair-copy-leaf-1221.json'
REQUIRED={'finite_Copy','recipe','runtime','admission','start-BURNS','start-MINI','start-JAY','start-STEVE'}
GROUPS=dict(all_counts_rawP=65536,overlap_page_factors=46080,allY_factors=5120,allA_factors=4096,allSP_factors=2048)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--approved-finite-sha256',required=True,help='Exact retained finite receipt hash approved by root before execution.')
    a=ap.parse_args();assert len(a.approved_finite_sha256)==64 and all(c in'0123456789abcdef'for c in a.approved_finite_sha256)
    proof_inputs={};proofs={}
    for role,(name,digest)in dict(PROOFS,finite=(FINITE_PATH,a.approved_finite_sha256)).items():
        blob=(ROOT/name).read_bytes();assert H(blob)==digest,(role,'Receipt changed')
        proof_inputs[role]=dict(path=name,SHA256=digest);proofs[role]=json.loads(blob)
    positive,context,runtime,finite=(proofs[k]for k in('positive','context','runtime','finite'))
    assert H(Path(Study.__file__).read_bytes())=='c44ad65433d9a3dc3d987fbf1c1e6e1f31503daf12247c22bba69efb3adf0c1a'
    p=Study.program();at,old,new=p['record'];record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex())
    assert at==1048592+493*1024+512 and len(old)==len(new)==512
    assert p['sizes']==dict(HOOK=660,EXT=466,AUX=24)
    assert p['before']['images']['HOOK']==p['after']['images']['HOOK']and p['before']['images']['AUX']==p['after']['images']['AUX']
    assert new[:466]==p['after']['images']['EXT']and new[466:491]==p['after']['images']['AUX'].ljust(25,b'\0')[::-1]
    assert new[491:]==bytes(21)
    for role,q in proofs.items():
        assert q['passed']is True and q['source_only']is True and q['Mesen']is False and q['ROM_files']==0,role
        assert(q['parent_SHA256'],q['candidate_SHA256'])==(EB,MODEL_CHILD),role
        assert q['source_record']==record,role
    assert positive['cases']==32 and positive['source_qualified']is False
    assert context['complete']is True and set(context['stages'])==REQUIRED-{'finite_Copy','recipe','runtime'}
    assert runtime['complete']is True and set(runtime['stages'])=={'recipe','runtime'}
    assert finite['leaf_component_qualified']is True and finite['source_qualified']is False
    leaf=finite['paired_Copy'];assert leaf['passed']is True and leaf['cases']==122880 and leaf['groups']==GROUPS
    for key in('count_byte0_means256','raw_AXYP_SP_at_Advance_and_Next_exact','all_output_and_pointer_writes_ordered_exact',
               'ordered_source_reads_exact','all_live_stack_bytes_exact','initialY_and_pointer_low_crossing'):
        assert leaf[key]is True,key
    selector=finite['selector_contract'];assert selector['passed']is True
    for key in('selector_push_pop_opcodes_literal','PLA_kills_old_A_NZ_before_BPL','common_SP201_and_original_target_live',
               'IRQ_I1_hardware_NMI_off_through_actual_Decode','public_raw_AXYP_SP_remains_qualified_by_existing32_whole_calls'):
        assert selector[key]is True,key
    assert selector['actual_selector_stack_and_local_dead_X_traces']==positive['selector_stack_and_dead_X_traces']
    assert finite['positive_proof']==proof_inputs['positive']
    traces=positive['selector_stack_and_dead_X_traces'];assert len(traces)==10 and {t['target']for t in traces}==set(range(6,16))
    assert not context['failures']and not runtime['failures']
    recipe=runtime['stages']['recipe'];whole=runtime['stages']['runtime']
    assert recipe['foreign_packet_rejections']==1024 and recipe['source_record']==record
    for key in('exact_inverse','idempotent_both_directions','outside512_literal','E55_outside512_literal','HOOK660_literal','AUX25_literal','EXT466_exact','original_bootstrap_readbacks_literal'):
        assert recipe[key]is True,key
    assert recipe['E55_in_memory_child_SHA256']==LOCAL_CHILD
    assert whole['cases']==32 and len(whole['rows'])==32 and whole['private_head_contexts']==3281
    for key in('all_private_heads_hardware_NMI_off_I1','public_raw_AXYP_SP_exact','all8RAM_maps_PPU_CHR_orderedIO_readcount_exact',
               'every_emitted_EXT_byte_verified','logical_Index_Meta_Lower_callback_exact'):
        assert whole[key]is True,key
    assert len(whole['selector_retirements'])==10
    assert len(context['stages']['admission']['rows'])==12
    for row in context['stages']['admission']['rows']:assert row['refusal_noPPUreads']and row['complete_retry_exact']
    for name in('BURNS','MINI','JAY','STEVE'):
        row=context['stages']['start-'+name];assert row['counts']['masked_IRQ']==row['counts']['hardware_NMI_masked']==row['reached_private_heads']
        assert row['selector_seen']==row['selector_retired']and row['selector_retired_before_every_reenable']and row['extra_selector_stack_exact']
        assert row['enabled_normal_NMIs']>0 and row['full_raw_public_flags']is True
    sources=dict(positive['parent_sealed_sources']);assert len(sources)==28
    for source_map in(context['sources'],runtime['sources'],finite['sources']):
        for name,digest in source_map.items():
            assert name not in sources or sources[name]==digest,name
            sources[name]=digest
    me=Path(__file__).resolve();sources[me.relative_to(ROOT).as_posix()]=H(me.read_bytes())
    for name,digest in sources.items():
        source=(ROOT/name).resolve();assert source.is_relative_to(ROOT)and source.suffix=='.py'and H(source.read_bytes())==digest,name
    assert 'tools/audit/music_source_pin_1221.py'not in sources and 'tools/audit/component_music_pair_copy_funded_1221.py'not in sources
    finite_adapter='tools/audit/qualify_music_pair_copy_leaf_1221.py';assert finite_adapter in finite['sources']
    for row in context['stages'].values():assert row['observed_qualifier_SHA256']==sources['tools/audit/qualify_music_pair_copy_context_1221.py']
    normalized,installed=Pin.read();assert installed==E55
    installed_bytes=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(installed_bytes)==E55 and installed_bytes[at:at+512]==old
    journal_path=ROOT/'docs/qa/karnov-header-hint-nightly-qualification-1221.json';journal=json.loads(journal_path.read_bytes())
    model=Pin.reverse(installed_bytes,journal);assert H(model)==EB and model[at:at+512]==old
    model_child=model[:at]+new+model[at+512:];local_child=installed_bytes[:at]+new+installed_bytes[at+512:]
    assert H(model_child)==MODEL_CHILD and H(local_child)==LOCAL_CHILD
    assert model_child[:at]+old+model_child[at+512:]==model
    assert local_child[:at]+old+local_child[at+512:]==installed_bytes
    assert local_child[:at]==installed_bytes[:at]and local_child[at+512:]==installed_bytes[at+512:]
    stages=dict(context['stages'],**runtime['stages'],finite_Copy=leaf);assert set(stages)==REQUIRED and all(v['passed']is True for v in stages.values())
    stage_sources={key:dict(proof_inputs['context'])for key in context['stages']}
    stage_sources.update({key:dict(proof_inputs['runtime'])for key in runtime['stages']});stage_sources['finite_Copy']=dict(proof_inputs['finite'])
    q=dict(qualified=True,source_qualified=True,gate_schema_version=1,schema='music-pair-copy-source-1221/v1',source_only=True,
        native_qualified=False,installed=False,ROM_files=0,Mesen=False,parent_SHA256=EB,candidate_SHA256=MODEL_CHILD,
        required_stages=sorted(REQUIRED),stages=stages,stage_sources=stage_sources,selector_contract=selector,proof_inputs=proof_inputs,
        approved_finite_SHA256=a.approved_finite_sha256,
        failure_histories=dict(positive=positive['failed_histories'],context=context['failures'],runtime=runtime['failures'],finite=finite['failed_histories']),
        source_seal=dict(sources=sources,source_record=record,packet_before_SHA256=H(old),packet_after_SHA256=H(new),compiled_producer_output_exact=True),
        local_rebase=dict(parent_SHA256=E55,candidate_SHA256=LOCAL_CHILD,outside512_literal=True,exact_inverse=True,
            inverse_input=dict(path=journal_path.relative_to(ROOT).as_posix(),SHA256=H(journal_path.read_bytes())),
            scope='Exact byte-local E55 rebase; component contexts above retain their actual EB model provenance. Native remains pending.'),
        observed_Pin_identities={k:v['observed_Pin_SHA256']for k,v in proofs.items()},
        operational_Pin=dict(path='tools/audit/music_source_pin_1221.py',SHA256=H(Path(Pin.__file__).read_bytes()),normalized_input_SHA256=H(normalized)),
        scope='Admitted current typed producers only. Paired Copy finite factors and actual ten selector lifetimes retain their original scopes. No arbitrary selector/callee cartesian, new payload-fault API, native or installation claim.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());assert KEY not in outer,'A source seal is immutable once written'
    outer[KEY]=q;temp=path.with_suffix('.tmp');temp.write_text(json.dumps(outer,separators=(',',':'))+'\n');temp.replace(path)
    target=ROOT/'docs/qa/music-pair-copy-qualification-1221.json';assert not target.exists(),'Existing seal is immutable'
    target.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PAIR_SOURCE_SEALED',H(target.read_bytes()),len(sources),EB,MODEL_CHILD,E55,LOCAL_CHILD,flush=True)


if __name__=='__main__':main()
