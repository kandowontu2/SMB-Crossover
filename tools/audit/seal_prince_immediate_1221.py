"""Seal actual per-stage provenance for both Prince immediate-field changes."""
from pathlib import Path
import argparse,json
import study_prince_flag_immediate_1221 as C

ROOT=Path(__file__).resolve().parents[2]
H=C.H


def run(a):
    path=a.output/'receipt.json';q=json.loads(path.read_text());proofs=q['qualification']
    stages=('fields','fault-matched','fault-ordinary','mount','warm','isr-none','isr-matched','isr-ordinary')
    assert q['passed']and not q.get('qualification_errors')
    current=(ROOT/'tools/audit/qualify_prince_immediate_1221.py').read_bytes();current_hash=H(current)
    snapshots=q.get('qualification_wrapper_snapshots',{})
    for digest,text in snapshots.items():assert H(text.encode())==digest
    stage_hashes={}
    for name in stages:
        row=proofs[name];assert row['passed']and not row.get('failure'),name
        digest=row['wrapper_SHA256'];assert digest==current_hash or digest in snapshots,(name,digest)
        stage_hashes[name]=digest
        if 'candidate_SHA256'in row:assert row['candidate_SHA256']==q['candidate_SHA256']
        if 'resume_adapter_SHA256'in row:
            assert row['resume_adapter_SHA256']==H((ROOT/'tools/audit/resume_prince_immediate_isr_1221.py').read_bytes())
    assert stage_hashes['fault-matched']=='0fd70af18d5cffce0a47a37e2f17c53b55ddac3c4f026d9b6b54624fa95c9610'
    assert 'fields_pre_monitor_fix'in q['qualification_error_history']
    assert proofs['fields']['typed_entry_streams']==[0,3,1]
    for key in('typed_entries','count_initializers','A0_Done_entries'):assert proofs['fields']['counts'][key]==3
    for key in('immediate_counter_reads','count_decrements','immediate_flag_reads','paired_flag_commits','dispatch_A_overwrites'):
        assert proofs['fields']['counts'][key]==6156
    assert proofs['isr-none']['operand_state_coverage']['all_diagnostic_full_main_states_covered']
    assert proofs['isr-none']['operand_state_coverage']['all_three_actual_C000_entries_covered']
    assert len(proofs['fault-matched']['rows'])==len(proofs['fault-ordinary']['rows'])==9
    assert len(proofs['mount']['rows'])==6 and proofs['warm']['zero_PPU_reads_and_decoder_entries']
    control_path=ROOT/'docs/qa/prince-control-immediate-1221.json';control_bytes=control_path.read_bytes();control=json.loads(control_bytes)
    assert control['passed']and control['whole']['cycles_saved']==12312
    assert control['source_SHA256']==q['parent_source_SHA256']==H(Path(C.Parent.__file__).read_bytes())
    assert q['source_SHA256']==H(Path(C.__file__).read_bytes())and q['whole']['cycles_saved']==24624
    returns=q['whole']['parent']['decoder_returns'];child_returns=q['whole']['child']['decoder_returns']
    assert [(row['stream'],row['AXYP_SP'])for row in returns]==[(row['stream'],row['AXYP_SP'])for row in child_returns]
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();image=C.compose(raw)
    assert H(raw)==q['parent_SHA256']and H(image)==q['candidate_SHA256']and C.inverse(image,raw)==raw
    p=C.Parent.Parent.P;old,new=C.inspect(raw),C.inspect(image)
    before,after=map(p.Packet.carrier,(raw,image));cursor=len(old['header_bytes'])
    streams=[]
    for index in(0,3,1):
        packed=old['packed'][index]
        assert before[cursor:cursor+len(packed)]==after[cursor:cursor+len(packed)]==packed
        streams.append(H(packed));cursor+=len(packed)
    original=before[cursor:cursor+254];assert len(original)==254 and after[cursor:cursor+254]==original
    cursor+=254;packed=old['packed'][2];assert before[cursor:cursor+len(packed)]==after[cursor:cursor+len(packed)]==packed
    streams.append(H(packed));assert old['chunks']==new['chunks']and old['rows']==new['rows']
    allowed=set(range(p.DECODER,p.DECODER+169))|set(range(p.Packet.WORKER+0x16a,p.Packet.WORKER+0x16a+80))
    assert all(index in allowed for index,(a,b)in enumerate(zip(before,after))if a!=b)
    physical={p.CHR+p.PAGES[index//1024]*1024+index%1024 for index in allowed}|set(range(p.COOKIE,p.COOKIE+16))
    assert all(index in physical for index,(a,b)in enumerate(zip(raw,image))if a!=b)
    names=('study_prince_control_immediate_1221.py','study_prince_flag_immediate_1221.py',
        'qualify_prince_immediate_1221.py','check_prince_match_stack_faults_1221.py',
        'check_prince_match_stack_isr_1221.py','check_prince_y_cursor_mount_1221.py',
        'qualify_prince_y_cursor_1221.py','qualify_lives_portrait_isr_1214.py')
    sources={name:H((ROOT/'tools/audit'/name).read_bytes())for name in names}
    isrs=[proofs[name]for name in('isr-none','isr-matched','isr-ordinary')]
    q['source_qualification']=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,installable=False,
        native_complete=False,delivery_complete=False,native_samples_qualified_here=0,
        source_SHA256=H(Path(__file__).read_bytes()),sources=sources,actual_wrapper_SHA256_per_stage=stage_hashes,
        original_matched_wrapper_and_proof_retained=True,earlier_observer_error_explicitly_superseded=True,
        control_receipt=dict(path=control_path.relative_to(ROOT).as_posix(),SHA256=H(control_bytes)),
        control_cycles_saved=12312,additional_flag_cycles_saved=12312,combined_cycles_saved=24624,
        exact_all_four_decoder_public_returns=True,encoded_stream_SHA256_in_order0312=streams,
        original254_decoder_SHA256=H(original),original254_and_actor_music_art_outside_owners_literal=True,
        owner='Existing169-byte temporary main +80-byte helper and existing owner cookie; no allocation',
        reached_ISR_cuts=sum(row['reached_cuts']for row in isrs),actual_busy_NMIs=sum(row['actual_busy_NMIs']for row in isrs),
        actual_masked_IRQ_checks=sum(row['masked_IRQ_checks']for row in isrs),minimum_SP=min(row['minimum_SP']for row in isrs),
        limits='Existing legacy RAM1 PC1904/SP188 terminal and fresh public retry retained; runtime validator still compares first4 bytes, full16 publication/source digest retained. No automatic recovery, unmaskedIRQ, repeated134-frame/native qualification or delivery claim.',
        remaining='Root repeated native controls and final integration/delivery qualification.')
    temporary=path.with_name('receipt.json.tmp')
    temporary.write_text(json.dumps(q,indent=2)+'\n');temporary.replace(path)
    api=dict(passed=True,source_qualified=True,source_only=True,native_qualified=False,delivery_complete=False,
        parent_SHA256=q['parent_SHA256'],candidate_SHA256=q['candidate_SHA256'],
        algorithm_sources={name:sources[name]for name in('study_prince_control_immediate_1221.py','study_prince_flag_immediate_1221.py')},
        aggregate=dict(path=path.resolve().relative_to(ROOT).as_posix(),SHA256=H(path.read_bytes()),bytes=path.stat().st_size),
        source_seal=q['source_qualification'],
        wrapper_histories={digest:dict(bytes=len(text.encode()),aggregate_key='qualification_wrapper_snapshots.'+digest)
            for digest,text in snapshots.items()},
        observer_history=dict(current_error=False,
            superseded_keys=['qualification_error_history.'+key for key in q['qualification_error_history']]),
        ISR_resume_histories={name:proofs[name].get('validated_prefix_history',[])for name in('isr-none','isr-matched','isr-ordinary')})
    api_path=ROOT/'docs/qa/prince-immediate-source-1221.json'
    recovery=ROOT/'docs/qa/prince-immediate-pre-isr-snapshot-1221.json'
    assert recovery.exists()
    api['pre_ISR_recovery_snapshot']=dict(path=recovery.relative_to(ROOT).as_posix(),SHA256=H(recovery.read_bytes()))
    api_path.write_text(json.dumps(api,separators=(',',':'))+'\n')
    print('PRINCE_IMMEDIATE_SEALED',H(path.read_bytes()),path.stat().st_size,H(image),q['source_qualification']['reached_ISR_cuts'],flush=True)
    print('PRINCE_IMMEDIATE_SOURCE_API',H(api_path.read_bytes()),api_path.stat().st_size,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
