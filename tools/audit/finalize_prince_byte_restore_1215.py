"""Bind independent source gates for the frozen Prince five-stage child."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_prince_byte_restore_1215 as Change

H=lambda b:sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
PARENT='0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
CANDIDATE='97ad1c20383ea47fba4cf57cdbf592d27f575e741f83e482a18b63e152a999bb'
COMPOSER='b2b1a47d32d859b9509f88069b2eba2a7ebe76313f77f56c89c27e16eb43dc33'
GATES={
    'Prince_byte_restore_whole_1215':'study_prince_byte_restore_1215.py',
    'Prince_byte_mount_faults_1215':'qualify_prince_byte_mount_faults_1215.py',
    'Prince_byte_restore_faults_1215':'qualify_prince_byte_restore_faults_1215.py',
    'Prince_byte_restore_ISR_1215':'qualify_prince_byte_restore_isr_1215.py',
    'Prince_byte_lifetime_1215':'qualify_prince_byte_lifetime_1215.py',
}


def review(output,validator_path,validator_key):
    validator_path=validator_path.resolve()
    assert H(Path(Change.__file__).read_bytes())==COMPOSER,'Frozen composer'
    Change.bindings()
    raw=Change.Build.C.ROM.read_bytes();assert H(raw)==PARENT,'All source jobs finish on pinned installed parent before delivery'
    image=Change.compose(raw);assert H(image)==CANDIDATE
    assert Change.inverse(image,PARENT)==raw and Change.compose(image)==image
    parsed=Change.inspect(image);parent=Change.inspect(raw)
    receipt=output/'receipt.json';outer=json.loads(receipt.read_bytes());bound={}
    for key,source in GATES.items():
        q=outer[key];assert q['passed'],key
        assert q.get('candidate_SHA256',q.get('prototype_SHA256'))==CANDIDATE,(key,'Candidate binding')
        assert q.get('parent_SHA256',q.get('installed_SHA256'))==PARENT,(key,'Parent binding')
        source_hash=H(Path(__file__).with_name(source).read_bytes())
        assert q['source_SHA256']==source_hash,(key,'Qualifier source binding')
        if 'composer_source_SHA256'in q:assert q['composer_source_SHA256']==COMPOSER,key
        bound[key]=dict(passed=True,source='tools/audit/'+source,SHA256=source_hash,
            evidence_SHA256=H(json.dumps(q,sort_keys=True,separators=(',',':')).encode()))
    whole=outer['Prince_byte_restore_whole_1215'];mount=outer['Prince_byte_mount_faults_1215']
    faults=outer['Prince_byte_restore_faults_1215'];isr=outer['Prince_byte_restore_ISR_1215'];life=outer['Prince_byte_lifetime_1215']
    assert whole['cycles_saved']==3388684 and whole['prototype']['total_source_CPU_cycles']==6208214
    assert whole['exact_initialized_native_all8WRAM_PPU_CHR_maps_after_cookie_normalization']
    assert len(mount['rows'])==6 and all(r['events']['no_decoder_execution_after_fault']for r in mount['rows'])
    assert len(faults['faults'])==6 and len(faults['transitions'])==2 and len(faults['warm'])==2
    assert faults['legacy_private_stream_read_fault']['unchanged']
    assert isr['passed'] and isr['reached_cuts']==2121 and isr['actual_NMI_executions']==6363 and isr['hardware_masked_IRQ_checks']==6363
    assert life['remount_bytes']==254 and life['no_retired_helper_execution'] and life['restored_actor_instructions_and_operands_exact']
    assert life['stages']==[0,24,8,32,16]and life['decoders']==[0,3,1,2]
    external=json.loads(validator_path.read_bytes());v=external[validator_key]
    assert v['passed'] and v['parent_SHA256']==PARENT and v['candidate_SHA256']==CANDIDATE,'Independent validator closure'
    assert v['composer_source_SHA256']==COMPOSER,'Independent composer binding'
    validator_name='tools/audit/audit_prince_byte_restore_lifetime_1215.py'
    validator_source=ROOT/validator_name;assert H(validator_source.read_bytes())==v['source_SHA256']
    bound[validator_key]=dict(passed=True,receipt=str(validator_path),source=validator_name,SHA256=v['source_SHA256'],
        evidence_SHA256=H(json.dumps(v,sort_keys=True,separators=(',',':')).encode()))
    grant=ROOT/'docs/qa/allocations/prince-byte-codec-1215.json';allocation=json.loads(grant.read_bytes())
    assert allocation['parent_SHA256']==PARENT and allocation['initial_candidate_SHA256']==CANDIDATE
    assert allocation['new_ROM_pages']==allocation['new_WRAM_banks']==0
    sources={str(Path(Change.__file__).relative_to(ROOT)):COMPOSER}
    sources.update({'tools/audit/'+name:digest for name,digest in Change.SOURCES.items()})
    sources.update({q['source']:q['SHA256']for q in bound.values()})
    for name in('qualify_prince_cold_bit_reader_1215.py','qualify_prince_cold_bit_reader_faults_1215.py',
        'qualify_prince_cold_bit_reader_isr_1215.py','check_prince_cold_header_compact_1130.py',
        'study_cf_main_hot_lag_1214.py','qualify_empty_actor_music_m0_1214.py','qualify_lives_portrait_isr_1214.py',
        'compose_shared_pair_header_1214.py'):
        sources['tools/audit/'+name]=H(Path(__file__).with_name(name).read_bytes())
    sources[str(grant.relative_to(ROOT))]=H(grant.read_bytes())
    sources[str(Path(__file__).relative_to(ROOT))]=H(Path(__file__).read_bytes())
    dispatch=ROOT/'build/global-lag-1214/dispatch.json';native=json.loads(dispatch.read_bytes())['lives_native_foot']
    native_proof={}
    for digest in(PARENT,CANDIDATE):
        r=native[digest]['PRINCE PERSIA']['receipt'];qm=r['qm']
        assert r['passed']and r['ROM_SHA256']==digest and r['controller_only']and not r['script_RAM_writes']
        assert qm['name_matches_canonical_menu']and qm['stage_display_contract']['passed']and len(qm['stage_Main_costs'])==4
        native_proof[digest]=dict(receipt_SHA256=H(json.dumps(r,sort_keys=True,separators=(',',':')).encode()),
            confirm_to_lives_frames=qm['confirm_to_lives_frames'],lives_to_stage_frames=qm['lives_to_stage_frames'])
    assert native_proof[PARENT]['confirm_to_lives_frames']==324 and native_proof[CANDIDATE]['confirm_to_lives_frames']==203
    assert native_proof[PARENT]['lives_to_stage_frames']==native_proof[CANDIDATE]['lives_to_stage_frames']==141
    q=dict(passed=True,source_qualified=True,native_qualified=True,private_native_qualified=True,installed=False,
        status='SOURCE_QUALIFIED_ROOT_NATIVE_INTEGRATION_SEPARATE',source_only_finalizer=True,Mesen_invoked_here=False,ROM_files=0,
        parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,composer='tools/audit/compose_prince_byte_restore_1215.py',composer_SHA256=COMPOSER,
        gates=bound,sources=dict(sorted(sources.items())),
        gate_receipt_SHA256={key:bound[key]['evidence_SHA256']for key in GATES},
        external_gate_receipts=[dict(aggregate=str(validator_path.relative_to(ROOT)),namespace=validator_key,
            evidence_SHA256=bound[validator_key]['evidence_SHA256'],source_path=validator_name,source_SHA256=v['source_SHA256'])],
        cookie=parsed['cookie'].hex(),old_cookie=parent['cookie'].hex(),prefix=parsed['cookie'][:3].hex(),
        bytes=dict(capacity=48128,used=parsed['used'],spare=48128-parsed['used'],new_ROM_pages=0,new_WRAM_banks=0,
            helper_half_open=[0xc26a,0xc2ba],source_wrap=0xc2c0,last_state_input_half_open=[0xc300,0xc7f4],metadata_start=0xc800),
        source_CPU=dict(parent=9596898,candidate=6208214,saved=3388684),
        interrupts=dict(reached_cuts=isr['reached_cuts'],busy_NMI=isr['actual_NMI_executions'],hardware_masked_IRQ_checks=isr['hardware_masked_IRQ_checks'],minimum_SP=isr['minimum_SP']),
        behavior='Same four decoded runtime/metadata/state/pipe images. Three byte-group streams; then independent254B original-decoder remount/store+reread verification; original compressed state last. Full cookies last, existing retirement/warm/native/public behavior retained. Every old47carrier/cookie preimage bound; local inverse reconstructs exact parent from immutable decoded images and pinned original encoders.',
        lifetime='Temporary80B helper is inside original verified512B bootstrap; C2C0 source wrap avoids it. Last original state overwrites the helper after last use. Original actor code subsequently reuses C2B1 onward: each reached old instruction/operand is checked byteexact after all outputs finish; mutable actor variables are preserved by full initialized-state comparison.',
        faults='Six remount partial-copy/readback cases, six broader hardware/readback failures, all clean retries and actual Excite/Bub overwrite/return. Existing permanent RAM1A000 read-fault terminal unwind unchanged and explicitly not repaired.',
        IRQ_scope=isr['IRQ_scope'],
        coverage_limit='Normal initialized current producer and immutable authenticated source packet; no arbitrary corrupted tuple, old savestate, zero-loading-time or broad gameplay/1-1 guarantee. Root records actual native current/successor tests and installation separately.',
        scope='Same four decoded images and normal initialized current Prince producers only. Full cold constructor, complete remount+readback, failures/retries/foreign retirement, actual reached busyNMI/maskedIRQ and native initial menu/lives/HUD/fourMain controls. Source format changes only original47carriers and own16B cookie; all other image bytes literal. No arbitrary corruption/savestate, zero-loading-time or broader gameplay promise.',
        root_native=dict(aggregate=str(dispatch.relative_to(ROOT)),rows=native_proof,physical_frames_saved=121,
            visible_lives_hold_unchanged=141,Mesen_invoked_here=False,combined_qualification='Root binds separate b27 combined six-owner observations; not relabeled as single97ad.'))
    outer['Prince_byte_restore_final_1215']=q
    return outer,q


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--validator-receipt',required=True,type=Path);p.add_argument('--validator-key',required=True)
    p.add_argument('--check-only',action='store_true');a=p.parse_args()
    try:outer,q=review(a.output,a.validator_receipt,a.validator_key)
    except (AssertionError,KeyError,FileNotFoundError)as error:
        print('PRINCE_BYTE_FINAL_CHECK_FAILED',str(error),flush=True);raise
    if not a.check_only:(a.output/'receipt.json').write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('PRINCE_BYTE_RESTORE_FINAL_PASS',q['candidate_SHA256'],'gates',len(q['gates']),'sources',len(q['sources']),flush=True)


if __name__=='__main__':main()
