"""Read-only allowlisted numeric Parodius component receipt.

No score/sample/core bytes, source assembly, titles or opaque payload strings
are copied. This module never writes a file. Root may serialize numeric_receipt
to its own bounded output after the source aggregate is declared stable.
"""
from hashlib import sha256
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'build/parodius-compact-music-1212/receipt.json'


def numeric_receipt(path=SOURCE):
    path=Path(path);raw=path.read_bytes();q=json.loads(raw)
    assert q['passed']and not q['qualification_pending']and q['writer_stopped']
    if 'adapter_plan'in q:assert q['adapter_plan']['stable']
    component=q['component'];proof=q['qualification'];layout=q['layout']
    sizes={}
    for name in('all22','useful7'):
        src=q['sizes'][name]
        sizes[name]={key:int(src[key])for key in('exact_read_data_bytes','indirect_full_page_bytes',
            'direct_span_bytes','full_page_plus_direct_upper_bound','exact_code_bytes','instruction_heads')}
    paired=[]
    for key,row in sorted(q['paired_tracks'].items(),key=lambda item:int(item[0])):
        paired.append({name:int(row[name])for name in('request','original_and_compact_calls','play_calls','ordered_APU_stores',
            'source_peak_play_cycles','component_peak_play_cycles','minimum_SP')})
    result=dict(passed=True,source_only=True,ROM_files=0,Mesen=False,installed=False,
        raw_receipt_SHA256=sha256(raw).hexdigest(),current_input_SHA256=q['current_input_SHA256'],
        original_ROM_SHA256=q['original_ROM_SHA256'],core_SHA256=component['core_SHA256'],
        core_bytes=int(component['core_bytes']),score_table_bytes=int(component['all22_score_data_bytes']),
        core_plus_score_bytes=int(component['core_bytes'])+int(component['all22_score_data_bytes']),
        existing_DMC_bytes=int(q['storage']['existing_sample']['bytes']),additional_DMC_bytes=0,
        source_state_bytes=273,borrowed_ZP_bytes=19,private_history_window=[0x7400,0x7c00],
        conditional_stream_reclaim_bytes=int(q['storage']['stream_bytes']),
        current_authenticated_free_bytes=int(q['storage']['authenticated_existing_free_bytes']),
        conditional_storage_bytes=int(layout['conditional_reclaimed_total']),
        reserved_core_bytes=int(layout['core_reservation']),remaining_after_reserved_core_and_scores=int(layout['free_after_bytes']),
        core_bank=int(layout['core_bank']),core_CPU=[int(layout['core_PC']),int(layout['core_PC'])+int(component['core_bytes'])],
        requests=[int(v)for v in proof['source_request_domain']],
        paired_calls=int(proof['total_calls']),ordered_APU_stores=int(proof['total_ordered_APU_stores']),
        complete_source_state_plus_two_periods_each=True,
        all273_source_state_bytes_engine_AXYP_and_ordered_APU_exact=True,
        caller_AXYP_live_stack_all19_ZP_and_hardware_A_restore=True,
        hardware_writer_host_lifecycle_IRQ_NMI_DMA_native_not_qualified=True,
        footprint=sizes,track_numeric_results=paired,
        source_bindings={str(k):str(v)for k,v in q['bindings'].items()})
    if 'adapter_plan'in q:
        plan=q['adapter_plan']
        result['adapter_plan']=dict(stable=True,source_only=True,mounted=False,
            baseline_A102_assembled_bytes=int(plan['baseline']['A102_total_bytes']),
            lower_IRQ_bank=126,lower_IRQ_CPU=[0x8000,0x8044],E_mirror_bank=43,
            proposed_modes=[8,9],pending_source_and_native_gate_count=len(plan['required_gates']))
    return result


if __name__=='__main__':print(json.dumps(numeric_receipt(),separators=(',',':')))
