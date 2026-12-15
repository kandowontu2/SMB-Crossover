"""Compact final source/private-native binding for the frozen CF476B child.

Root owns native controls and installation. This records their existing
same-parent observations; it never invokes Mesen or changes Downloads.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json

import compose_cf_cold_batch_1215 as Change

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
D=lambda q:H(json.dumps(q,sort_keys=True,separators=(',',':')).encode())
FILES=('study_cf_cold_batch_1215.py','qualify_cf_cold_batch_1215.py',
    'qualify_cf_cold_batch_isr_1215.py','qualify_cf_cold_batch_transaction_1215.py',
    'compose_cf_cold_batch_1215.py','finalize_cf_cold_batch_1215.py')
NAMES=('BURNS','SMITH','IRON','BEANS')


def native_rows(parent,candidate):
    path=ROOT/'build/global-lag-1214/dispatch.json';globalq=json.loads(path.read_bytes())
    bucket=globalq['lives_native_foot'];rows=[]
    for name in NAMES:
        pair=[]
        for image in(parent,candidate):
            record=bucket[image][name];r=record['receipt'];q=r['qm'];execution=r['native_execution']
            assert r['passed']and r['ROM_SHA256']==execution['ROM_SHA256']==image
            assert not r['script_RAM_writes']and r['controller_only']
            assert q['name_matches_canonical_menu']and q['stage_display_contract']['passed']
            assert len(q['stage_Main_costs'])==4 and r['menu_foot_pixels']['bounds'][3]==199
            pair.append(dict(image_SHA256=image,confirm_to_lives_frames=q['confirm_to_lives_frames'],
                lives_to_stage_frames=q['lives_to_stage_frames'],receipt_SHA256=D(r),
                native_execution=execution,launch_context=r['launch_context'],
                foot_canonical_lives_HUD_first4Main_passed=True))
        assert pair[0]['confirm_to_lives_frames']==206 and pair[1]['confirm_to_lives_frames']==198
        assert pair[0]['lives_to_stage_frames']==pair[1]['lives_to_stage_frames']
        rows.append(dict(name=name,parent=pair[0],candidate=pair[1],confirm_to_lives_frames_saved=8))
    return dict(passed=True,aggregate='build/global-lag-1214/dispatch.json',
        namespace='lives_native_foot',fixture='Root same-parent --settled eight-visible-frame foot/canonical/transition controls',
        rows=rows,Mesen_invoked_here=False,
        scope='All four current CF identities only. Eight fewer confirm-to-lives physical frames, life-to-stage durations unchanged. Private candidate launch, no installed/nightly/public-download or full-stage traversal claim.')


def run(output):
    raw=Change.Prototype.T.ROM.read_bytes();assert H(raw)==Change.Prototype.PIN
    image=Change.compose(raw);parent,candidate=H(raw),H(image)
    assert Change.inverse(image)==raw and Change.compose(image)==image and Change.inverse(raw)==raw
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    positive=outer['CF_cold_batch_inline_prototype_1215'];leaves=outer['CF_cold_batch_qualification_1215']
    isr=outer['CF_cold_batch_ISR_1215'];transaction=outer['CF_cold_batch_transaction_1215'];recipe=outer['CF_cold_batch_recipe_1215']
    for q,name in((positive,FILES[0]),(leaves,FILES[1]),(isr,FILES[2]),(transaction,FILES[3]),(recipe,FILES[4])):
        assert q['source_SHA256']==H((ROOT/'tools/audit'/name).read_bytes()),('Frozen source',name)
        assert q['parent_SHA256']==parent and q['candidate_SHA256']==candidate
    assert positive['passed']and positive['saved_cycles']==214708
    assert positive['parent']['cycles']==4173559 and positive['candidate']['cycles']==3958851
    assert positive['whole115BF38_public_and_persistent_state_exact']
    assert leaves['leaf']['passed']and leaves['leaf']['cases']==6576
    assert leaves['kernel']['passed']and len(leaves['kernel']['rows'])==13 and leaves['kernel']['persistent_readback_faults']==9
    assert transaction['forms']['passed']and len(transaction['forms']['rows'])==4
    assert transaction['faults']['passed']and len(transaction['faults']['rows'])==5
    assert isr['passed']and len(isr['rows'])==4 and isr['failure']['passed']and len(isr['failure']['failure_heads'])==5
    assert recipe['passed']and recipe['exact_inverse_idempotence_and_disjoint_composition']
    assert all(q['prototype_source_SHA256']==H((ROOT/'tools/audit'/FILES[0]).read_bytes())for q in(leaves,isr,transaction,recipe))
    sources={name:H((ROOT/'tools/audit'/name).read_bytes())for name in FILES}
    observations=isr['rows']+[isr['failure']]
    native=native_rows(parent,candidate)
    q=dict(source_qualified=True,private_native_qualified=True,installed=False,public_tester_updated=False,
        status='SOURCE_AND_PRIVATE_NATIVE_QUALIFIED_NOT_INSTALLED',
        parent_SHA256=parent,candidate_SHA256=candidate,sources=sources,
        source_SHA256=H(Path(__file__).read_bytes()),composer='tools/audit/compose_cf_cold_batch_1215.py',
        composer_SHA256=sources[FILES[4]],composer_status_flag_remains_frozen=Change.SOURCE_QUALIFIED,
        qualification_authority='This SHA-bound final receipt; the pre-native composer metadata flag remains frozenFalse and has no runtime/transform effect.',
        changes=dict(physical_CHR=935,code_bytes=[440,476],owned_prefix=512,directory_state_init_literal=[0xa1e0,0xa200],
            old_prefix_SHA256=Change.OLD_SHA,new_prefix_SHA256=Change.NEW_SHA,
            raw_tail_SHA256=Change.TAIL_SHA,cookie=Change.COOKIE.hex(),
            no_PRG_compressed_data_art_or_cookie_changes=True,no_extra_storage_or_new_RAM=True),
        typed_GetByte_history_retirement=positive['program']['typed_GetByte_X_invariant'],
        source_CPU=dict(actual_entry=[115,0xbf38],cycles=[4173559,3958851],saved=214708,
            atomic_scope='Actual whole constructor, all stores/readbacks/1280FF restore/final header. Separate from physical-frame native observation.',
            PPUDATA_reads=29473,stores=23296,independent_readbacks=23296,
            raw_leaf_cases=6576,persistent_kernel_faults=9,kernel_cases=13,
            real_resident_faults_and_clean_retries=5,forms_and_retire_full_reloads=4,
            all_native_8WRAM_SMC_live_stack_hardware_PPU_maps_publicflags_exact=True),
        interrupts=dict(actual_initialized_owners=list(NAMES),cuts=sum(r['reached_cuts']for r in observations),
            busy_NMIs=sum(r['actual_NMI_executions']for r in observations),
            masked_IRQ_checks=sum(r['masked_IRQ_checks']for r in observations),
            minimum_SP=min(r['minimum_SP']for r in observations),
            scope='Actual I=1 cold wrapper: hardware IRQ masked; busy NMI at newGetByte/history/commit/failure/source-wrap heads. No unmasked-IRQ claim. No borrowed80..89 or1280B prefix access; incomingV/AXC variants preserve all persistent state/APU/hardware/timing.'),
        native=native,gate_receipt_SHA256={key:D(outer[key])for key in(
            'CF_cold_batch_inline_prototype_1215','CF_cold_batch_qualification_1215','CF_cold_batch_ISR_1215',
            'CF_cold_batch_transaction_1215','CF_cold_batch_recipe_1215')},
        inverse_contract='Pure strict old/new prefix+currentv7tail/cookie; no installed-parent reads. Prefix child undone before older CFarchive/art layers; disjoint descendants preserved.',
        scope='Current normal initialized four-CF cold/write/readback/retire/callback contract. No malformed tuples, old savestate, zero-loading, zero-lag or complete1-1 traversal claim.',
        ROM_files=0,Mesen_invoked_here=False)
    outer['CF_cold_batch_final_1215']=q
    assert Change.Prototype.T.ROM.read_bytes()==raw
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CF_BATCH_FINAL '+json.dumps({k:q[k]for k in('source_qualified','private_native_qualified','candidate_SHA256','installed')}),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();run(a.output)
