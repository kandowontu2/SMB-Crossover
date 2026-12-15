"""Bind the scoped fence result and retain the exact failed native records."""
from pathlib import Path
import argparse,json
import qualify_bgm_queue_fence_1214 as Q
import qualify_bgm_queue_fence_isr_1214 as ISR

UI,Fence=Q.UI,Q.Fence


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=outer['BGM_UI_queue_fence_1214'];v=outer['BGM_UI_queue_fence_ISR_1214']
    assert Fence.has_grant()
    assert q['composer_source_SHA256']==v['composer_source_SHA256']==UI.H(Path(Fence.__file__).read_bytes())
    assert q['source_SHA256']==UI.H(Path(Q.__file__).read_bytes()) and v['source_SHA256']==UI.H(Path(ISR.__file__).read_bytes())
    assert q['candidate_SHA256']==v['candidate_SHA256']and q['all75_passed']and set(q['rows'])==set(map(str,range(75)))
    assert all(r['passed']and r['no_dropped_details']and r['coupled_final_endpoint']['unrelated_persistent_native_state_exact']and r['coupled_final_endpoint']['both_normal_NMI_ordered_APU_MMC5_requests_exact']for r in q['rows'].values())
    assert v['passed']and len(v['rows'])==12 and v['clean_branch_exclusion']['passed']
    assert v['real_playback']['active_probe']['actual_owned_idle_heads']==16 and not v['real_playback']['active_probe']['resident_gate_edges']
    source=outer['BGM_mode8_picture_routes_1214'];assert source['residency_passed']and len(source['rows'])==75 and all(r['E_writes']==0 and r['actual_E_tags']==[255]for r in source['rows'].values())
    failed='18064d81658fe54ade5c9a9a84d2bcbb93e71c8bedb40c5b619c17c43789202e'
    root=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes());batch=root['BGM_navigation_batches_native'][failed]['0:11'];failures=[]
    for r in batch['results']:
        if not r['visible_render_enable_writes']:continue
        failures.append(dict(Hero=r['hero'],playing=r['playing'],direction=r['direction'],target=r['result_hero'],chrome_changed_frames=r['chrome_changed_frames'],
            flushes=[{key:f[key]for key in('target_hero','queue_offset','mask_enable_cycles','mask_enable_scanline','E','reload','queue')}for f in r['critical_flushes']]))
    assert len(failures)==5 and sorted(f['flushes'][0]['queue_offset']for f in failures)==[56,56,56,56,62]
    q['native_failure_preserved']=dict(ROM_SHA256=failed,range='0:11',native_execution=batch['native_execution'],failed_record_SHA256=UI.H(json.dumps(batch,sort_keys=True).encode()),failures=failures,
        reason='Unfenced deferred idle merged phase2 before phase1 was consumed. Queues56/62 caused actual mask enable at visible lines1/2. No blind queue-byte timing threshold is substituted for native counters.')
    q['resident_lifetime']=dict(passed=True,
        only_new_edge=[99,Fence.CALLER,127,Fence.START],
        dirty_producer='Delta STX02FB occurs only after its Picture returns. Picture unconditionally withdraws4015/5015/4011, selectsE127 before any graphics call; all75 typed stopped publisher routes perform zero E writes and return underE127.',
        dirty_survival='Only bit7 matters. Busy fence neither writes pending nor appends. Normal NMI consumes the existing packet; the next idle admits details and Delta LSR02FB clears bit7 only after admission.',
        imported_exclusion='Cached play/stop/LR queue paths clear bit7 before returning to Main. A Play may select imported E inside its producer, but no idle Main can run until that producer reaches the cached path. Back leavesMode8; fresh BuildPage setsFF Hero cache and calls firstQueue before anyMode8 input. Clean bit7 skips the sole E jump independently of E, exhaustively checked32768 cases and16 actual E110 idle heads.',
        input_producer='Native normal NMI consumes VRAM before OAMandReadJoypad, then clears the buffer before returning to Main. Busy NMI skips that sampler. CrossoverMenuInput derives fresh input as Saved & ~Buttons with no repeat generator; therefore repeated Main updates within the same sampled input reach idle, not a second fresh Dpad event.',
        other_modes='The changed A99 private Done continuation is reachable only through SoundTestInput from Mode8. The E leaf has no other new ingress and touches no imported E copy. AtomicE4F0 and newMode2E4E1 remain literal.')
    q['summary']=dict(rows=75,pre_NMI_held_and_released_idle_updates=75*32,actual_E127_admission_edges=75*33,after_consumption_details_bytes=31,
        maximum_hero_packet_bytes=max(r['hero_packet_bytes']for r in q['rows'].values()),clean_idle_calls=75*16,
        IRQ=sum(r['IRQ']for r in v['rows'].values()),busy_NMI=sum(r['NMI']for r in v['rows'].values()),minimum_ISR_SP=min(r['minimum_SP']for r in v['rows'].values()),
        clean_pending_flag_cases=v['clean_branch_exclusion']['cases'],genuine_imported_E110_idle_heads=16,
        full_final_PPU_palette_CHR_visible_OAM_all8_WRAM_maps_persistent_native_and_ordered_APU_exact=True)
    q['source_qualified']=v['source_qualified']=True
    q['qualification_scope']='Normal initialized Mode8 title producers, including multiple idle Main updates before NMI and real imported playback. Source qualification only; root owns native tap/held/nonzero-cue and integrated delivery gates.'
    outer['BGM_UI_delta_1214']['standalone_native_admission_failed']=True
    outer['BGM_UI_delta_1214']['required_composition']='QueueFence must follow Delta+Budget. Standalone Delta source timing assumed NMI between phases and was disproved by native18064; retained body/metadata/interrupt evidence is used only in the fenced composition.'
    q['finalizer_source_SHA256']=UI.H(Path(__file__).read_bytes())
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('FENCE_SOURCE_QUALIFIED '+json.dumps(dict(candidate=q['candidate_SHA256'],source=q['composer_source_SHA256'],summary=q['summary']),separators=(',',':')))


if __name__=='__main__':main()
