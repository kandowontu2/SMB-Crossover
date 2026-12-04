"""Unmounted Parodius reset/release wrappers with exact current entry bounds.

No tag/PRG/hook allocation.  This is a source assembly/endpoint prerequisite,
not reset ingress, IRQ, cold-start or all-owner lifetime qualification.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import study_parodius_music_controls_1203 as Controls

ROOT=Controls.ROOT;Phase=Controls.Phase
H=lambda data:sha256(data).hexdigest()
CONTROL_SHA='06b3929827cb0dd39c16ac5f067cf571ebeb3add7d99ee5cbbee40aac9987a57'


def far_source(target,bank,*,ret=False):
    return f'''sta $016a
lda #<{target}
sta $016c
lda #>{target}
sta $016d
lda #{bank}
{'jsr'if ret else'jmp'} $015a
'''


def program(bundle):
    assert H(Path(Controls.__file__).read_bytes())==CONTROL_SHA
    phase,controls=Controls.program(bundle);s=dict(phase['fixture_symbols'])
    s['OM23Release']=controls['symbols']['OM23Release']
    # Root must assign this helper bank/range; these are fixture placements.
    source='\n'.join(f'{key}=${value:04x}'for key,value in s.items())+'\n'
    source+='''.segment "OM23_RESET_HELPERS"
OM23ResetOwnerHelper:
pha
lda XgAudioCharacter
cmp #OM23FixtureOwnerTag
bne OM23RunOldReset
lda SelectedCharacter
cmp #18
bne OM23ResetRelease
lda VvVariant
beq OM23ResetRelease
cmp #4
bcs OM23ResetRelease
lda OperMode
cmp #1
bne OM23ResetRelease
lda GamePauseStatus
and #1
bne OM23RunOldReset
OM23ResetRelease:
jsr OM23CrossRelease
OM23RunOldReset:
pla
'''
    # Actual BFDA entry remains in bank9D. Its first STA consumes the original
    # reset argumentA; temporary guards may not substitute a field/tag value.
    source+=far_source('$bfda','$9d',ret=True)
    source+='''lda BassDmcActive
cmp #3
beq OM23OldResetOwned
lda #0
sta $715d
OM23OldResetOwned:
lda #0
jsr $fee1
rts
OM23CrossRelease:
'''
    source+=far_source('OM23Release','$c3',ret=True)+'rts\n'
    source+='''OM23SoundResetHelper:
jsr OM23CrossRelease
lda #0
sta $4015
sta $5015
sta $4011
sta $0101
sta $0102
sta $0105
sta $0104
rts
.segment "OM23_RESET_RESIDENT"
php
'''
    source+=far_source('OM23ResetOwnerHelper','OM23FixtureHelperBank',ret=True)
    source+='''plp
rts
nop
nop
.segment "OM23_SOUND_RESIDENT"
php
'''
    source+=far_source('OM23SoundResetHelper','OM23FixtureHelperBank',ret=True)
    source+='''plp
lda #0
nop
.segment "OM23_ACQUIRE_RETIRE_V2"
OM23AcquireRetireV2:
lda $727d
cmp #25
bne OM23RetireCv3
lda #0
'''
    source+=far_source('$be58','$ca',ret=True)
    source+='''OM23RetireCv3:
lda #0
'''
    source+=far_source('$bfc3','$9d',ret=True)+'rts\n'
    source+='''
'''
    return Phase.Core.assemble(source,{
        'OM23_RESET_HELPERS':(0xa900,256),
        'OM23_RESET_RESIDENT':(0xbfc3,23),
        'OM23_SOUND_RESIDENT':(0xa4da,23),
        'OM23_ACQUIRE_RETIRE_V2':(0xaa00,96)})


def qualify(raw):
    assert H(raw)==Phase.Core.PARENT
    b=Phase.Core.Readers.C.Study.T.W.Symbols.bundle();p=program(b)
    old_reset=bytes.fromhex('0820dabfad0b7cc903f005a9008d5d71a90020e1fe2860')
    at=Phase.off(29,0xbfc3)
    assert len(old_reset)==23 and raw[at:at+23]==old_reset
    at=Phase.off(29,0xbfda);old_init=raw[at:at+0x26]
    assert old_init[:3]==bytes.fromhex('8d5e71')
    old_sound=bytes.fromhex('a9008d15408d15508d11408d01018d02018d05018d0401')
    at=Phase.off(99,0xa4da)
    assert len(old_sound)==23 and raw[at:at+23]==old_sound
    at=Phase.off(74,0xbe58);old_s2_retire=raw[at:at+29]
    assert old_s2_retire[:11]==bytes.fromhex('08488a489848ad7d72c919')
    assert bytes.fromhex('20f9bb')in old_s2_retire
    assert bytes.fromhex('a9ff8d7d72')in old_s2_retire
    helper=p['images']['OM23_RESET_HELPERS'];offset=p['symbols']['OM23SoundResetHelper']-0xa900
    assert helper[offset+3:offset+3+23]==old_sound
    return dict(passed=True,source_plan_only=True,host_integration_qualified=False,
       parent_SHA256=H(raw),source=p['source'],
       sizes={key:len(data)for key,data in p['images'].items()},
       images={key:dict(data=data.hex(),SHA256=H(data))for key,data in p['images'].items()},
       actual_entries=dict(reset_bank29_BFC3=old_reset.hex(),private_BFDA_unchanged=old_init.hex(),
                           sound_bank99_A4DA_prefix23=old_sound.hex()),
       reset_P_preservation='ResidentPHP precedes sourceSFC argument setup; residentPLP after return preserves originalP just as oldentry. No assumption inputNZ derivesfromA.',
       original_argument_A_preserved_until_actual_BFDA_first_STA=True,
       S2_previous_owner_retired_before_Cv3_and_new_E_map=dict(actual_public_entry='CA:BE58',
          preimage=old_s2_retire.hex(),guard_old_RgAudioCharacter25=True,
          stops_source_DMC_then_restores_E127_then_clears_old_owner=True,
          must_replace_frozen_controls_retire_call_with_new_V2_source=True),
       source_foreign_BFDA_reentered_in_own_bank_not_near_called_from_wrong_A=True,
       SoundTest_original_LDA0_and_seven_complete_STAs_replayed=True,
       sound_resident_LDA0_after_PLP_restores_original_prefix_NZ=True,
       paused_same_selected_variant_keeps_E_only_after_prior_Cv3_priority_retirement=True,
       inactive_or_foreign_newowner_released_before_old_reset_or_UI_tag_erasure=True,
       source_helper_semantics_or_ingress_not_CPU_qualified=True,
       no_owner_or_PRG_or_RAM_allocations=True,ROM_files=0,Mesen=False,
       remaining=['Actual reset/public entryinterior census and allcaller ABI/SMC/stack/mapper endpoints.',
          'Initialized tag dominance and pausepriority invariant; arbitrary corrupt/global fields unclaimed.',
          'Global newaudio-pointer/07EE proof refresh and current-NMI/IRQ/menu controls.'],
       bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in
                 (Path(__file__),Path(Controls.__file__),Path(Phase.__file__),
                  ROOT/'src/guest_audio.s',ROOT/'src/cv3_dmc_complete.s',
                  ROOT/'src/cv3_dmc_owner.inc',ROOT/'src/sound_test.s')})


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--stdout-only',action='store_true')
    args=ap.parse_args();raw=Phase.Core.Current.Begin.ROM.read_bytes();actual=H(raw)
    if actual!=Phase.Core.PARENT:
        import compose_shared_metroid_mask_selector_v2_1203 as Rogue
        raw=Rogue.inverse(raw)
    q=qualify(raw);q['actual_input_SHA256']=actual
    if args.output:
        checkpoint=json.loads(args.output.read_bytes())
        assert checkpoint['parent_SHA256']==Phase.Core.PARENT
        checkpoint['reset_wrapper_source_plan']=q
        args.output.write_text(json.dumps(checkpoint,separators=(',',':'))+'\n')
        print('PARODIUS_RESET_PLAN '+json.dumps(dict(passed=True,host_integration_qualified=False,
            sizes=q['sizes'],receipt_SHA256=H(args.output.read_bytes())),separators=(',',':')),flush=True)
    else:
        assert args.stdout_only
        print('PARODIUS_RESET_PLAN '+json.dumps(dict(passed=True,host_integration_qualified=False,
            sizes=q['sizes'],source_SHA256=H(Path(__file__).read_bytes()),
            actual_input_SHA256=actual,full_result_available_via_qualify=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
