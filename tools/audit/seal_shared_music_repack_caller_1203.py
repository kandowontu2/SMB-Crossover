"""Metadata-only caller/provenance supplement to frozen896-frame timing.

Does not replay, change or relabel any measured frame. Two exact retained
source proofs supply unchanged CPU/model/inverse dependency hashes; their
CPU observations are not inherited as repack behavior tests.
"""
from hashlib import sha256
from pathlib import Path
import ctypes
import json
import os
import sys

import check_shared_music_repack_timing_1203 as Timing
import check_shared_expanded_audio_return_1203 as Caller
import compose_shared_metroid_mask_selector_v2_1203 as Rogue

ROOT=Timing.ROOT
OUT=ROOT/'build/music-repack-caller-source-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()
TIMING=ROOT/'docs/qa/music-storage-repack-timing-1203.json'
TIMING_SHA='e621b7e366f68b77cb63583522f0d29ef998bd4b28402a5589532983ee245aab'
SAMPLER_SHA='69de9bfd35451698cccdd0f0615099d7b3f9a117b7662abe6892cb9f62cc3cb6'
INVERSE_SHA='ca48d3c3f3dc95793460654d7da6491eba10e5c28811128b14a682c966bbbed3'
PRIOR=(('shared-ff-frame-cache-source-1203.json','3daac40e30e0242a262cc79164fe3b49d961acbdea18933400058eabf2b4d0c7'),
    ('metroid-mask-selector-source-1203.json','2093fbe48190a2d6ad00da7faa21246eefae26d2be4a39ba840971f1144af24b'))


def key(path):
    p=Path(path);return(p if p.is_absolute()else ROOT/p).resolve().as_posix()


def seal():
    assert not OUT.exists()
    assert H(TIMING.read_bytes())==TIMING_SHA
    data=json.loads(TIMING.read_text())
    assert data['passed']and data['paired_frames']==896 and data['complete_required_record_set']
    assert not data['runtime_mount_qualified']and data['records']==[12,13,32,33,34,35,36]
    assert H(Path(Timing.__file__).read_bytes())==SAMPLER_SHA
    assert H(Path(Rogue.__file__).read_bytes())==INVERSE_SHA
    assert data['input_origin']==dict(installed_SHA256=Rogue.CANDIDATE,inverse_source_SHA256=INVERSE_SHA,
        recovered4163=True,recovered_parent_SHA256=Rogue.PARENT)
    installed=Timing.C.S.C.Begin.ROM.read_bytes();assert H(installed)==Rogue.CANDIDATE
    raw=Rogue.inverse(installed);assert H(raw)==Timing.C.PARENT
    image=Timing.C.compose(raw);assert H(image)==Timing.C.CANDIDATE==data['candidate_SHA256']
    caller=Caller.qualify(raw,image)
    assert caller['passed']
    provenance={};proofs=[]
    for name,digest in PRIOR:
        path=ROOT/'docs/qa'/name;assert H(path.read_bytes())==digest
        old=json.loads(path.read_text());assert old['passed']
        proofs.append(dict(path=path.relative_to(ROOT).as_posix(),SHA256=digest))
        for p,h in old['bindings'].items():
            p=key(p);assert p not in provenance or provenance[p]==h,(p,'Historical provider conflict')
            provenance[p]=h
    flat={};origin={}
    def add(values,role):
        for p,h in values.items():
            p=key(p);assert Path(p).is_file()and H(Path(p).read_bytes())==h,('Current source binding',p)
            assert p not in flat or flat[p]==h,(p,'Conflicting source binding')
            flat[p]=h;origin[p]=role
    add(data['bindings'],'Frozen actualtiming/content binding')
    add(caller['bindings'],'New static nativecaller proof')
    model_paths=(
        'tools/audit/check_mike_draw_return_1130.py','tools/audit/verify_native_relocation.py',
        'tools/audit/arthur_cache_host_controls_v1.py','tools/audit/check_tmnt_render_oa.py',
        'tools/audit/check_ff_stdout_controller_source_1110.py','tools/audit/check_hogan_current_bounded_v1.py',
        'tools/audit/profile_current_cpu_pages_1130.py','tools/audit/audit_bub_menu_frontend_1102_v1.py',
        'tools/audit/link_pit_rygar_sophia_audit_cpu.py','tools/audit/check_shared_callback_joint_1130.py',
        'tools/audit/check_shared_empty_sfx_mix_1202.py','tools/audit/scan_roster_strict_main_1130.py',
        'tools/audit/profile_sonic_empty_cpu_1110.py','tools/audit/profile_ff_empty_cpu_v2_1110.py')
    complement={}
    for p in model_paths:
        full=key(p);assert full in provenance,(p,'No retained exact model provider')
        complement[full]=provenance[full]
    for m in tuple(sys.modules.values()):
        file=getattr(m,'__file__',None)
        if not file:continue
        path=Path(file).resolve()
        if path.suffix!='.py'or not path.is_file():continue
        full=path.as_posix()
        if(full in provenance and(path.is_relative_to(ROOT)or'py65'in path.parts)):
            complement[full]=provenance[full]
    assert any('/py65/devices/mpu6502.py'in p for p in complement)
    add(complement,'Unchanged exact executed-model provider from retained source proof; no old CPUcase reused')
    add({Path(Rogue.__file__).resolve().as_posix():INVERSE_SHA},'Actual timing input inverse; missing explicit binding added')
    add({TIMING.relative_to(ROOT).as_posix():TIMING_SHA},'Immutable full896frame original result')
    for p in proofs:add({p['path']:p['SHA256']},'Exact prior provider-hash inventory only')
    path=Path(__file__).resolve();add({path.as_posix():H(path.read_bytes())},'This metadata sealer')
    differences={};summary=[]
    for identity in data['records']:
        row=data['stages'][str(identity)]
        assert row['passed']and row['frames']==128 and row['actual_caller_FE9171_full_unmasked_AXYP_SP_each_frame_exact']
        assert row['ordered_APU_each_frame_exact']and row['backend_images_each_frame_exact']
        pairs=row['raw_backend_return_P_pairs'];assert sum(pairs.values())==128
        assert set(pairs)<={'32/32','33/33','33/32'},(identity,'Unexpected flagdifference')
        if pairs.get('33/32'):differences[str(identity)]=pairs['33/32']
        summary.append(dict(record=identity,name=row['name'],role=row['source_area_role'],mean_cycles_saved=row['mean_cycles_saved'],
            old_peak=row['old_hardware_cycles_peak'],new_peak=row['new_hardware_cycles_peak'],worst_frame_regression=row['worst_frame_regression']))
    assert differences=={'32':1,'34':2}
    result=dict(passed=True,source_CPU_only=True,Mesen=False,ROM_files=0,output_files=1,
        parent_SHA256=Timing.C.PARENT,candidate_SHA256=Timing.C.CANDIDATE,
        runtime_mount_qualified=False,metadata_only=True,CPU_frames_replayed=0,
        immutable_timing=dict(path=TIMING.relative_to(ROOT).as_posix(),SHA256=TIMING_SHA,paired_frames=896,
            records=data['records'],frames_per_record=128,sampler_SHA256=SAMPLER_SHA),
        actual_caller_proof=caller,raw_carry_difference_counts=differences,
        exact_unmasked_caller_join_at_FE9171=True,
        raw_A_clarification='Frozen sampler comparesactualcallerA afterLDASelected, notrawTickA. Source bytes showAoverwrittenbeforeuse. RawAidentity/SMCidentity/entireRAMidentity areNOTinferred.',
        live_outputs='X/Y andV/D/I survive thetwo realjoininstructions, so exactjoinedAXYP requires themunchanged. C/N/Z overwritten byactualLDASelected/CMP9 beforeconditional. RawPhistogram independently retains only3carrydifferences.',
        SMC_limit='Canonical timingfixture maywrite returnA0179. Actual nativeTickleg isnear/tail, and standardSFC writes0179beforeitsownreturnread. No globaldead0179 waiver or fullstateequalityclaim; mountedhostNMI/ISR remainsrequired.',
        current_input=dict(installed_SHA256=H(installed),in_memory_recovered_parent_SHA256=H(raw),inverse_source_SHA256=INVERSE_SHA),
        CPU_model_complement=dict(provider_proofs=proofs,explicit_model_paths=list(model_paths),
            exact_current_provider_bindings=len(complement),old_CPU_results_reused=False,
            DECabs='Frozenpy65 CE table3 cycles remainsuntouched; actualsampler adds3 perobservedCE toreportedcycles only. Six actualcallerprefixcycles areincludedoneachside inimmutabletiming.'),
        measured_prefix_costs=summary,
        retained_exclusions=dict(scope=data['scope'],outstanding=data['outstanding'],
            Meta_timing=data['records32_36_Meta_shared_data'],
            no_full_NMI_fullsong_native_waveform_IRQ_or_mount_claim=True),
        bindings=flat,binding_roles=origin,source_SHA256=H(path.read_bytes()))
    assert H(TIMING.read_bytes())==TIMING_SHA
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    return dict(passed=True,SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,bindings=len(flat),
        metadata_only=True,CPU_frames_replayed=0,raw_carry_difference_counts=differences)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    print(json.dumps(seal(),separators=(',',':')),flush=True)
