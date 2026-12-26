"""Retain bounded source experiments without changing the installed nightly."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
ROWS=(
    ('build/split-isr-1215/receipt.json','AEC2_lives_audio_phase_gates_1225',
     'lives-audio-phase-gates-1225.json','tools/audit/audit_lives_audio_phase_gates_1225.py',
     'Current source causal trace: old Task11 BEQ sees actual Zclear and falls into Task12, collapsing the intended intervening Main. No schedule executed or playback timing qualified; a correctly continued producer remains a source opportunity.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_periodic_public_final_1225_start10',
     'music-c108-public-start10-1225.json','tools/audit/observe_music_c108_cadence_1225.py',
     'Corrected serial Jay Load return:19 modeled NMIs,9515 exact reads and strict public/native/output/map/input/clock equality. Following Main and native/hardware gates remain open.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_periodic_public_final_1225_start11',
     'music-c108-public-start11-1225.json','tools/audit/observe_music_c108_cadence_1225.py',
     'Corrected serial Steve Load return:18 modeled NMIs,8720 exact reads and strict public/native/output/map/input/clock equality. Following Main and native/hardware gates remain open.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_foreign_callers_1225',
     'music-c108-foreign-callers-1225.json','tools/audit/qualify_music_c108_foreign_contexts_1225.py',
     'Four genuine serial BGM Main continuations pass for scores10/11 cold/warm against both controls. No Mode1 Game call appeared; two explicit gameplay availability gaps remain, with no manufactured state.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_paired_speed_layout_1225',
     'music-c108-paired-layout-1225.json','tools/audit/study_music_c108_pair_speed_layout_1225.py',
     'Separate unexecuted layout: paired copy, LOAD250/EXT464/helper119. Exact26-bank immutable output-low proof and scoped A14-reader/entry contracts; fresh runtime/reader/native gates remain open.'),
    ('build/split-isr-1215/receipt.json','AEC2_lives_exit_source_calls_1225',
     'lives-exit-source-costs-1225.json','tools/audit/profile_lives_exit_calls_1225.py',
     'Exact AEC2 six-actor source instruction-cycle profiles. Shared late audio setup/first tick and separate sustained FF/Hogan drawing costs; no native-phase measurement, ROM change or claimed saving.'),
    ('build/music-page-wait-1215/receipt.json','Music_continuous_pulse_layout_1225',
     'music-continuous-pulse-layout-1225.json','tools/audit/study_music_continuous_pulse_layout_1225.py',
     'Dormant pulse, finite gate logic and token rearm bounds only. Direct FarCall/loan layouts are too large; C108 is a separate funded alternative. No executed admitted interrupts.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_pulse_alternative_layout_1225',
     'music-c108-layout-1225.json','tools/audit/study_music_c108_pulse_alternative_1225.py',
     'Source-only alternative within the existing206-byte Jay/Steve child. Exact local preimage/inverse; mutually exclusive with the older private coroutine frontend. No new allocation or admitted runtime qualification.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_nonadmitted_public32_1225',
     'music-c108-nonadmitted-1225.json','tools/audit/qualify_music_c108_nonadmitted_1225.py',
     'All32 nonadmitted cold/warm comparisons match AEC2 and A-window controls. Forty loan writes, ten common preparation and first-token X lifetimes pass. No admitted NMI, native or delivery claim.'),
    ('build/split-isr-1215/receipt.json','Music_C108_current_reader_exclusion_1225',
     'music-c108-readers-1225.json','tools/audit/audit_c108_music_helper_readers_1225.py',
     'Fresh exact AEC2 C108 reader exclusion, including current private carriers and qualified decoder-retirement bindings. Static source/read domains only; admitted interrupt/native behavior remains separate.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_Awindow_outputs_positive_1225',
     'music-awindow-positive-1225.json','tools/audit/qualify_music_awindow_outputs_1225.py',
     'All32 cold/warm comparisons pass with exact final public state and declared mapper/source-read substitutions. NMI remains disabled. This prepares interruptible loading; it is not a standalone speed improvement.'),
    ('build/split-isr-1215/receipt.json','Music_wait_Rda94_funding_1221',
     'music-wait-rda94-funding-1225.json','tools/audit/audit_music_wait_rda94_funding_1221.py',
     'Logical reader and declared pointer cases pass. Current native/indirect/alternate/DMC ownership remains open; no new ROM lease or helper installation.'),
    ('build/split-isr-1215/receipt.json','Music_bank_staging_controller_1221',
     'music-bank-controller-1225.json','tools/audit/study_music_bank_controller_1221.py',
     'Rejected for speed. Exact two-bank outputs and bounded input in a component fixture; no integrated public, interrupt or native qualification.'),
    ('build/music-page-wait-1215/receipt.json','Music_wait_raw_mount_1221',
     'music-raw-wait-mount-1225.json','tools/audit/study_music_wait_raw_mount_1221.py',
     'Isolated raw mount, one real Start and focused faults; no complete public composer. At least82 additional code bytes required;64 page waits are not a wall-time improvement.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Jay_typed_postwrapper_tail_1221',
     'jay-typed-postwrapper-tail-1225.json','tools/audit/study_jay_typed_postwrapper_tail_1221.py',
     'Typed carry producer only. Both pending/skipped constructors and foreign callbacks pass; forced nested-NMI A/C map changes keep qualification held. No DMA/controller or cadence change.'))


def run(out):
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    before=installed.read_bytes();assert H(before)==PIN
    proofs={}
    for aggregate,key,name,source,scope in ROWS:
        outer=json.loads((ROOT/aggregate).read_bytes());q=outer[key]
        assert q['source_only']and not q['Mesen']and q['ROM_files']==0
        assert q['source_SHA256']==H((ROOT/source).read_bytes()),source
        data=(json.dumps(q,indent=2)+'\n').encode();target=ROOT/'docs/qa'/name
        if target.exists():assert target.read_bytes()==data,'Retained experiment changed'
        else:target.write_bytes(data)
        proofs[key]=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),source=source,
            source_SHA256=q['source_SHA256'],scope=scope)
    layout=ROOT/'docs/qa/music-awindow-layout-1225.json';q=json.loads(layout.read_bytes())
    assert q['layout_only']and q['hardware_NMI_enable_unchanged']and q['parent_SHA256']==PIN
    assert q['source_SHA256']==H((ROOT/'tools/audit/study_music_awindow_outputs_1225.py').read_bytes())
    proofs['Music_Awindow_output_layout_1225']=dict(path=layout.relative_to(ROOT).as_posix(),SHA256=H(layout.read_bytes()),
        scope='Output-window/ZP/scatter layout. Runtime32 comparison is separately retained; hardware NMI remains disabled. Admission/interrupt/native work is unqualified.')
    diagnostic=ROOT/'docs/qa/music-c108-start10-diagnostic-1225.json'
    if diagnostic.exists():
        d=json.loads(diagnostic.read_bytes())
        assert d['source_SHA256']=='bebcfddc79a43f15a4d481ab28fb13815fbf2690494892d459f552111744c6e2'
        assert len(d['normal_NMIs'])==19 and d['compressed_source_read_count']==9515
        assert not d['source_qualified']and not d['native_qualified']
        proofs['Music_C108_first_start10_diagnostic_1225']=dict(path=diagnostic.relative_to(ROOT).as_posix(),
            SHA256=H(diagnostic.read_bytes()),observer_source_SHA256=d['source_SHA256'],
            scope='Frozen first diagnostic:19 modeled periodic NMIs,9515 exact reads. Final mapped-reader snapshot has a known metadata defect; native timing and full public-final qualification are not claimed. Observer source retained in Git history.')
    native=ROOT/'build/music-c108-native-1225/receipt.json'
    if native.exists():
        n=json.loads(native.read_bytes())
        if n.get('diagnostic_completed'):
            assert n['candidate_SHA256']=='bc1c87a07acca526c37ffd1527a5681fa936700c3a7c4584ceb5d07d192546f9'
            assert n['source_SHA256']==H((ROOT/'tools/audit/probe_music_c108_native_1225.py').read_bytes())
            assert len(n['rows'])==4
            data=(json.dumps(n,indent=2)+'\n').encode();target=ROOT/'docs/qa/music-c108-native-diagnostic-1225.json'
            if target.exists():assert target.read_bytes()==data
            else:target.write_bytes(data)
            proofs['Music_C108_native_diagnostic_1225']=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),
                scope='Four real Mesen runs: exact menu/lives images; music-window input-free full frames17to0Jay/17to1Steve. Cold duration18to20frames. Private diagnostic only, residual/broader gates pending; no installed change.')
    result=dict(goal_complete=False,installed_unchanged=True,installed_SHA256=PIN,
        source_SHA256=H(Path(__file__).read_bytes()),proofs=proofs,
        current_direction='Both corrected source Load-return comparisons pass. First private Mesen diagnostic reduces17 input-free music frames to0Jay/1Steve with exact images, but adds2 elapsedframes. Faster3172 child is in source qualification; following Main, residual/fault/hardware/broad native gates remain open. Old Task11 lead branch defect identified; corrected schedule not executed.',
        pending=['Admitted periodic-NMI real Start, caller/stack/map/SMC/PPU source-read preservation, actual clocks/input and native pixel/audio/time qualification.',
                 'Public-loader code funding and full current Rogue-page indirect/alternate/DMC closure before any proposed lease.',
                 'Jay/Steve loader wall time, remaining character constructors and lives-screen exits.'],
        cleanup=dict(path='build/jay-fifo-source-milestone-1215/current.json',
            removed_generated_duplicate=True,bytes=25560,SHA256='c506b6bdfd004da306641032171f6ba366743580f5a94d0a9d688f3065e1ec3c',
            retained='docs/qa/lives-progress-1221.json',scope='Exact bytes compared before unlink; unique sources and evidence retained.'),
        usage=dict(stop_new_work_remaining_percent=22,stop_before_remaining_percent=20))
    data=(json.dumps(result,indent=2)+'\n').encode();(ROOT/'docs/qa/lives-followup-1225.json').write_bytes(data)
    p=out/'receipt.json';outer=json.loads(p.read_bytes());outer['Lives_followup_1225']=result
    temp=p.with_suffix('.tmp');temp.write_text(json.dumps(outer,separators=(',',':'))+'\n');temp.replace(p)
    note=ROOT/'docs/qa/continuation-current.json';history=json.loads(note.read_bytes())
    assert history['CURRENT_NIGHTLY']['sha256']==PIN
    history['current_revision_1225']=dict(path='docs/qa/lives-followup-1225.json',SHA256=H(data),
        installed_unchanged=PIN,goal_complete=False,
        current='Scalarbc privateMesen fourruns: exactimages, music input-freeframes17to0Jay/17to1Steve; elapsed18to20frames, notproduction. Corrected source Load-return/state/read comparisons bothpass; followingMain checks underway. Faster3172 paired layout/public32/reader passes peragent, periodic qualification underway. OldTask11 BEQ falls intoTask12 on actualZclear, losing desired extraNMI slot; correctedschedule notexecuted. InstalledAEC2 unchanged.')
    note.write_text(json.dumps(history,indent=2)+'\n')
    assert installed.read_bytes()==before
    print('LIVES_FOLLOWUP_SAVED',len(proofs),PIN,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
