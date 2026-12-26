"""Retain bounded source experiments without changing the installed nightly."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
ROWS=(
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_3172_within_Load_input_1225_start10',
     'music-3172-input-start10-1225.json','tools/audit/qualify_music_3172_input_changes_1225.py',
     'Jay two genuine external-input schedules atpendingNMI edges, all16serialbits/nativeDC/DD andcompleteoriginalMain/pad0release exact. Only typed expected input change, no state repair.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_3172_within_Load_input_1225_start11',
     'music-3172-input-start11-1225.json','tools/audit/qualify_music_3172_input_changes_1225.py',
     'Steve two genuine external-input schedules, same precise native-produced input andsameMain continuation assertions. Fixed source timing model retains its stated limits.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_3172_header_read_refusal_retry_1225',
     'music-3172-header-retry-1225.json','tools/audit/qualify_music_3172_header_read_retry_1225.py',
     'Two one-shotDFF1/DFF2read faults refuse beforeprivatehead/PPU/RAMwrites. SubsequentcleanexplicitAPI requestonsameunrepairedmemory matchesAEC2 andcleanreference; no automaticMainretry or payloadchecksum claim.'),
    ('build/lives-music-composition-1225/receipt.json',None,
     'lives-music-composition-layout-1225.json','tools/audit/compose_lives_music_candidate_1225.py',
     'Private3172+BPL five-span compositionEB8C: exact two component inverses, byte-disjoint commutation, complete660B authored hook inverse and ten rejected alteredchildren. No temporal/native qualification or install.'),
    ('build/split-isr-1215/receipt.json','AEC2_card_music_title_route_1225',
     'card-music-bpl-title-1225.json','tools/audit/audit_card_music_title_route_1225.py',
     'Actual eight-bank current reset and22source NMIs reach title beforefork. Tasks11..14 retain publicstate under scopedtransport/dispatch roles; full physical pending-edge/DMA/raster remains separate.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_actual_option_histories_1225',
     'music-c108-option-histories-1225.json','tools/audit/qualify_music_c108_option_histories_1225.py',
     'Serial outlines/fullpower options controls bound atactualoriginalfinalpublisher; no interrupted child execution or broadened gate predicate.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_actual_pending_HUD_history_1225',
     'music-c108-pending-hud-history-1225.json','tools/audit/qualify_music_c108_pending_hud_history_1225.py',
     'Authentic completed-Main Pentarou pendingHUD8D/queue42 history retires through native title/select beforeJay/Steve gates; no pendingstate manufactured or clearedbytest.'),
    ('build/split-isr-1215/receipt.json','AEC2_card_music_busy_catchup_transport_1225',
     'card-music-bpl-busy-catchup-1225.json','tools/audit/audit_card_music_busy_transport_1225.py',
     'Sixteen source busy-NMI/catchup continuations for four actors retain typed Y/dispatch retirement. Conservative I-clear IRQ handler cut is separate from physical pending/raster reachability.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_actual_producer_histories_1225',
     'music-c108-producer-histories-1225.json','tools/audit/qualify_music_c108_producer_histories_1225.py',
     'Finite original-AEC2 initialized prior-owner/alternate/options histories stop at actual publisher. No interrupted candidate execution. PublicTerminateGame title fixture is not controller-earned GameOver.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_typed_admission_practical_histories_1225',
     'music-c108-practical-admission-1225.json','tools/audit/summarize_music_c108_admission_histories_1225.py',
     'Twenty-two finite normal-producer controls reach exact clean eligibility profile, including authentic pending HUD and oldRg25 retirement. Supports both candidate entries; not all histories or6aa midpublisher IRQ safety.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_prepub_nonadmitted_public32_1225',
     'music-c108-prepub-public32-1225.json','tools/audit/qualify_music_c108_prepub_public32_1225.py',
     'Separate6aa child:32 nonadmitted cold/warm source comparisons preserve complete public outputs, maps, registers and foreign carry routing. No admitted/runtime promotion.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_prepub_forced_NMI_heads_1225_start10',
     'music-c108-prepub-forced-start10-1225.json','tools/audit/diagnose_music_c108_prepub_nmi_heads_1225.py',
     'Jay:195 reached publisher instruction-head forced normalNMIs preserve live publisher state. Physical prefix edges deliberately ignored; forced-state test only, not reachability or native proof.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_prepub_forced_NMI_heads_1225_start11',
     'music-c108-prepub-forced-start11-1225.json','tools/audit/diagnose_music_c108_prepub_nmi_heads_1225.py',
     'Steve:195 reached publisher instruction-head forced normalNMIs preserve live publisher state. Physical prefix edges deliberately ignored; forced-state test only, not reachability or native proof.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_prepub_periodic_1225_start10',
     'music-c108-prepub-periodic-start10-1225.json','tools/audit/observe_music_c108_prepub_periodic_1225.py',
     'Jay:20 modeled normalNMIs,9515 exact source reads, strict complete Load-return state. One final-window NMI at waiting loop; instruction-boundary/fixedDMA model, not hardware phase proof.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_prepub_periodic_1225_start11',
     'music-c108-prepub-periodic-start11-1225.json','tools/audit/observe_music_c108_prepub_periodic_1225.py',
     'Steve:19 modeled normalNMIs,8720 exact source reads, strict complete Load-return state. One final-window NMI at waiting loop; instruction-boundary/fixedDMA model, not hardware phase proof.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_prepub_wait_reader_exclusion_1225',
     'music-c108-prepub-readers-1225.json','tools/audit/audit_c108_prepub_wait_readers_1225.py',
     'Fresh exact6aa helper/read-domain exclusion and all five current C108 publishers bound. No neighboring allocation or native qualification.'),
    ('build/split-isr-1215/receipt.json','AEC2_card_music_dispatch_transport_1225',
     'card-music-dispatch-transport-1225.json','tools/audit/audit_card_music_dispatch_transport_1225.py',
     'Mario actualCPU Task11/12 transport: Y killed8301,0009 consumed onlyownTask12JMP thenoverwritten8A14; oneNMIearlier audioonset exact. Narrowordinarypath, no globalmask/ISR/nativeclaim.'),
    ('build/split-isr-1215/receipt.json','AEC2_card_music_BPL_expanded_routes_1225',
     'card-music-bpl-expanded-routes-1225.json','tools/audit/check_card_music_bpl_expanded_routes_1225.py',
     'Scrooge/Kirby/Octopus ordinarysource routes validateownY/pointerliveness, stage-task state andoneNMIearlier exactinit/firsttick packets. No4..7mapping/access; native/title/catchup/phase stillseparate.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_final_wait_causal_1225',
     'music-c108-final-wait-causal-1225.json','tools/audit/inspect_music_c108_final_wait_1225.py',
     'Frozen scalarSteve source tail trace: hardwareoff publisher crossesedge; first2002 discardsflag;29,665CPUcycle wait is96.84percent of measuredtail. Modelphase, not nativeframe/subcycle proof.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_final_wait_layout_1225',
     'music-c108-final-wait-layout-1225.json','tools/audit/study_music_c108_final_wait_layout_1225.py',
     'Held205-byte fast-only design preservingpublisherA but clearingcurrentstatus stilllosestheedge. Layout only, noexecution.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_prepub_wait_layout_1225',
     'music-c108-prepub-layout-1225.json','tools/audit/study_music_c108_prepub_wait_layout_1225.py',
     'Separate206-byte prepublisher design: relocatednegativePulse/positiveFetch signfunding, genuineNMI beforepublisher, freshNMIwait andstackZP/returnA/carryrouting. Reader/public/publisherinterrupt gates pending; noexecution atlayoutstage.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_paired_speed_foreign_callers_1225',
     'music-c108-paired-foreign-1225.json','tools/audit/qualify_music_c108_pair_speed_foreign_1225.py',
     'Fast3172 four realMode8 cold/warm completeMain comparisons pass againstAEC2/AW. Detachedobserver tag/window corrections retained; naturalMode1 coverage not manufactured.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_paired_speed_caller_continuation_1225_start10',
     'music-c108-paired-caller-start10-1225.json','tools/audit/qualify_music_c108_pair_speed_continuation_1225.py',
     'FastJay originalpendingMain andgenuinepad0release state andorderedIO matchAEC2/AW, sameCPU/stack; only typed ownConfirm relation atLoadboundary.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_paired_speed_caller_continuation_1225_start11',
     'music-c108-paired-caller-start11-1225.json','tools/audit/qualify_music_c108_pair_speed_continuation_1225.py',
     'FastSteve originalpendingMain andgenuinepad0release state andorderedIO matchAEC2/AW, sameCPU/stack; only typed ownConfirm relation atLoadboundary.'),
    ('build/music-page-wait-1215/receipt.json','Music_current_public_caller_inventory_1225',
     'music-current-public-callers-1225.json','tools/audit/audit_music_public_caller_inventory_1225.py',
     'Authored Game wrapper isMode0/menu2 beforemodeincrement; Browser isMode0/menu8. Two literalPRG14 descriptors/twoLoadJSRs bound; computedtransport/arbitraryforeignstate closure remainsopen.'),
    ('build/split-isr-1215/receipt.json','AEC2_card_music_BPL_route_comparison_1225',
     'card-music-bpl-route-blocker-1225.json','tools/audit/check_card_music_bpl_routes_1225.py',
     'FirstMario Task11 stops on Y18to01 exact-return mismatch; otherobservablesmatch withintentionalqueue/capturewrites. No laterTask12/otheractorqualification. FourmodeledWRAMbanks, notall8.'),
    ('build/split-isr-1215/receipt.json','AEC2_card_music_Y_first_use_1225',
     'card-music-y-first-use-1225.json','tools/audit/audit_card_music_y_liveness_1225.py',
     'OriginalMario sameCPU route provesYtransportonlyuntil8301LDY7; actualIRQhasnoYinput. Noaccess/mapWRAM4..7 inobservedinterval. Narrowordinarypathproof, noglobalYmask or8bankcontentsclaim.'),
    ('build/split-isr-1215/receipt.json','AEC2_card_music_BPL_plan_1225',
     'card-music-bpl-plan-1225.json','tools/audit/study_card_music_bpl_1225.py',
     'Unexecuted corrected Task11 BPL plan.49152 untouched public music-leaf cases prove Nclear including titleA0;32-byte code and existingpointerbyte exact inverse, native/2J/ANN inputdomains bound. Schedule/public ABI/audio timing remain separate.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_paired_speed_public32_1225',
     'music-c108-paired-public32-1225.json','tools/audit/qualify_music_c108_pair_speed_1225.py',
     'Faster3172 candidate:32 complete nonadmitted comparisons pass,26 exact8192-byte outputs and zero-low entries, revised loans/Loaded restoration and coherent helper exit verified. Warm unchanged;1549..5163cycle gains against scalarbc.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_paired_speed_reader_exclusion_1225',
     'music-c108-paired-readers-1225.json','tools/audit/audit_c108_pair_speed_readers_1225.py',
     'Fresh119-byte helper/static reader exclusion on exact3172 child, existing206-byte grant only. Actual current code/private reader domains rebound; no native/production qualification.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_paired_speed_periodic_start10',
     'music-c108-paired-start10-1225.json','tools/audit/observe_music_c108_pair_speed_periodic_1225.py',
     'Faster3172 serialJay Load-return comparison passes with19 modeled NMIs and9515 exact source reads, unchanged frozen protection and strict public-final state.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_paired_speed_periodic_start11',
     'music-c108-paired-start11-1225.json','tools/audit/observe_music_c108_pair_speed_periodic_1225.py',
     'Faster3172 serialSteve Load-return comparison passes with18 modeled NMIs and8720 exact source reads, unchanged frozen protection and strict public-final state.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_caller_continuation_1225_start10',
     'music-c108-caller-start10-1225.json','tools/audit/qualify_music_c108_caller_continuation_1225.py',
     'Scalarbc: typed internal Confirm return-PC relation, original pendingMain and genuine pad0release match AEC2/AW completely, including1901 orderedwrites. No following-PC projection, state repair or whole-route hardware timing claim.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_caller_continuation_1225_start11',
     'music-c108-caller-start11-1225.json','tools/audit/qualify_music_c108_caller_continuation_1225.py',
     'Scalarbc: typed internal Confirm return-PC relation, original pendingMain and genuine pad0release match AEC2/AW completely, including1899 orderedwrites. No following-PC projection, state repair or whole-route hardware timing claim.'),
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

STATIC_ROWS=(
    ('build/music-page-wait-1215/receipt.json','Music_Hogan_current_identity_and_latch_1225',
     'card-music-bpl-wwf-identity-1225.json','tools/audit/audit_hogan_music_identity_1225.py',
     'Exact source/compiled wrestlerorder andtheme table bindHoganactor5→theme1. BFAA nonzero tempo predicate; BFA8=8*(rawtheme+1)afterInitTrack. Corrects earlieractor0/theme6assumption withoutchangingoldproof.'),
    ('build/split-isr-1215/receipt.json','AEC2_card_music_carry_contract_1225',
     'card-music-bpl-carry-contract-1225.json','tools/audit/audit_card_music_carry_contract_1225.py',
     'NonzeroMode music leaf overwrites incomingC; Mode0 preservesC. Normal/catchup foreground andISR workingcarry first-use kills bound. Broader publicP equality is not claimed and no status mask is introduced.'),
    ('build/music-page-wait-1215/receipt.json','Music_Hogan_continuous_clock_ownership_1225',
     'card-music-bpl-wwf-clock-initial-1225.json','tools/audit/audit_hogan_music_clock_1225.py',
     'Current continuous-driver code/operands/source ownership. Original actor0/theme6 assumption is wrong forHogan(actor5); retain frozen audit and use separately corrected identity proof before native state acceptance.'),
    ('build/split-isr-1215/receipt.json','AEC2_card_music_5FFF_ownership_1225',
     'card-music-bpl-mailbox-ownership-1225.json','tools/audit/audit_card_music_family_commit_1225.py',
     'All eight native raw-control rows attributed to currentPRG63 audioACK/MainINC/Main-end. Hardware INC old-value dummy write retained; py65 omission explicit. No unknown write ignored.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_original_publisher_entry_flags_1225',
     'music-c108-publisher-entry-flags-1225.json','tools/audit/audit_music_c108_publisher_entry_flags_1225.py',
     'Actual non84/85 typed mapper CFG: effective mapping and returnA do not depend on incoming carry/overflow. Static source only; no interrupt independence claim.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_C108_prepub_original_flag_binding_1225',
     'music-c108-prepub-flag-binding-1225.json','tools/audit/guard_music_c108_prepub_forced_heads_1225.py',
     'Binds unchanged initial forced-head evidence to separately reviewed actual original-publisher input/flag contract. Original record retained literally.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_publisher_producer_invariants_1225',
     'music-c108-publisher-producers-1225.json','tools/audit/audit_music_c108_publisher_producer_invariants_1225.py',
     'Current normal-producer facts and84/85 carry contract bound. Full domination of lateHUD cleanup and arbitrary old-owner histories remains open.'),
    ('build/music-page-wait-1215/receipt.json','Music_C108_normal_NMI_conditional_ownership_1225',
     'music-c108-nmi-ownership-1225.json','tools/audit/audit_music_c108_normal_nmi_ownership_1225.py',
     'Current normal-NMI conditional routes and transport bound. Pending73ED cancellation occurs before Mode guards; no blanket unchanged5130/CHR claim. Stale historical gate attribution corrected.'))


def run(out):
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    before=installed.read_bytes();assert H(before)==PIN
    proofs={}
    for aggregate,key,name,source,scope in ROWS:
        outer=json.loads((ROOT/aggregate).read_bytes());q=outer[key]if key else outer
        assert q['source_only']and not q['Mesen']and q['ROM_files']==0
        assert q['source_SHA256']==H((ROOT/source).read_bytes()),source
        data=(json.dumps(q,indent=2)+'\n').encode();target=ROOT/'docs/qa'/name
        if target.exists():assert target.read_bytes()==data,'Retained experiment changed'
        else:target.write_bytes(data)
        proofs[key or 'Lives_music_joined_layout_1225']=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),source=source,
            source_SHA256=q['source_SHA256'],scope=scope)
    for aggregate,key,name,source,scope in STATIC_ROWS:
        q=json.loads((ROOT/aggregate).read_bytes())[key]
        assert not q.get('Mesen',False)and q.get('ROM_files',0)==0
        assert q['source_SHA256']==H((ROOT/source).read_bytes()),source
        data=(json.dumps(q,indent=2)+'\n').encode();target=ROOT/'docs/qa'/name
        if target.exists():assert target.read_bytes()==data,'Retained static audit changed'
        else:target.write_bytes(data)
        proofs[key]=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),source=source,
            source_SHA256=q['source_SHA256'],scope=scope)
    current=json.loads((ROOT/'build/menu-nmi-copy-publish-1215/receipt.json').read_bytes())
    for stage in('start10','start11'):
        key='Music_C108_prepub_caller_continuation_1225_'+stage
        if key not in current or not current[key].get('passed'):continue
        q=current[key];source='tools/audit/qualify_music_c108_prepub_continuation_1225.py'
        assert q['source_SHA256']==H((ROOT/source).read_bytes())and q['source_only']and not q['Mesen']and q['ROM_files']==0
        data=(json.dumps(q,indent=2)+'\n').encode();target=ROOT/'docs/qa'/('music-c108-prepub-caller-'+stage+'-1225.json')
        if target.exists():assert target.read_bytes()==data
        else:target.write_bytes(data)
        proofs[key]=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),source=source,
            source_SHA256=q['source_SHA256'],scope='Same original pendingMain CPU/stack and pad0release compare strictly against both controls. Phase metadata retires at Load return under frozen0d3 handoff; not a whole-route hardware scheduler claim.')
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
    for native_path,retained_name,proof_key,child,scope in (
        ('build/music-c108-native-1225/receipt.json','music-c108-native-diagnostic-1225.json','Music_C108_native_diagnostic_1225',
         'bc1c87a07acca526c37ffd1527a5681fa936700c3a7c4584ceb5d07d192546f9',
         'Scalar privateMesen: exact images; music input-free fullframes17to0Jay/17to1Steve. Cold duration18to20frames; broader gates pending.'),
        ('build/music-c108-fast-native-1225/receipt.json','music-c108-paired-native-diagnostic-1225.json','Music_C108_paired_native_diagnostic_1225',
         '3172d1925fa36f9b1dc5e19d8251914f01daafbc7a4ddd1c015a7c42dc6836b7',
         'Paired privateMesen: both music input-free fullframes17to0, exactimages/renderedreads0. Elapsed18to20Jay/18to19Steve; timingvariants/broader gates pending. The harness initial-writer history refers to the earlier scalar attempt, not a failed fast run.')):
      native=ROOT/native_path
      if native.exists():
        n=json.loads(native.read_bytes())
        if n.get('diagnostic_completed'):
            assert n['candidate_SHA256']==child
            assert n['source_SHA256']==H((ROOT/'tools/audit/probe_music_c108_native_1225.py').read_bytes())
            assert len(n['rows'])==4
            data=(json.dumps(n,indent=2)+'\n').encode();target=ROOT/'docs/qa'/retained_name
            if target.exists():assert target.read_bytes()==data
            else:target.write_bytes(data)
            proofs[proof_key]=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),scope=scope+' No installed change.')
    timing=ROOT/'build/music-c108-timing-native-1225/receipt.json'
    if timing.exists():
        t=json.loads(timing.read_bytes())
        if t.get('timing_variants_completed'):
            assert len(t['rows'])==16 and len(t['timing_trials'])==4
            assert t['adapter_source_SHA256']==H((ROOT/'tools/audit/probe_music_c108_timing_1225.py').read_bytes())
            assert all(r['qm']['music_probe']['input_free_full_frames']==0 for r in t['rows']if r['kind']=='private')
            data=(json.dumps(t,indent=2)+'\n').encode();target=ROOT/'docs/qa/music-c108-paired-timing-1225.json'
            if target.exists():assert target.read_bytes()==data
            else:target.write_bytes(data)
            proofs['Music_C108_paired_native_timing_1225']=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),
                scope='SixteenMesen runs at1/2/7/15extra idleframes beforeStart: exactpairedimages, zero music input-freefullframes bothactors. No universalphase/otherconstructor/nightlyclaim.')
    initial_bpl=ROOT/'docs/qa/card-music-bpl-native-initial-1225.json'
    if not initial_bpl.exists():
        source=ROOT/'build/card-music-bpl-native-1225/receipt.json'
        if source.exists():
            b=json.loads(source.read_bytes())
            if b.get('failure'):
                assert b['source_SHA256']==H((ROOT/'tools/audit/probe_card_music_bpl_native_1225.py').read_bytes())
                initial_bpl.write_text(json.dumps(b,indent=2)+'\n')
    if initial_bpl.exists():
        proofs['Card_music_BPL_initial_native_blocker_1225']=dict(path=initial_bpl.relative_to(ROOT).as_posix(),
            SHA256=H(initial_bpl.read_bytes()),scope='FirstfourMesen runs: Mario/Scrooge images andstageentry unchanged, Scrooge earlystageinput-free1to0. RelativeNMI audio-window check stopsatoneextra5FFF0 controlwrite; observerincludesfollowingMain, owner/contextunderreview. No audiopromotion.')
    bpl_path=ROOT/'build/card-music-bpl-native-1225/receipt.json'
    if bpl_path.exists():
        b=json.loads(bpl_path.read_bytes())
        if b.get('diagnostic_completed'):
            assert b['source_SHA256']==H((ROOT/'tools/audit/probe_card_music_bpl_native_1225.py').read_bytes())
            assert len(b['rows'])==8 and b['previous_attempts']and initial_bpl.exists()
            data=(json.dumps(b,indent=2)+'\n').encode();target=ROOT/'docs/qa/card-music-bpl-native-1225.json'
            if target.exists():assert target.read_bytes()==data
            else:target.write_bytes(data)
            proofs['Card_music_BPL_native_diagnostic_1225']=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),
                scope='EightMesen runs: exact images/stageentry, exact first-two actual-NMI audio packets. Scrooge/Kirby/Octopus earlystage input-free1to0,Mario0to0. All rawMain/controltraffic retained withPC/physical/in_NMI. Initial observer blocker preserved; title/catchup/ISR/broader gates open.')
    prepub=ROOT/'build/music-c108-prepub-native-1225/receipt.json'
    if prepub.exists():
        n=json.loads(prepub.read_bytes())
        if n.get('diagnostic_completed')and len(n['rows'])==20 and len(n['timing_trials'])==5:
            assert n['source_SHA256']==H((ROOT/'tools/audit/probe_music_c108_prepub_native_1225.py').read_bytes())
            assert n['candidate_SHA256']=='6aa38b43e3d6f4b0ab0a14ee8f5a3636d306a1ed37664dda0ddd5f0907514a67'
            data=(json.dumps(n,separators=(',',':'))+'\n').encode();target=ROOT/'docs/qa/music-c108-prepub-native-1225.json'
            if target.exists():assert target.read_bytes()==data
            else:target.write_bytes(data)
            proofs['Music_C108_prepub_native_diagnostic_1225']=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),
                scope='TwentyMesen runs at0/1/2/7/15idleframes: exact paired images, zero music input-free fullframes. Same20Jay/19Steve elapsedframes as simpler3172. No measured wall-time benefit; hold6aa private. Initial pre-Mesen adapter setup failure retained.')
    roster=ROOT/'build/card-music-bpl-roster-1225/receipt.json'
    if roster.exists():
        n=json.loads(roster.read_bytes())
        if n.get('failure'):
            assert n['source_SHA256']==H((ROOT/'tools/audit/probe_card_music_bpl_roster_1225.py').read_bytes())
            data=(json.dumps(n,separators=(',',':'))+'\n').encode();target=ROOT/'docs/qa/card-music-bpl-roster-initial-1225.json'
            if target.exists():assert target.read_bytes()==data
            else:target.write_bytes(data)
            proofs['Card_music_BPL_broader_native_blocker_1225']=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),
                scope='Four addedactors plusPrince pass paired images/audio/stage timing. Hogan images/stage timing exact but request-relative packet stops at three additionalPRG29APUwrites. No production acceptance; precise independentdriver owner under investigation.')
    wwf_target=ROOT/'docs/qa/card-music-bpl-wwf-initial-1225.json'
    if not wwf_target.exists():
        source=ROOT/'build/card-music-bpl-wwf-native-1225/receipt.json'
        if source.exists():
            n=json.loads(source.read_bytes())
            if n.get('diagnostic_completed'):
                assert len(n['rows'])==2 and n['source_SHA256']==H((ROOT/'tools/audit/probe_card_music_bpl_wwf_native_1225.py').read_bytes())
                wwf_target.write_text(json.dumps(n,separators=(',',':'))+'\n')
    if wwf_target.exists():
        proofs['Card_music_BPL_WWF_same_NMI_initial_1225']=dict(path=wwf_target.relative_to(ROOT).as_posix(),SHA256=H(wwf_target.read_bytes()),
            scope='TwoMesen runs alignsameTask11frame719: exact four genuineNMI packets includingpreviouslyuncapturedframe720. Images/stageframe exact. Driverstate/no-restart runtimebinding stillpending; no blanket waiver ofinitialblocker.')
    wwf_failed=ROOT/'docs/qa/card-music-bpl-wwf-state-initial-1225.json'
    if not wwf_failed.exists():
        source=ROOT/'build/card-music-bpl-wwf-native-1225/receipt.json'
        if source.exists():
            n=json.loads(source.read_bytes())
            if n.get('failure'):
                assert n['source_SHA256']==H((ROOT/'tools/audit/probe_card_music_bpl_wwf_native_1225.py').read_bytes())
                wwf_failed.write_text(json.dumps(n,separators=(',',':'))+'\n')
    if wwf_failed.exists():
        proofs['Card_music_BPL_WWF_state_initial_blocker_1225']=dict(path=wwf_failed.relative_to(ROOT).as_posix(),SHA256=H(wwf_failed.read_bytes()),
            scope='First runtime state check wrongly expected actor0/theme6. Baseline observed actor5/rawtheme1/active channels144 andstopped before rowappend; failuretext retains cue snapshot. No data repair or acceptance; corrected identity binding required.')
    wwf=ROOT/'build/card-music-bpl-wwf-native-1225/receipt.json'
    if wwf.exists():
        n=json.loads(wwf.read_bytes())
        if n.get('diagnostic_completed')and n.get('corrected_identity_source_binding'):
            assert n['source_SHA256']==H((ROOT/'tools/audit/probe_card_music_bpl_wwf_native_1225.py').read_bytes())and len(n['rows'])==2
            data=(json.dumps(n,separators=(',',':'))+'\n').encode();target=ROOT/'docs/qa/card-music-bpl-wwf-state-1225.json'
            if target.exists():assert target.read_bytes()==data
            else:target.write_bytes(data)
            proofs['Card_music_BPL_WWF_state_1225']=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),
                scope='Corrected nativepair: equalcompleteinitialchannel/latch state andtickcount, actualsame-theme1cues/activechannels, noInitTrackafterTask11, exact4sameNMIpackets/images/stageframe. Oldfailedassumption preserved.')
    followup_failed=ROOT/'docs/qa/lives-music-followup-initial-1225.json'
    if not followup_failed.exists():
        source=ROOT/'build/lives-music-native-followup-1225/receipt.json'
        if source.exists():
            n=json.loads(source.read_bytes())
            if n.get('failure'):
                assert n['source_SHA256']==H((ROOT/'tools/audit/qualify_lives_music_native_followup_1225.py').read_bytes())
                followup_failed.write_text(json.dumps(n,separators=(',',':'))+'\n')
    if followup_failed.exists():
        proofs['Lives_music_joined_followup_initial_blocker_1225']=dict(path=followup_failed.relative_to(ROOT).as_posix(),SHA256=H(followup_failed.read_bytes()),
            scope='Joined/privatepairs pass4splashimages,coldtitle,Mario3naturallives/GameOver,andWWFstate/audio. Legacy37soundfixturefailsopeningmenuonAEC2beforecandidateattempt. Use currenttitle-aware576-navigationfixture; no new-ROMaudio defect inferred.')
    joined_source=json.loads((ROOT/'build/split-isr-1215/receipt.json').read_bytes()).get('EB8C_joined_Start_lives_routes_1225')
    if joined_source and joined_source.get('passed'):
        source='tools/audit/qualify_joined_lives_music_routes_1225.py'
        assert joined_source['source_SHA256']==H((ROOT/source).read_bytes())
        data=(json.dumps(joined_source,separators=(',',':'))+'\n').encode();target=ROOT/'docs/qa/lives-music-joined-source-1225.json'
        if target.exists():assert target.read_bytes()==data
        else:target.write_bytes(data)
        proofs['EB8C_joined_Start_lives_routes_1225']=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),source=source,
            source_SHA256=joined_source['source_SHA256'],scope='Four actual8-bank routes throughLoad/pendingMain/release/Idle/Task11/12/setup pass. JayE110lead exactwriter/literal+shiftedaudio readers closed; Steve noEdelta. Extra19foreground PPUDATAreads are SPLIT19mount, not NMIcount. Historyretained; no whole-routephysicaltiming claim.')
    for file,name,key,script,scope in(
        ('build/lives-music-joined-native-1225/receipt.json','lives-music-joined-native-1225.json','Lives_music_joined_native_1225',
         'probe_lives_music_joined_1225.py','FortyMesenruns/20pairedcases:12actors plusJay/Steve5Starttimings. Exactimages andcuepackets; Jay/Steve music17→0input-freefullframes, remainingconstructor121. No fullgoalcompletion.'),
        ('build/lives-music-native-followup-1225/receipt.json','lives-music-native-followup-1225.json','Lives_music_native_followup_1225',
         'qualify_lives_music_native_followup_1225.py','Eightnativecontrols: stablepairedsplash/title5/427, Mario3naturallives/GameOver, WWFentry/no-restart/sameNMIpackets,576heldBGMnavigationeachwithzero6flickercounters. Oldfixture/setupfailuresretained.')):
        src=ROOT/file
        if not src.exists():continue
        n=json.loads(src.read_bytes())
        ready=(n.get('passed')if key=='Lives_music_native_followup_1225'else len(n.get('rows',[]))==40 and len(n.get('completed',[]))==20 and not n.get('failure'))
        if not ready:continue
        assert n['source_SHA256']==H((ROOT/'tools/audit'/script).read_bytes())
        data=(json.dumps(n,separators=(',',':'))+'\n').encode();target=ROOT/'docs/qa'/name
        if target.exists():assert target.read_bytes()==data
        else:target.write_bytes(data)
        proofs[key]=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),scope=scope)
    result=dict(goal_complete=False,installed_unchanged=True,installed_SHA256=PIN,
        source_SHA256=H(Path(__file__).read_bytes()),proofs=proofs,
        current_direction='Hold6aa: sourcecaller checks and20native timing runs pass but noelapsed benefit over simpler3172. Prioritize3172 production gates with22finite clean-history controls. BPLordinaryfouractors,16busycatchup sourcecases andbroadernativecontrols pass untilHogan distinctmusic packet; exactcurrentPRG29owner investigation required. No installation.',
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
        current='6aa sourcecaller and20native timing runs pass but noelapsed benefit; holdprivate andprefer simpler3172.22finite cleanhistory controls pass. BPLfourordinary/16busycatchup sourcecases pass; nativeMini/Samus/Bill/Bass/Prince controls pass, Hogan packet comparison stops on3PRG29APUwrites despiteexactimages/stageframe. Owner underreview. Actorconstructors still block. InstalledAEC2 unchanged.')
    note.write_text(json.dumps(history,indent=2)+'\n')
    assert installed.read_bytes()==before
    print('LIVES_FOLLOWUP_SAVED',len(proofs),PIN,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
