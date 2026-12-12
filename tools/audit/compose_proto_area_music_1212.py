"""In-memory C65-only Proto area routing; no ROM output or data retirement.

Six existing CPU-ZP save/import pairs become an exact six-iteration loop.
The resulting private instruction space holds the local engine selector;
all existing named addresses and every music/graphics byte remain fixed.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys
import check_ff_white_mushroom_current_1110 as W

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble

PARENT='a5679b5b48adc0c550122fae9a4bc7c10521b04b5c3ddbbaab87b068b85e2fa3'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda b:sha256(b).hexdigest()
BANK=65
off=lambda pc:16+BANK*8192+(pc&8191)


@lru_cache(None)
def program():
    b=W.Symbols.bundle();s=lambda n:W.address(b,n)
    local=lambda n:s('ProtoNativeAudioUpdate::'+n)
    begin=local('SaveZp')+7;stop=begin+60
    assert begin==0xd466 and local('Continue')==0xd455
    old=b''.join(bytes((0xa5,0xc0+i,0x8d))+ (s('MmAudioCpuZp')+i).to_bytes(2,'little')+
                 bytes((0xad,))+(s('Mm3AudioZp')+i).to_bytes(2,'little')+
                 bytes((0x85,0xc0+i)) for i in range(6))
    text='''.setcpu "6502"
.segment "PROTO_SAVE"
ProtoSaveSix:
 ldx #5
ProtoSaveLoop:
 lda $c0,x
 sta $%04x,x
 lda $%04x,x
 sta $c0,x
 dex
 bpl ProtoSaveLoop
 jmp $%04x
ProtoChooseEngine:
 lda #3
 ldx $%04x
 cpx #2
 bcc ProtoEngineDone
 cpx #5
 bcs ProtoEngineDone
 lda #2
ProtoEngineDone:
 sta $%04x
 rts
ProtoQueueMusic:
 php
 lda $%04x
 cmp #2
 beq ProtoSkipMusic
 plp
 ldx $%04x
 lda $%04x,x
 jmp $%04x
ProtoSkipMusic:
 plp
 rts
'''%(s('MmAudioCpuZp'),s('Mm3AudioZp'),stop,s('MmAudioCurrentSong'),s('MmAudioEngine'),
     s('MmAudioEngine'),s('MmAudioCurrentSong'),local('ProtoTracks'),s('Mm3::_nmi_audio_track_queue'))
    a=assemble(text,{'PROTO_SAVE':(begin,60)})
    blob=a['images']['PROTO_SAVE'];assert len(blob)<=60
    blob+=bytes((0xea,))*(60-len(blob))
    rows=[dict(role='Exact six save/import pairs plus two private music helpers',PC=begin,before=old,after=blob)]
    engine_old=bytes((0xa9,3,0x8d))+s('MmAudioEngine').to_bytes(2,'little')
    engine_new=bytes((0x20,))+a['symbols']['ProtoChooseEngine'].to_bytes(2,'little')+bytes((0xea,0xea))
    rows.append(dict(role='Choose MM2 for roles 2..4, MM3 otherwise',PC=local('Continue'),before=engine_old,after=engine_new))
    tracks=local('ProtoTracks');queue=local('Driver3')+10
    queue_old=bytes((0xae,))+s('MmAudioCurrentSong').to_bytes(2,'little')+bytes((0xbd,))+tracks.to_bytes(2,'little')+bytes((0x20,))+s('Mm3::_nmi_audio_track_queue').to_bytes(2,'little')
    queue_new=bytes((0x20,))+a['symbols']['ProtoQueueMusic'].to_bytes(2,'little')+bytes((0xea,))*6
    rows.append(dict(role='MM2 roles skip the MM3 music request after single F0 init',PC=queue,before=queue_old,after=queue_new))
    # Eight LDY immediates in the actual area classifier, in high-bit order.
    # Root supplies exact preimage verification against the pinned image.
    area=local('Area');setarea=local('SetArea')
    rows.append(dict(role='Sky uses role5/staff roll instead of ground role1',PC=area+21,before=bytes((1,)),after=bytes((5,))))
    return dict(rows=tuple(rows),assembly=text,assembled=a,save_span=[begin,stop],
                symbols=dict(Continue=local('Continue'),SaveZp=local('SaveZp'),
                  Driver3=local('Driver3'),ProtoTracks=tracks,Area=area,SetArea=setarea,
                  Update=s('ProtoNativeAudioUpdate'),RushBegin=s('ProtoRushLandBeginStatus'),
                  RushEnd=s('ProtoRushLandEnd')),bundle=b)


def compose(raw):
    assert H(raw)==PARENT
    image=bytearray(raw)
    for r in program()['rows']:
        at=off(r['PC']);assert raw[at:at+len(r['before'])]==r['before'],(r['role'],hex(r['PC']),raw[at:at+len(r['before'])].hex())
        image[at:at+len(r['after'])]=r['after']
    return bytes(image)


def inverse(image):
    raw=bytearray(image)
    for r in program()['rows']:
        at=off(r['PC']);assert image[at:at+len(r['after'])]==r['after']
        raw[at:at+len(r['before'])]=r['before']
    raw=bytes(raw)
    assert H(raw)==PARENT and compose(raw)==image
    return raw
