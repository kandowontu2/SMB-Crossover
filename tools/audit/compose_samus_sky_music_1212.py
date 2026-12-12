"""Same-length original Metroid Item Room selector for Samus sky bonus.

Strict a567 input; in-memory reversible constructor only, no ROM writer.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import compose_kirby_smb3_host_1211 as Joint

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='a5679b5b48adc0c550122fae9a4bc7c10521b04b5c3ddbbaab87b068b85e2fa3'
E_BANKS=(43,109,110,119,120,125,127)
START,END=0xe874,0xe8d2
HOST_BYTES=718
HOST_SHA='987e2de5c5d0c9cb4192ab3d9d6dddd843297b0cef0aadb08a67d8c2a1028bdc'
SAMUS_SOURCE_SHA='06b20616f1357a4d0e49fbec4c7b776d23e93005b644bee4c4dbcee006de5295'
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
OLD=bytes.fromhex('ad450148ad7107f0034c86e820ebec4c23ebad02010d01012980f008a9018dfc6b4c1ce9a9008dfa6b8df76b8df86bad0101f03ba9008dfc6ba90fa001ae0101e002d004a910a008e004d004a911a010e008d004a90fa0408df66b8cf76b')
SOURCE='''
.setcpu "6502"
CurrentBank=$0145
OperMode=$0771
AreaMusicQueue=$0101
EventMusicQueue=$0102
SmAudioSilenced=$6bfc
SmAudioRestart=$6bfa
SmAudioFlag=$6bf7
SmAudioMulti=$6bf8
SmAudioBank=$6bf6
GuestNativeStatusSTA=$eceb
Exit=$eb23
Mute=$e91c
Event=$e8e3
.segment "SAMUS_SKY"
SamusAudioUpdate:
 lda CurrentBank
 pha
 lda OperMode
 bne Running
 jsr GuestNativeStatusSTA
 jmp Exit
Running:
 lda EventMusicQueue
 ora AreaMusicQueue
 and #$80
 beq Active
 lda #1
 sta SmAudioSilenced
 jmp Mute
Active:
 lda #0
 sta SmAudioRestart
 sta SmAudioFlag
 sta SmAudioMulti
 lda AreaMusicQueue
 beq Event
 tax
 lda #0
 sta SmAudioSilenced
 lda #$0f
 ldy #1
 cpx #2
 bne NotWater
 lda #$10
 ldy #8
NotWater:
 cpx #4
 bne NotCave
 lda #$11
 ldy #$10
NotCave:
 cpx #8
 bne NotCastle
 ldy #$40
NotCastle:
 cpx #$10
 bne Selected
 ldy #$20
Selected:
 sta SmAudioBank
 sty SmAudioFlag
 nop
'''


@lru_cache(None)
def program():
    assert len(OLD)==END-START==94
    assert H((ROOT/'src/samus_audio.s').read_bytes())==SAMUS_SOURCE_SHA
    p=Joint.Kirby.V1.assemble(SOURCE,{'SAMUS_SKY':(START,END-START)})
    code=p['images']['SAMUS_SKY'];assert len(code)==len(OLD)
    assert p['symbols']['SamusAudioUpdate']==START
    assert code[-1]==0xea
    return p


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    image=bytearray(raw);code=program()['images']['SAMUS_SKY']
    for bank in E_BANKS:
        at=off(bank,START)
        assert raw[at:at+len(OLD)]==OLD and H(raw[at:at+HOST_BYTES])==HOST_SHA,bank
        image[at:at+len(code)]=code
    return bytes(image)


def inverse(image):
    image=bytes(image);raw=bytearray(image);code=program()['images']['SAMUS_SKY']
    for bank in E_BANKS:
        at=off(bank,START);assert image[at:at+len(code)]==code,bank
        raw[at:at+len(OLD)]=OLD
    raw=bytes(raw);assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


def describe(raw):
    image=compose(raw);assert inverse(image)==bytes(raw)
    code=program()['images']['SAMUS_SKY']
    return dict(parent_SHA256=PARENT,candidate_SHA256=H(image),
        physical_E_copies=list(E_BANKS),CPU_half_open=[START,END],bytes_per_copy=len(code),
        actual_changed_bytes=sum(a!=b for a,b in zip(raw,image)),
        old_hex=OLD.hex(),new_hex=code.hex(),new_RAM_bytes=0,new_PRG_bytes=0,
        retained_following_PC=END,original_driver_and_scores_unchanged=True,
        intended_new_route=dict(area=16,original_Metroid_bank=1,physical_bank=15,music_flag=32,track='Item Room'),
        source_runtime_qualified=False)
