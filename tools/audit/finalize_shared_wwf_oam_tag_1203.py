"""Consolidate the preserved WWF stages; no matrix, ROM or emulator runner.

One existing bounded aggregate is updated and optionally moved byte-exact to
the approved QA path. Historical stages keep their actual executed hashes.
"""
import argparse
import json
import os
from pathlib import Path

import check_shared_wwf_oam_tag_current_1203 as Q
import check_shared_wwf_audio_native_writers_1203 as Audio
import check_shared_wwf_normal_video_1203 as Video
import check_wwf_noise_counter_bound_1203 as Noise

ROOT=Q.ROOT
QA=ROOT/'docs/qa/shared-wwf-oam-tag-source-1203.json'
EXPECTED={
 Audio.__file__:'1fdd7c11ad7f848f14273cbbff44c43d3c5b4cf301cb41c13c881b7b099d09a7',
 Video.__file__:'305a9eac6ef27a2577e6ba5c8c1496c217f0067e9b46aa12c5d8a5c73c299e8e',
 Noise.__file__:'24170b20e0568539b30f624af63eff3960244fd80f5ba6c79bd2f1a9b0990b14'}


def make_receipt(raw):
    raw=bytes(raw);assert Q.H(raw)==Q.C.PARENT
    image=Q.C.compose(raw)
    q=json.loads(Q.OUTPUT.read_text())
    stages=q['filter_stages'];current=q['current_filter_stages']
    protocols=Q.historical_protocols()
    assert current['prepare']['result']['stage_protocols']==protocols
    assert Q.C.composition(raw)==current['prepare']['result']['composition']
    flat=Q.bindings()
    def bind_map(values):
        for name,digest in values.items():
            path=Path(name)
            if not path.is_absolute():path=ROOT/path
            assert path.is_file() and Q.H(path.read_bytes())==digest,('Source binding',name)
            key=path.resolve().relative_to(ROOT).as_posix()
            assert key not in flat or flat[key]==digest
            flat[key]=digest
    for path,digest in EXPECTED.items():bind_map({path:digest})
    bind_map({__file__:Q.H(Path(__file__).read_bytes())})
    for name,stage in stages.items():
        original=stage['executed_source_SHA256']
        assert original['tools/audit/check_shared_wwf_oam_tag_skip_1202.py'] in protocols
        bind_map({p:h for p,h in original.items() if p!='tools/audit/check_shared_wwf_oam_tag_skip_1202.py'})
    for stage in current.values():
        bind_map(stage['executed_source_SHA256'])
        assert stage['parent_SHA256']==Q.C.PARENT and stage['candidate_SHA256']==Q.C.CANDIDATE
    primitive=stages['primitives']['result']
    assert primitive['passed'] and primitive['paint_pairs']==262144
    assert primitive['rejected_epoch_all256_P_pairs']==65280
    names=Q.T.NAMES
    base_rows=[];isr=[]
    for name in names:
        suffix=name.replace(' ','_')
        row=stages['mains_'+suffix]['result']['row'];assert row['passed']
        assert len(row['samples'])==4;base_rows.append(row)
        part=stages['isr_'+suffix]['result']
        assert part['passed'] and part['qualification_complete']
        assert part['changed_cut_classes']==part['available_cut_classes']
        assert part['named_deferred_fields']==[] and part['blanket_masks']==0
        assert part['source_SHA256']==Q.H(Path(Q.ISR.__file__).read_bytes())
        isr.append(part)
    assert sum(r['vectors']['nmi'] for r in isr)==499
    assert sum(r['vectors']['irq'] for r in isr)==499
    public=stages['public']['result'];faults=stages['faults']['result']
    assert public['passed'] and public['all256_saved_P_pairs']==768
    assert public['vectors']=={'nmi':74,'irq':74}
    assert public['blanket_masks']==0 and public['named_deferred_fields']==[]
    assert faults['passed'] and faults['pairs']==128
    assert stages['controls']['result']['passed'] and stages['controls']['result']['Main_pairs']==12
    joint=current['mains_last']['result'];controls=current['controls']['result']
    assert joint['passed'] and joint['Main_pairs']==24
    assert {r['name'] for r in joint['rows']}==set(names)
    assert joint['current_entry_ABI']['passed'] and joint['current_entry_ABI']['pairs']==60
    assert controls['passed'] and controls['Main_pairs']==12
    assert controls['full_bytes_and_costs_identical_without_any_normalization']
    audio=current['native_audio_bridge']['result']
    assert audio['passed'] and audio['actual_reachable_opcode_heads']==1295
    assert audio['actual_writer_heads']==331 and audio['OAM_targets']==0
    assert audio['source_SHA256']['tools/audit/check_shared_wwf_audio_native_writers_1203.py']==EXPECTED[Audio.__file__]
    bind_map(audio['source_SHA256']);bind_map(audio['noise_counter_induction']['bindings'])
    reviewed=current['prepare']['result']
    bind_map(reviewed['recovered_fa6_ingress']['bindings'])
    bind_map(reviewed['writer_domains']['native_audio_sources']['source_SHA256'])
    # The reference-source writer census is supplemented by the actual-opcode
    # audio and video graphs. Neither is presented as a replacement for them.
    video=Video.qualify(raw,image)
    assert video['passed'] and video['reached_official_instruction_heads']==998
    assert video['writer_heads']==192 and video['OAM_RAM_targets']==0
    assert video['indirect_writers']==0
    q['normal_video_source']=video
    archive=q['imported_audio_static_store_domains']
    bind_map({archive['archive']:archive['archive_SHA256']})
    q.update(passed=True,source_qualified=True,source_CPU_only=True,Mesen=False,
        parent_SHA256=Q.C.PARENT,candidate_SHA256=Q.C.CANDIDATE,
        base_parent_SHA256=Q.Base.PARENT,base_candidate_SHA256=Q.Base.CANDIDATE,
        composer='tools/audit/compose_shared_wwf_oam_tag_current_1203.py',
        finalizer='tools/audit/finalize_shared_wwf_oam_tag_1203.py',
        source_SHA256=flat,source_bindings_count=len(flat),
        scope='Initialized admitted WWF rendering/audio and declared native command/index domains, with original non-overflow/non-nested stack contracts. Native cadence, occupied gameplay and stage clear remain Root acceptance gates.',
        qualification_counts=dict(base_primitives=327424,base_WWF_Main_pairs=24,
            base_control_Main_pairs=12,base_busy_NMI_IRQ_pairs=998,
            public_saved_P_AXY_callbacks=768,public_normal_NMI_IRQ_pairs=148,
            header_fault_callbacks=128,current_WWF_Main_pairs=24,current_control_Main_pairs=12,
            current_owning_entry_ABI_pairs=60),
        performance=dict(formula_cycles_saved='17*untagged - 2*tagged = 19*untagged - 128; all64slots remainvisited',
            measured_current_cycles_saved_per_Main={r['name']:sorted({s['saved'] for s in r['samples']}) for r in joint['rows']},
            four_control_costs_unchanged=True,all64_tagged_worst_extra_cycles=128,
            all64_untagged_max_saved_cycles=1088,invalid_epoch_return_saved_cycles=3),
        exact_state_contract=dict(native_0100_017A=True,live_stack=True,all_application_private_RAM=True,
            mapper_hardware_shadows=True,ordered_retained_IO_PPU_OAM=True,
            individually_deferred_fields=[],blanket_RAM_or_footer_masks=0,
            version_translation_only='Exact165B code and both exact16B selected-build trailers; header faults retained and cold2007reads paired to declared source bytes.'),
        helper_platform_changes=[],new_RAM_bytes=0,ROM_copies=0,captures=0,
        pending_native_acceptance=True)
    for name,digest in flat.items():assert Q.H((ROOT/name).read_bytes())==digest
    return q


def write_receipt(raw,promote=False):
    q=make_receipt(raw);payload=(json.dumps(q,indent=2,sort_keys=True)+'\n').encode()
    with Q.OUTPUT.open('wb')as f:f.write(payload);f.flush();os.fsync(f.fileno())
    assert Q.OUTPUT.read_bytes()==payload
    target=Q.OUTPUT
    if promote:
        assert not QA.exists(),'Never overwrite a promoted source proof'
        Q.OUTPUT.replace(QA);target=QA
        assert not Q.OUTPUT.exists() and QA.read_bytes()==payload
    return dict(passed=True,path=target.relative_to(ROOT).as_posix(),SHA256=Q.H(payload),
        parent_SHA256=Q.C.PARENT,candidate_SHA256=Q.C.CANDIDATE,
        source_bindings_count=len(q['source_SHA256']),bytes=len(payload),
        no_completed_CPU_matrix_rerun=True,finalizer_SHA256=Q.H(Path(__file__).read_bytes()))


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--promote',action='store_true');args=ap.parse_args()
    print('FINAL_WWF_SOURCE '+json.dumps(write_receipt(Q.T.ROM.read_bytes(),args.promote),separators=(',',':')),flush=True)


if __name__=='__main__':main()
