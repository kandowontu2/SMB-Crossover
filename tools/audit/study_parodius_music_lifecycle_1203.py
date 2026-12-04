"""Source-only Parodius phase/lifecycle draft, importing frozen448B core.

The owner tag, A-helper bank and E-mirror bank are fixture symbols only.  No
value, RAM byte, PRG range, entry edit or public callback is allocated here.
Only phase guards/status and stable A-map wrappers are executable fixtures;
the transition/hook table explicitly lists remaining implementation gates.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import study_music_ordered_adapter_1203 as Core

ROOT=Core.ROOT
H=lambda data:sha256(data).hexdigest()
CORE_SHA='84e204cfa6742ebbd1c115e0ac2551f17a281583f2b9fd66d3ea865f14b34071'
CORE_DOC=ROOT/'docs/qa/parodius-ordered-adapter-component-1203.json'
CORE_DOC_SHA='8fb6d9e9aa50dc49f8fcce0f46e57370a208bb3ff29e4fb17892dcb0b597d346'
OUT=ROOT/'build/music-ordered-adapter-source-1203/receipt.json'

STATUS='''
.segment "OM23_PHASE"
OM23ScopedStatus:
php
pha
txa
pha
tya
pha
lda SelectedCharacter
cmp #18
beq OM23CheckVariant
jmp OM23OldStatus
OM23CheckVariant:
lda VvVariant
 bne OM23CheckVariantUpper
jmp OM23OldStatus
OM23CheckVariantUpper:
cmp #4
bcc OM23CheckOwner
jmp OM23OldStatus
OM23CheckOwner:
lda XgAudioCharacter
cmp #OM23FixtureOwnerTag
beq OM23CheckPhase
jmp OM23OldStatus
OM23CheckPhase:
lda XgAudioStatus
bpl OM23StatusOnly
tsx
lda $0107,x
cmp #$9d
bne OM23StatusOnly
lda $0108,x
cmp #$74
bne OM23StatusOnly
lda $0109,x
cmp #$a5
bne OM23StatusOnly
jsr OM23StableTick
lda XgAudioStatus
and #$7f
sta XgAudioStatus
tsx
lda GuestMixMask
and #8
ora GuestNativeEnable
sta $0103,x
OM23StatusOnly:
tsx
lda $0103,x
and #$10
beq OM23DmcOff
lda $4015
and #$10
bne OM23DmcBusy
lda GuestNativeEnable
and #15
sta GuestNativeEnable
lda GuestCombinedEnable
and #15
sta GuestCombinedEnable
OM23DmcOff:
lda $0103,x
and #15
jmp OM23StatusResult
OM23DmcBusy:
lda $0103,x
ora #$10
OM23StatusResult:
sta $0103,x
pla
tay
pla
tax
pla
plp
ora #0
rts
OM23OldStatus:
pla
tay
pla
tax
pla
plp
OM23LegacyStatus:
pha
lda BassDmcActive
beq OM23LegacyOff
lda $4015
and #$10
beq OM23LegacyEnded
pla
ora #$10
rts
OM23LegacyEnded:
jsr $9a10
nop
nop
nop
nop
nop
OM23LegacyOff:
pla
and #15
rts
'''

WRAPPERS='''
.segment "OM23_MAP_WRAPPERS"
OM23StableStart:
lda CurrentBank
pha
jsr OM23Start
pla
sta CurrentBank
sta $5115
rts
OM23StableTick:
lda CurrentBank
pha
jsr OM23Tick
pla
sta CurrentBank
sta $5115
rts
'''

CLASSIFIER='''
.segment "OM23_TRANSITION"
OM23ClassifyTransition:
lda SelectedCharacter
cmp #18
bne OM23TransitionLegacy
lda VvVariant
beq OM23TransitionLegacy
cmp #4
bcs OM23TransitionLegacy
lda OperMode
cmp #1
bne OM23TransitionLegacy
lda EventMusicQueue
bne OM23TransitionLegacy
lda AreaMusicQueue
cmp #1
beq OM23TransitionAcquire
cmp #0
bne OM23TransitionLegacy
lda XgAudioCharacter
cmp #OM23FixtureOwnerTag
bne OM23TransitionLegacy
lda GamePauseStatus
and #1
bne OM23TransitionPause
lda XgAudioEvent
bne OM23TransitionResume
lda #2
rts
OM23TransitionAcquire:
lda #1
rts
OM23TransitionPause:
lda #3
rts
OM23TransitionResume:
lda #4
rts
OM23TransitionLegacy:
lda #0
rts
'''


def off(bank,pc):return 16+bank*8192+(pc&8191)


def naked_dispatch(label,target,bank):
    # Target/bank are symbolic fixture placements, not source lease grants.
    return f'''{label}:
sta $016a
lda #<{target}
sta $016c
lda #>{target}
sta $016d
lda #{bank}
jmp $015a
'''


def program(bundle):
    assert H(Path(Core.__file__).read_bytes())==CORE_SHA
    core=Core.program(bundle);syms=dict(core['external_symbols'])
    for name in ('SelectedCharacter','VvVariant','XgAudioCharacter','XgAudioStatus',
                 'XgAudioEvent','OperMode','EventMusicQueue','AreaMusicQueue',
                 'GamePauseStatus','BassDmcActive'):
        syms[name]=int(bundle['syms'][name]['val'],0)
    syms.update(OM23FixtureOwnerTag=0xf0,OM23FixtureHelperBank=0xab,
                OM23StableTick=0xf817,OM23Tick=0xf641+0,OM23Start=0xf641+0)
    # Stable wrapper callees are replaced with actual core symbols below;
    # this first assembly only sizes the isolated A helper/dispatch code.
    prefix='\n'.join(f'{k}=${v:04x}'for k,v in syms.items())+'\n'
    source=prefix+STATUS+CLASSIFIER+'\n.segment "OM23_DISPATCHES"\n'
    source+=naked_dispatch('OM23FixtureStatusDispatch','OM23ScopedStatus','OM23FixtureHelperBank')
    source+=naked_dispatch('OM23FixturePreDispatch','$a500','OM23FixtureHelperBank')
    layout={'OM23_PHASE':(0xa800,320),'OM23_TRANSITION':(0xaa00,128),
            'OM23_DISPATCHES':(0xab00,64)}
    p=Core.assemble(source,layout)
    # Reassemble the frozen algorithm at its proposed persistent E position.
    # This is a bare bank recipe only; no current bank is selected or edited.
    old=core['source']
    dac='cpy #$11\nbne OM23NotDac\nsta OM23SavedDac\nOM23NotDac:\n'
    old=old.replace('cpy #$12\nbne OM23EmitSpecial',dac+'cpy #$12\nbne OM23EmitSpecial')
    assert 'OM23SavedDac' in old
    saved_dac=int(bundle['syms']['XgMusicApu']['val'],0)+1
    old=f'OM23SavedDac=${saved_dac:04x}\n'+old
    code_start=0xf641
    e_layout={};cursor=code_start
    for name in ('OM23_PLAYER','OM23_BACKEND','OM23_WRITER'):
        size=len(core['images'][name])+(7 if name=='OM23_WRITER'else 0)
        e_layout[name]=(cursor,size);cursor+=size
    e_layout['OM23_MAP_WRAPPERS']=(cursor,30)
    for i,name in enumerate(('OM23IntroBanks','OM23IntroLo','OM23IntroHi',
                             'OM23LoopBanks','OM23LoopLo','OM23LoopHi')):
        old=old.replace(f'{name}=${core["external_symbols"][name]:04x}',f'{name}=${cursor+30+3*i:04x}')
    e=Core.assemble(old+WRAPPERS,e_layout)
    assert len(e['images']['OM23_MAP_WRAPPERS'])==30
    e_end=cursor+30
    loop_start=e_end+18;loop_end=loop_start+1496
    assert loop_end==0xfe10 and loop_end<=0xfe11
    return dict(A=p,E=e,E_end=e_end,loop_start=loop_start,unoptimized_loop_end=loop_end,
                fixture_owner_tag=0xf0,fixture_symbols=syms)


def qualify(raw):
    assert H(raw)==Core.PARENT
    assert H(CORE_DOC.read_bytes())==CORE_DOC_SHA
    baseline=json.loads(CORE_DOC.read_bytes());assert baseline['passed']
    bundle=Core.Readers.C.Study.T.W.Symbols.bundle();p=program(bundle)
    # Actual current bytes, not source labels from an unadopted S2 experiment.
    vg=bytes.fromhex('ad0260c912d00dadea5fd008a9fa8d15514c00a04cfe99')
    assert raw[off(38,0xdfe8):off(38,0xdfe8)+23]==vg
    status=bytes.fromhex('48ad0b7cf013ad15402910f0046809106020109aeaeaeaeaea68290f60')
    assert raw[off(127,0xed0a):off(127,0xed0a)+29]==status
    phase=raw[off(29,0xa520):off(29,0xa589)]
    assert phase[0x52:0x55]==bytes.fromhex('200aed') # A572; return word A574.
    assert phase[0x3e:0x52]==bytes.fromhex('adde724ddf728de072adde728ddf7229080de572')
    assert phase[0x55:0x63]==bytes.fromhex('cde672f0068de6728d154020b5aa')
    payload=ROOT/'audio/bass/water-shield.dmc';dmc=payload.read_bytes()
    assert len(dmc)==3281 and H(dmc)=='cbf0342504483d0bd6129095a506aa3ba58326952b37faf95f083d75ebc1fd75'
    assert raw[off(127,0xf140):off(127,0xfe11)]==dmc
    a=p['A'];e=p['E'];st=a['images']['OM23_PHASE']
    lo=a['symbols']['OM23LegacyStatus']-a['symbols']['OM23ScopedStatus']
    assert st[lo:]==status,'Foreign status body is byte-identical at new PC'
    a_sizes={k:len(v)for k,v in a['images'].items()};e_sizes={k:len(v)for k,v in e['images'].items()}
    paths=[Path(__file__),Path(Core.__file__),CORE_DOC,ROOT/'src/guest_audio.s',
        ROOT/'src/gradius_audio.s',ROOT/'src/bass_audio.s',ROOT/'src/cv3_dmc_complete.s',
        ROOT/'src/cv3_dmc_completion.inc',ROOT/'src/cv3_dmc_owner.inc',
        ROOT/'src/sound_test.s',ROOT/'src/expanded_audio.s',ROOT/'src/reset.s',
        ROOT/'tools/prepare_smb2_roster_audio_v1.py',ROOT/'tools/smb2_roster_audio_plan_v1.py',payload]
    return dict(passed=True,source_plan_only=True,host_integration_qualified=False,
        actual_parent_SHA256=H(raw),new_RAM_or_bank_allocations=0,fixture_tag_not_reserved=True,
        frozen_core_receipt_SHA256=CORE_DOC_SHA,
        A_helpers={k:dict(bytes=len(v),SHA256=H(v),data=v.hex())for k,v in a['images'].items()},
        E_recipe={k:dict(bytes=len(v),PC=e['symbols'].get('OM23StableStart')if k=='OM23_MAP_WRAPPERS'else e['instructions'][next(i for i,r in enumerate(e['instructions'])if r['segment']==k)]['pc'],SHA256=H(v),data=v.hex())for k,v in e['images'].items()},
        helper_source=a['source'],E_source=e['source'],
        budget=dict(A_helper_bytes=a_sizes,proposed_E_code_bytes=sum(e_sizes.values()),
            source_samples=1281,pointer_tables=18,Pentarou_loop1496_end=p['unoptimized_loop_end'],
            current_source_sample_domain_end=0xfe11,unoptimized_E_spare=1,
            optimized_Pentarou_loop1471_would_leave=26,
            A_acquire_release_pause_resume_and_reset_wrapper_bodies_not_yet_assembled=True),
        seam=dict(actual_native9D_JSR=0xa572,actual_return_word=0xa574,
            before=['GuestSharedSFX update','GuestMixMask','GuestMixChanged','GuestMixPreviousMask'],
            after=['CombinedEnable compare/write','GuestExpansionFlush','NativeNoiseMask','NativeFlush/MixedChannels'],
            proposed_retarget='ED0A entire29B public status body ->18B SFC to typed A-helper; preserve byte-identical29B fallback.',
            phase_guard='Selected18, VvVariant1..3, initialized symbolic owner tag, pending signbit, canonical SFC savedA9D +retA574.',
            noncanonical_public_status_does_not_advance_music=True,
            actual_current_ED0A_is_original_Bass_active_status_not_unadopted_S2FamilyDmcStatus=True,
            completion_never_writes_4011_or_restores_E=True,
            completed_DMC_clears_only_cached_enable_bit4_to_avoid_synthetic_restart=True,
            each_source4015_and4017_event_remains_direct_ordered=True,
            alias_non_nested_stack_and_actual_mixer_continuation_qualification_pending=True),
        hook_plan=[
          dict(entry='C38:DFE8',old_bytes=23,proposal_bytes=18,role='Permanent scoped dispatch. New A pre-helper reproduces original Vic0→FA:A000 and all foreign→LmGate99FE; new variants defer only the source-bound hero theme.'),
          dict(entry='E:ED0A',old_bytes=29,proposal_bytes=18,role='Typed status/after-SFX phase above; foreign29B original body relocated in A helper.'),
          dict(entry='9D:BFC3 Cv3DmcResetOwner',old_bytes=23,proposal_bytes=18,role='Release new owner before foreign reset; preserve paused same-owner E residency. Existing BFDA interior remains fixed; original23B body has same-A BFDA call requiring real9D reentry, not a naive relocated JSR.'),
          dict(entry='63:A4DA SoundTestReset (physical99)',old_prefix=20,proposal_bytes=18,role='Force release before original reset clearsXgAudioCharacter. Whole displaced prefix and actual interior ingress need review; no entry edit authorized.')],
        lifecycle_contract=[
          dict(trigger='cold/menu/non-game',action='Decline new play; revoke initialized new ownership before normal legacy clear. Need positive initialization dominance, not reset-zero assumption.'),
          dict(trigger='selected18/Vv1..3 +Ground1',action='Acquire after retiring previous source DMC; map approved fullE mirror; select exact hero52/56/5A; reset decoder and images; markpending only after initialization.'),
          dict(trigger='same owner/no new area/event',action='Markpending. Advance once only at real post-SFX A574 status phase.'),
          dict(trigger='new Vv alternate',action='Release/reacquire exactnewhero; GuestAudioCharacter raw18 alone is insufficient.'),
          dict(trigger='area otherthanGround1 orany event includingdeath/win/star/silence',action='Release and use untouched current role dispatcher. Those Parodius source scene/event bindings remain unimplemented; do not invent cue IDs or call soundtrack complete.'),
          dict(trigger='pause',action='Freeze stream, allow existing Silent mixer mute, retain mirror; save lower4 enable bits in exclusive XgAudioStatus and lastDAC in exclusive XgMusicApu+1.'),
          dict(trigger='resume',action='Restore held voice image/lowerenable and savedDAC, leave stopped DMC disabled until next original source start; pause behavior is an explicit host adaptation.'),
          dict(trigger='foreign/menu/SoundTestStop/reset',action='Stop hardwareDMC before restoringE127, clear pending/tag before foreign headers/audio. ForceReset hook must precede old token erasure.')],
        default_tax=dict(proposed_Vg_dispatch_adds_one_SFC_to_all_existing_expanded_families=True,
            proposed_public_status_dispatch_adds_one_SFC_to_all_old_status_calls=True,
            exact_cycles_and_all_foreign_caller_ABI_not_measured=True,
            optimize_or_reject_unacceptable_nonmatching_tax_before_integration=True),
        not_qualified=['Lease/tag assignment and source-valid first-initialization dominance.',
          'Actual acquire/release/reset wrapper bodies and occupied stack/SMC/mapper public ingress.',
          'All three hero full source replay after exactnewstream repack.',
          'Current mixed/noise/pause/stop/death/menu/foreign continuation and actual ordered hardware/DMA semantics.',
          'Full-source sample mirror reader/IRQ/foreign alias lifecycle and global07EE allocation revalidation.'],
        ROM_files=0,Mesen=False,existing_routes_edited=False,
        bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in paths})


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    raw=Core.Current.Begin.ROM.read_bytes();q=qualify(raw)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PARODIUS_PHASE_PLAN '+json.dumps(dict(passed=True,host_integration_qualified=False,
        receipt_SHA256=H(args.output.read_bytes()),bytes=args.output.stat().st_size,budget=q['budget']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
