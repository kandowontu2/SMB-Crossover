"""Seal the isolated codec/data/Chip-space component, not a mounted driver.

Retains original CPU rows and their source provenance. No CPU matrix replay,
ROM output, installation, audio hook or RAM allocation.
"""
import ctypes
import json
import os
from pathlib import Path

import check_shared_music_long_match_1204 as Q
import check_shared_music_long_match_streams_1204 as Streams
import check_shared_music_long_match_ingress_1204 as Ingress


def merge(bindings, incoming):
    for name,digest in incoming.items():
        path=Path(name);path=path if path.is_absolute()else Q.ROOT/path
        assert Q.H(path.read_bytes())==digest,('Current binding',name)
        key=path.relative_to(Q.ROOT).as_posix()if path.is_relative_to(Q.ROOT)else str(path)
        assert key not in bindings or bindings[key]==digest,('Binding conflict',key)
        bindings[key]=digest


def finalize():
    raw=Ingress.parent();image=Q.C.compose(raw)
    assert Q.H(raw)==Q.C.PARENT and Q.H(image)==Q.C.CANDIDATE
    before=Q.OUT.read_bytes();q=json.loads(before)
    assert q['parent_SHA256']==Q.C.PARENT and q['candidate_SHA256']==Q.C.CANDIDATE
    assert Q.H(Path(Q.__file__).read_bytes())==Streams.CORE_SHA
    a=q['stages']['prepare'];b=q['stages']['abi']
    assert a['passed']and b['passed']and a['all66_decoded_streams_exact']
    assert b['primitive_pairs']==67620 and b['all221_reached_macros_every_raw_byte_fourP']==3728
    assert b['unmasked_AXYP_SP_exact']and b['all_other_application_native_SMC_history_bytes_exact']
    rows={int(k):v for k,v in q['stages']['streams'].items()if k.isdecimal()}
    assert set(rows)==set(range(66))and all(v['passed']for v in rows.values())
    assert sum(v['decoded_bytes']for v in rows.values())==1046729
    assert all(v['exact_all_actual_CPU_output_bytes']and v['exact_final_history2048']
        and v['exact_per_byte_source_bank_read_and_5115_ledger']for v in rows.values())
    assert all(v['observed_retired_read_before_write']==0 for v in rows.values())
    assert q['cursor_protocol_supplement']['CPU_protocol_assertions_unchanged']
    assert q['stage_provenance']['original_streams']['completed_ids']==[9,32,37,39]
    assert len(q['cursor_protocol_supplement']['completed_ids'])==62
    # Each actual raw output has equal N/Z/V/D/I. Carry is retained verbatim,
    # then killed by the registered caller's literal CMP (not a P mask).
    for identity,row in rows.items():
        for flags in row['raw_return_P_pairs']:
            old,new=(int(v,16)for v in flags.split('/'))
            assert(old^new)&~1==0,(identity,'Unexpected raw output flag',flags)
    ingress=Ingress.qualify(raw,image)
    q['stages']['ingress']=ingress
    bindings={};merge(bindings,q['bindings']);merge(bindings,ingress['bindings'])
    paths=[Path(__file__),Path(Streams.__file__),Path(Q.C.Current.__file__)]
    import py65.devices.mpu6502 as Mpu
    paths.append(Path(Mpu.__file__))
    for path in paths:merge(bindings,{str(path.resolve()):Q.H(path.read_bytes())})
    for provenance in q['stage_provenance'].values():
        if isinstance(provenance,dict)and'bindings'in provenance:merge(bindings,provenance['bindings'])
    uses=Q.C.Encoder.V1.Current.Data.Storage.proposal()['records']
    cost_rows=[]
    for identity,row in sorted(rows.items()):
        cost_rows.append(dict(id=identity,uses=uses[identity]['uses'],
            decoded_bytes=row['decoded_bytes'],old_Byte_cycles=row['old_total_Byte_cycles'],
            new_Byte_cycles=row['new_total_Byte_cycles'],Byte_cycles_saved=row['total_Byte_cycles_saved'],
            decoder_only_frames=row['decoder_only_semantic_frames'],
            decoder_only_mean_saved=row['decoder_only_mean_cycles_saved'],
            decoder_only_worst_frame_regression=row['decoder_only_worst_frame_regression']))
    q.update(passed=True,qualification_scope='Isolated atomic field0 decoder/data and dormant Chip-space source component',
        source_CPU_only=True,Mesen=False,ROM_files=0,Chip_driver_mounted=False,
        atomic_codec_and_data_component_qualified=True,runtime_mount_qualified=False,
        decoder_runtime_qualified=False,whole_Tick_IRQ_NMI_qualified=False,
        current_nightly_changed=False,bindings=dict(sorted(bindings.items())),
        parent_execution_origin=dict(parent_SHA256=Q.C.PARENT,
            original_capacity_parent_SHA256=Q.C.EVIDENCE_PARENT,
            exact_C6_FF_Rogue_inverse_used=True,newer_Sonic_parent_not_relabelled=True,
            current_input_recovered_C6_SHA256=Q.H(raw)),
        completed_CPU_protocol=dict(primitive_pairs=67620,macro_raw_byte_pairs=3728,
            complete_streams=66,decoded_bytes=1046729,raw_return_VDI_NZ_exact=True,
            raw_carry_pairs_retained=True,global_P_masks=[],
            typed_copy_first_byte_comparison='Old lengths capped34 vsnew legal length; expected Remaining and compressed cursor are independently specified structural outputs. Every other primitive register/application byte is literal.',
            longer_copy_execution='Every output byte ofall66 actual streams is executed bythe actual6502, including overlapping copies and ring/bank wraps.'),
        decoder_only_timing=dict(total_Byte_cycles_saved=sum(r['Byte_cycles_saved']for r in cost_rows),
            worst_frame_regression=max(r['decoder_only_worst_frame_regression']for r in cost_rows),
            records_with_total_regression=[r for r in cost_rows if r['Byte_cycles_saved']<0],records=cost_rows,
            scope='ActualByte execution for allcomplete streams; semanticframe grouping expands unchanged macros and excludes their equal rawByte costs. Excludes worker control-flow relocation/page-crossing overhead, initial/terminal song transitions, fullTick/NMI/APU/nativecadence. A lower aggregate isnot an individualNMI peak guarantee.'),
        retained_ABI=dict(E9_store=True,CBA4_RawByte_tail_literal=True,CBC4_KbFamily_entry_and_tail_literal=True,
            uncompressed_macro_each_byte_fourP_exact=True,all221_transitively_reached_macros_exact=True,
            retired248_excluded_by_source_graph=True,new_RAM_allocated=0),
        outstanding=['Registered fullTick/APU and actualcaller continuation/transition comparison throughreflowed worker paths.',
            'Changed-cut IRQ/NMI preservation and future-reader lifetime for newlyretired stack cells; unitcall observations donotconstitutethis theorem.',
            'Explicit disjointcurrent-Sonic parent bridge beforeanycurrentnative mounting.',
            'Root-controlled native timing/quality verification beforecodec installation; Chipdriver/host/mixer integration remainsseparate.'],
        sealer=dict(input_receipt_SHA256=Q.H(before),CPU_cases_replayed=0,
            executed_core_SHA256=Streams.CORE_SHA,executed_stream_supplement_SHA256=Q.H(Path(Streams.__file__).read_bytes())))
    Q.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    return dict(passed=True,component_only=True,parent=Q.C.PARENT,candidate=Q.C.CANDIDATE,
        receipt_SHA256=Q.H(Q.OUT.read_bytes()),bytes=Q.OUT.stat().st_size,
        bindings=len(bindings),CPU_primitive_pairs=67620,macro_pairs=3728,streams=66,
        mount_qualified=False)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    print('MUSIC_LONG_MATCH_COMPONENT '+json.dumps(finalize(),separators=(',',':')),flush=True)
