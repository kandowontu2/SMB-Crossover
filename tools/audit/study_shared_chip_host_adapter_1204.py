"""Source-only Chip/Dale host fit; no runtime mount or RAM grant.

The actual original core remains an unchanged algorithm, reassembled only
with the host's exclusive audio pointer roles and fixed mixer callbacks.
The C38 funding program is a separate, unqualified proposal.  This module
does not alter the five sealed codec sources, write a ROM, or invoke Mesen.
"""
import argparse
import ctypes
from functools import lru_cache
import json
import os
from pathlib import Path
import re

import compose_shared_music_current_1204 as Current
import component_chip_original_music_1203 as Chip
import check_shared_empty_sfx_mix_1202 as T

C=Current.Music
ROOT=C.ROOT
OUT=ROOT/'build/music-long-match-source-1204/receipt.json'
H=C.H
PARENT=Current.CANDIDATE
OWNER=0xf1


def parent():
    raw=Current.Sonic.ROM.read_bytes()
    if H(raw)==Current.PARENT:return Current.compose(raw)
    assert H(raw)==PARENT,('Unexpected installed parent',H(raw))
    return raw


def symbols():
    b=T.W.Symbols.bundle()
    names=('SelectedCharacter','CurrentBankC','XgAudioCharacter','RgAudioCharacter',
           'RgAudioRequest','RgAudioSong','RgAudioSilenced','XgAudioSong',
           'OperMode','GamePauseStatus','AreaMusicQueue','EventMusicQueue',
           'Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue',
           'GuestNativeEnable','GuestNativeApu','GuestNativeDirty',
           'GuestNativeStatusSTA','GuestNativeStoreSTA00Y',
           'GuestNativeStoreSTA01','GuestNativeStoreSTA05')
    return {n:T.W.address(b,n)for n in names}


@lru_cache(None)
def program():
    s=symbols()
    assert [s[n]for n in('GuestNativeStatusSTA','GuestNativeStoreSTA00Y',
        'GuestNativeStoreSTA01','GuestNativeStoreSTA05')]==[0xeceb,0xec14,0xec21,0xec75]
    declarations='\n'.join(f'{n}=${v:04x}'for n,v in s.items())+'\n'
    source='''
.segment "ENTRY"
Ch24Entry:
 lda SelectedCharacter
 cmp #14
 bne Ch24Mike
 pla
 pla
 lda #$e5
 sta CurrentBankC
 sta $5116
 jmp Ch24Host
Ch24Mike:
 jmp $bd79
.segment "HOST"
Ch24Host:
 lda #$e4
 sta $5115
 lda OperMode
 bne Ch24Operating
 jmp Ch24Mute
Ch24Operating:
Ch24Active:
 lda XgAudioCharacter
 cmp #$f1
 bne Ch24Acquire
 lda RgAudioCharacter
 cmp #14
 beq Ch24Ready
Ch24Acquire:
 lda #$f1
 sta XgAudioCharacter
 lda #14
 sta RgAudioCharacter
 lda #0
 sta RgAudioSong
 sta RgAudioSilenced
 ldx #0
Ch24Clear:
 sta $7400,x
 inx
 cpx #$aa
 bne Ch24Clear
 lda #2
 sta RgAudioRequest
Ch24Ready:
 lda AreaMusicQueue
 ora EventMusicQueue
 and #$80
 beq Ch24Area
 lda #1
 sta RgAudioSilenced
Ch24Area:
 lda AreaMusicQueue
 and #$7f
 beq Ch24Event
 ldx #0
Ch24AreaIndex:
 lsr a
 bcs Ch24AreaFound
 inx
 bne Ch24AreaIndex
Ch24AreaFound:
 lda Ch24Areas,x
 sta RgAudioRequest
 lda #0
 sta RgAudioSilenced
Ch24Event:
 lda EventMusicQueue
 and #$7f
 beq Ch24Play
 ldx #0
Ch24EventIndex:
 lsr a
 bcs Ch24EventFound
 inx
 bne Ch24EventIndex
Ch24EventFound:
 lda Ch24Events,x
 sta RgAudioRequest
 lda #0
 sta RgAudioSilenced
Ch24Play:
 lda GamePauseStatus
 and #1
 bne Ch24Mute
 lda RgAudioSilenced
 bne Ch24Mute
 lda GuestNativeEnable
 cmp #15
 beq Ch24Enabled
 lda #15
 jsr Ch24Status
Ch24Enabled:
 ldx #5
Ch24Borrow:
 lda $e3,x
 pha
 lda $74a4,x
 sta $e3,x
 dex
 bpl Ch24Borrow
 lda RgAudioRequest
 beq Ch24Continue
 sta RgAudioSong
 inc XgAudioSong
 sec
 sbc #1
 ldx #0
 ldy #0
 jsr Ch23SourceInit
 lda #0
 sta RgAudioRequest
 jmp Ch24Release
Ch24Continue:
 jsr Ch23SourcePlay
Ch24Release:
 ldx #0
Ch24Restore:
 lda $e3,x
 sta $74a4,x
 pla
 sta $e3,x
 inx
 cpx #6
 bne Ch24Restore
 jmp Ch24Queues
Ch24Mute:
 lda #0
 jsr Ch24Status
Ch24Queues:
 lda #0
 sta AreaMusicQueue
 sta EventMusicQueue
 sta Square1SoundQueue
 sta Square2SoundQueue
 sta NoiseSoundQueue
 rts
Ch24Areas:
 .byte 2,4,5,8,12,13,14
Ch24Events:
 .byte 15,16,11,11,11,11,10
Ch24Status:
 jmp GuestNativeStatusSTA
Ch24Store00Y:
 jmp GuestNativeStoreSTA00Y
Ch24Store01:
 jmp GuestNativeStoreSTA01
Ch24Store05:
 jmp GuestNativeStoreSTA05
'''
    # First assemble against the immutable original entry PCs, then link the
    # original algorithm to the resulting real callback relays.  Pointer
    # roles are owned audio decoder scratch, not unallocated fixture40..45.
    declarations+='Ch23SourceInit=$db43\nCh23SourcePlay=$d1b0\n'
    p=Chip.Core.assemble(declarations+source,{'ENTRY':(0xa176,31),'HOST':(0xddc7,313)})
    callbacks={n:p['symbols'][v]for n,v in(
        ('Ch23HostStatus','Ch24Status'),('Ch23HostStore00Y','Ch24Store00Y'),
        ('Ch23HostStore01','Ch24Store01'),('Ch23HostStore05','Ch24Store05'))}
    imports=dict(Ch23WorkBase=0x7400,Ch23PointerZp=0xe5,
        Ch23MappedC5Zp=0xe3,Ch23MappedC1Zp=0xe7,**callbacks)
    body=re.sub(r'(?m)^Ch23Source(?:Init|Play)=Ch23P[0-9A-F]+\s*$','',Chip.executable_source())
    layout={Chip.SEGMENTS[n]:v for n,v in Chip.Core.LAYOUT.items()}
    core=Chip.Core.assemble('\n'.join(f'{n}=${v:04x}'for n,v in imports.items())+'\n'+body,layout)
    assert len(core['images']['CH23_ORIGINAL_CODE'])==2676
    assert core['symbols']['Ch23PAF99']==0xdb43 and core['symbols']['Ch23P8000']==0xd1b0
    return dict(host=p,core=core,imports=imports,source=source,symbols=s)


@lru_cache(None)
def funding_program():
    """Use three bounded source-owned retired tails, without codec reflow.

    Each tail is after an unconditional JMP and has no genuine current
    instruction target or data reader under the sealed C38 API theorem.
    Non-Chip returns to the old CMP16 after reproducing its preceding LDA.
    CBC4/CBC5 and the complete decoder/cursors/macro format remain literal.
    """
    source='''.segment "LOAD"
Ch24Select:
 lda $6002
 jmp Ch24Decide
.segment "DECIDE"
Ch24Decide:
 cmp #14
 beq Ch24Forward
 jmp $cbc8
.segment "FORWARD"
Ch24Forward:
 jmp $cbda
'''
    p=Chip.Core.assemble(source,{'LOAD':(0xc9c6,7),'DECIDE':(0xca74,7),'FORWARD':(0xcab5,3)})
    assert [len(p['images'][n])for n in('LOAD','DECIDE','FORWARD')]==[6,7,3]
    q=C.program();rows=C.listing(q['new_code'],0xc854)
    spans=[(0xc9c6,0xc9cd),(0xca74,0xca7b),(0xcab5,0xcab8)]
    for a,z in spans:
        assert q['new_code'][a-0xc854:z-0xc854]==b'\xea'*(z-a)
        preceding=next(r for r in rows if r['pc']+len(r['code'])==a)
        assert preceding['op']=='JMP'and preceding['mode']=='abs'
    targets=[]
    for r in rows:
        if r['mode']=='rel':v=r['pc']+2+int.from_bytes(r['code'][1:],'little',signed=True)
        elif r['op']in('JSR','JMP')and r['mode']=='abs':v=r['operand']
        else:continue
        if any(a<=v<z for a,z in spans):targets.append(r)
    assert not targets
    assert q['new_code'][:3]==bytes.fromhex('20c5cb')
    return dict(p,spans=spans,source=source,old_code=q['new_code'],
        original_first_JSR=bytes.fromhex('20c5cb'),new_first_JSR=bytes.fromhex('20c6c9'))


def inspect(raw):
    assert H(raw)==PARENT
    p=program();f=funding_program();s=p['symbols']
    proof=json.loads((ROOT/'docs/qa/chip-music-shared-space-1204.json').read_bytes())
    fragments=[r['file_half_open']for r in proof['layout']['remaining_fragments']]
    assert [C.off(101,0xddc7),C.off(101,0xdf00)]in fragments
    assert [C.off(115,0xa176),C.off(115,0xa195)]in fragments
    entry,host=p['host']['images']['ENTRY'],p['host']['images']['HOST']
    assert len(entry)<=31 and len(host)<=313
    for pc,expected in((0xeceb,'8de5720848ade572200aed'),
                        (0xec14,'9982720848a90199aa72682860'),
                        (0xec21,'8d837208eeab722860'),(0xec75,'8d877208eeaf722860')):
        b=bytes.fromhex(expected);assert raw[C.off(127,pc):C.off(127,pc)+len(b)]==b
    # Whole-PRG exact word census is evidence of possible readers, not a
    # declaration that every raw word is executable.  Ownership classes below
    # remain deliberately explicit and fail closed for newly appearing leads.
    leads=[]
    for bank in range(128):
        data=raw[C.off(bank,0xa000):C.off(bank,0xa000)+8192]
        for i in range(8191):
            if data[i:i+2]==b'\x39\x6f':leads.append([bank,i])
    assert {r[0]for r in leads}=={38,43,53}
    return dict(passed=True,study_only=True,host_integration_qualified=False,
        source_only=True,Mesen=False,ROM_files=0,new_RAM_allocations=0,
        parent_SHA256=PARENT,
        fit=dict(entry=dict(bank=115,raw_tag=0xf3,view='A',CPU_half_open=[0xa176,0xa176+len(entry)],
                           bytes=len(entry),lease_bytes=31,SHA256=H(entry)),
                 host=dict(bank=101,raw_tag=0xe5,view='C',CPU_half_open=[0xddc7,0xddc7+len(host)],
                           bytes=len(host),lease_bytes=313,SHA256=H(host)),
                 driver=dict(bank=101,CPU_half_open=[0xd1b0,0xdc24],bytes=2676),
                 core_relinked_without_algorithm_edits=True),
        proposed_RAM=dict(work_half_open=[0x7400,0x74aa],original_core_work_half_open=[0x7400,0x74a4],
            private_pointer_image_half_open=[0x74a4,0x74aa],borrowed_ZP_half_open=[0xe3,0xe9],
            borrowed_ZP_saved_on_stack_and_restored_each_Update=True,
            owner_field=0x6f37,proposed_exclusive_value=OWNER,
            secondary_owner_field=s['RgAudioCharacter'],secondary_owner=14,
            no_new_dedicated_RAM=True,allocation_or_lifecycle_qualified=False),
        callbacks=p['imports'],
        funding=dict(selected14_guard=f['symbols']['Ch24Select'],
            source_owned_retired_half_open=f['spans'],used_bytes=16,lease_bytes=17,
            current_local_direct_and_relative_targets_into_these_tails=0,
            old_first_JSR=f['original_first_JSR'].hex(),new_first_JSR=f['new_first_JSR'].hex(),
            normal_decoder_route_additional_cycles=10,
            CBC4_CBC5_and_all_decoder_instructions_retained=True,E9_store_retained=True,
            bank_field_representation_retained=True,
            banktag_and_tailchain_funding_proposal_abandoned_before_runtime=True,
            remaining_external_typed_API_reader_closure_required=True),
        exact_6F39_raw_word_leads=leads,
        preserved_contracts=['GuestAudioBegin/Finish remain untouched; common worldSFX retained.',
            'Original RawRequest is not mapped to guessed host effect IDs.',
            'Original11952B pointer-bearing data and43 target entries remain intact.',
            'Pause does not advance original driver; pending area/event handling must be tested.',
            'ParodiusF0, native FE/FC/FB and playlist0..14 ownership remain separate.'],
        outstanding=['Prove F1 and RgAudioCharacter14 acquisition/revocation plus history/ZP lifetime on all transitions.',
            'Close new host/entry source-owned ingress and initialized data reader bounds.',
            'Run real original-driver/mixer/cue/pause/event/caller/NMI/IRQ comparisons before constructing a mount.'])


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT)
    args=ap.parse_args()
    with T.context():q=inspect(parent())
    paths=[Path(__file__),Path(Current.__file__),Path(C.__file__),Path(Chip.__file__),Path(Chip.Core.__file__),
        Chip.Core.HELD,ROOT/'docs/qa/chip-music-shared-space-1204.json',
        ROOT/'src/guest_audio.s',ROOT/'src/expanded_audio.s',ROOT/'src/roster_audio.s',
        ROOT/'src/gradius_audio.s',ROOT/'src/mac_native_music.s',ROOT/'src/mike_native_music.s',
        ROOT/'src/dragon_power_audio.s',ROOT/'src/samus_audio.s',ROOT/'src/sound_test.s']
    q['bindings']={x.relative_to(ROOT).as_posix():H(x.read_bytes())for x in paths}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('CHIP_HOST_FIT '+json.dumps(dict(SHA256=H(args.output.read_bytes()),fit=q['fit'],
        qualified=False,writer_stopped=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
