"""Source-funded joint Kirby/Meta and SMB3 host on exact75bf MMC5.

Memory-only constructor. Retirement is conditional on the real source-host,
interrupt, native and delivery gates; this module never writes a ROM.
"""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re

import port_kirby_original_music_v4_1211 as Kirby
import component_smb3_dictionary_music_1211 as Smb3
import compose_mario_music_current_1211 as Current
import compose_chip_music_standalone_1211 as Chip
import study_shared_chip_host_adapter_1204 as Old
import relax_kirby_branches_v2_1211 as Relax
import optimize_kirby_voice_writers_1211 as Voices

ROOT=Kirby.ROOT;H=lambda b:sha256(b).hexdigest()
PARENT=Current.CANDIDATE
CANDIDATE=None
QUALIFIED=False
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
off=lambda bank,pc:16+bank*8192+(pc&8191)
REVIEW=ROOT/'docs/qa/kirby-bank-lease-review-1211.json'
REVIEW_SHA='04a9c786ae216440bdc29e2910f9d43203deccca6f4462808510d1c680182201'
HOST_BANK=102;CORE_BANK=108;E_BANKS=(109,110);STREAM_BANK=111
OUT=ROOT/'build/kirby-smb3-host-next-1211/receipt.json'


def one(source,before,after):
    assert source.count(before)==1,(before,source.count(before))
    return source.replace(before,after,1)


@lru_cache(None)
def symbols():
    b=Old.T.W.Symbols.bundle()
    names=('CurrentBank','CurrentBankC','SelectedCharacter','OperMode','GamePauseStatus',
        'XgAudioCharacter','RgAudioCharacter','RgAudioSong','RgAudioRequest','RgAudioSilenced',
        'XgAudioSong','XgAudioStatus','XgAudioEvent','XgAudioSelection','XgAudioBase',
        'AreaMusicQueue','EventMusicQueue','Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue',
        'GuestNativeEnable','GuestCombinedEnable','GuestNativeApu','GuestNativeDirty','GuestApuLast',
        'GuestMixMask','KbVariant','FmAlts','CrossoverMenuState','HpDrawBuffer')
    s={name:Old.T.W.address(b,name)for name in names}
    s.update(JParam=0x731f,JMode=0x7380,JZpImage=0x7322,JExpectedTag=0x731d)
    s.update(SoundTestKind=s['HpDrawBuffer']+16,SoundTestPlaying=s['HpDrawBuffer']+18,
             SoundTestReserved=s['HpDrawBuffer']+22)
    return s


def declarations(s):return '\n'.join(f'{name}=${value:04x}'for name,value in s.items())+'\n'


@lru_cache(None)
def sample_layout():
    component,_,_,_=Smb3.inputs();rows=component['samples'];bins=((0,1,2,4,9),(5,7));placements={};images=[]
    for bank,indices in zip(E_BANKS,bins):
        data=bytearray();at=0xf140
        for token in indices:
            sample=rows[token];payload=bytes.fromhex(sample['data']);assert H(payload)==sample['SHA256']
            at=(at+63)&~63
            placements[token]=dict(bank=bank,CPU=at,hardware4012=(at-0xc000)//64,bytes=len(payload),SHA256=H(payload),data=payload)
            at+=len(payload)
        assert at==0xf941
    for a,b in((3,2),(6,5),(8,7)):placements[a]=placements[b]
    source,_=Kirby.V1.source();kirby=source[128+0x8c00:128+0x8fe1]
    assert len(kirby)==993
    return dict(SMB3=placements,Kirby=dict(bank=109,CPU=0xf980,bytes=993,data=kirby,SHA256=H(kirby),delta=0xf6))


WRITERS='''
.segment "JWRITERS"
JWrite0X:
php
pha
txa
pha
tya
pha
txa
tay
jmp JEmit
JWrite4X:
php
pha
txa
pha
tya
pha
txa
clc
adc #4
tay
jmp JEmit
JWrite8X:
php
pha
txa
pha
tya
pha
txa
clc
adc #8
tay
jmp JEmit
JWriteCX:
php
pha
txa
pha
tya
pha
txa
clc
adc #12
tay
jmp JEmit
JWrite10:
php
pha
txa
pha
tya
pha
ldy #$10
jmp JEmit
JWrite12:
php
pha
txa
pha
tya
pha
ldy #$12
jmp JEmit
JWrite13:
php
pha
txa
pha
tya
pha
ldy #$13
jmp JEmit
JWrite15:
php
pha
txa
pha
tya
pha
ldy #$15
jmp JEmit
JWrite17:
php
pha
txa
pha
tya
pha
ldy #$17
JEmit:
tsx
lda $0103,x
cpy #$10
bcs JSpecial
sta GuestNativeApu,y
cpy #12
bcc JEmitVoice
lda GuestMixMask
and #8
bne JHoldNoise
lda $0103,x
JEmitVoice:
sta $4000,y
sta GuestApuLast,y
lda #0
sta GuestNativeDirty,y
jmp JWriteDone
JHoldNoise:
lda #1
sta GuestNativeDirty,y
jmp JWriteDone
JSpecial:
cpy #$12
beq JTranslate12
cpy #$15
beq JExplicit15
sta $4000,y
jmp JWriteDone
JTranslate12:
lda SelectedCharacter
cmp #13
bne JSmb3Address
lda $0103,x
clc
adc #$f6
sta $4012
jmp JWriteDone
JSmb3Address:
lda $0103,x
ldy #6
JFindAddress:
cmp JOldAddress,y
beq JAddressFound
dey
bpl JFindAddress
jmp JWriteDone
JAddressFound:
lda JNewAddress,y
sta $4012
jmp JWriteDone
JExplicit15:
sta GuestNativeEnable
lda GuestMixMask
and #8
ora $0103,x
sta GuestCombinedEnable
sta $4015
JWriteDone:
pla
tay
pla
tax
pla
plp
rts
JSelectSample:
php
pha
txa
pha
tsx
lda $0102,x
tax
lda JTokenBanks,x
sta $5117
pla
tax
pla
plp
rts
JDispatch:
ldx JMode
lda JCallHi,x
pha
lda JCallLo,x
pha
lda JParam
php
pha
tsx
lda $0102,x
and #4
ora #$20
sta $0102,x
pla
ldx #0
ldy #0
plp
rts
JSmb3Start:
ldx JParam
jmp B323Start
JSmb3Tick:
lda #$ef
sta $5115
jmp B323Tick
'''


E_SOURCE='''
.segment "JBRIDGE"
JCallBridge:
lda CurrentBankC
pha
lda #$ec
sta CurrentBankC
sta $5116
ldx #13
JBorrow:
lda $de,x
pha
lda JZpImage,x
sta $de,x
dex
bpl JBorrow
jsr JDispatch
JCoreReturn:
ldx #0
JRestore:
lda $de,x
sta JZpImage,x
pla
sta $de,x
inx
cpx #14
bne JRestore
pla
sta CurrentBankC
sta $5116
lda #$e6
sta $5115
rts
JFinish:
lda GamePauseStatus
and #1
bne JSilent
jmp $a4ec
JSilent:
lda #0
jsr $bfc3
lda #0
sta $4015
sta GuestMixMask
sta GuestCombinedEnable
sta $0156
sta $0157
sta $0159
sta $5015
lda #$ff
ldx #15
JInvalidate:
sta GuestApuLast,x
dex
bpl JInvalidate
rts
'''


A_SOURCE='''
.segment "JENTRY"
JEntry:
tsx
lda $0102,x
cmp #$56
bne JNonFirst
lda $0103,x
cmp #$c8
bne JNonFirst
plp
pla
pla
jmp JPre
JNonFirst:
lda #$9d
sta $5115
lda #6
plp
rts
JType:
lda SelectedCharacter
cmp #13
beq JTypeKirby
cmp #17
beq JTypeSmb3
cmp #27
bne JTypeForeign
lda FmAlts
and #8
bne JTypeForeign
JTypeSmb3:
lda #$f3
sec
rts
JTypeKirby:
lda #$f2
sec
rts
JTypeForeign:
clc
rts
.segment "JPRE"
JPre:
lda #0
sta JMode
jsr JType
sta JExpectedTag
lda OperMode
cmp #1
beq JPreActive
jmp JInactive
JPreActive:
lda XgAudioCharacter
cmp JExpectedTag
bne JAcquire
lda RgAudioCharacter
cmp SelectedCharacter
bne JAcquire
jmp JReady
JAcquire:
lda GuestNativeEnable
and #15
sta GuestNativeEnable
lda GuestCombinedEnable
and #15
sta GuestCombinedEnable
sta $4015
jsr JRetire
lda #$ff
sta XgAudioCharacter
lda SelectedCharacter
sta RgAudioCharacter
lda #$ed
sta $5117
lda #0
sta $4011
sta RgAudioSong
sta RgAudioSilenced
sta XgAudioStatus
sta XgAudioEvent
lda #1
sta RgAudioRequest
lda KbVariant
and #1
sta XgAudioSong
JReady:
lda SelectedCharacter
cmp #13
bne JCues
lda KbVariant
and #1
cmp XgAudioSong
beq JCues
sta XgAudioSong
lda RgAudioSong
bne JVariantRequest
lda #1
JVariantRequest:
sta RgAudioRequest
JCues:
lda AreaMusicQueue
ora EventMusicQueue
and #$80
beq JAreaCue
lda #1
sta RgAudioSilenced
JAreaCue:
lda AreaMusicQueue
and #$7f
beq JEventCue
ldx #1
JAreaIndex:
lsr a
bcs JAreaFound
inx
bne JAreaIndex
JAreaFound:
stx RgAudioRequest
lda #0
sta RgAudioSilenced
JEventCue:
lda EventMusicQueue
and #$7f
beq JPause
ldx #0
JEventIndex:
lsr a
bcs JEventFound
inx
bne JEventIndex
JEventFound:
lda JEvents,x
sta RgAudioRequest
lda #0
sta RgAudioSilenced
JPause:
lda XgAudioCharacter
cmp JExpectedTag
beq JPauseInitialized
jsr JInitTrack
lda JExpectedTag
sta XgAudioCharacter
JPauseInitialized:
lda GamePauseStatus
and #1
beq JUnpaused
lda GuestNativeEnable
and #15
sta GuestNativeEnable
sta XgAudioStatus
lda #1
sta XgAudioEvent
jmp JQueues
JUnpaused:
lda XgAudioEvent
beq JNotResume
lda XgAudioStatus
and #15
sta GuestNativeEnable
lda #0
sta XgAudioEvent
JNotResume:
lda RgAudioSilenced
beq JRequest
lda #0
sta GuestNativeEnable
sta XgAudioStatus
sta $4015
jmp JQueues
JRequest:
lda RgAudioRequest
beq JPending
jsr JInitTrack
lda JExpectedTag
sta XgAudioCharacter
jmp JQueues
JPending:
lda JMode
cmp #$ff
beq JQueues
lda XgAudioStatus
ora #$80
sta XgAudioStatus
JQueues:
lda #0
sta AreaMusicQueue
sta EventMusicQueue
sta Square1SoundQueue
sta Square2SoundQueue
sta NoiseSoundQueue
rts
JInactive:
lda #0
sta GuestNativeEnable
sta XgAudioStatus
sta $4015
jmp JQueues
JInitTrack:
lda #15
sta GuestNativeEnable
sta GuestCombinedEnable
sta $4015
lda #0
sta XgAudioStatus
sta XgAudioEvent
ldx #13
JClearZp:
sta JZpImage,x
dex
bpl JClearZp
ldx #15
JClearImage:
sta GuestNativeApu,x
sta GuestNativeDirty,x
dex
bpl JClearImage
lda #$ff
ldx #15
JClearLast:
sta GuestApuLast,x
dex
bpl JClearLast
lda RgAudioRequest
sta RgAudioSong
sec
sbc #1
sta JParam
lda SelectedCharacter
cmp #13
bne JInitSmb3
lda #0
ldx #0
JClearWork:
sta $7600,x
sta $7700,x
inx
bne JClearWork
ldx #7
JMaps:
lda JInitialMaps,x
sta $7400,x
dex
bpl JMaps
ldx JParam
lda JKirbyTracks,x
cpx #0
bne JKirbyTrackReady
ldx KbVariant
beq JKirbyTrackReady
lda #13
JKirbyTrackReady:
sec
sbc #1
sta JParam
lda #0
sta JMode
beq JInitCall
JInitSmb3:
lda #2
sta JMode
JInitCall:
lda JExpectedTag
sta XgAudioCharacter
jsr JCallBridge
lda #0
sta RgAudioRequest
lda #$ff
sta JMode
rts
JRetire:
lda $0145
pha
lda $0162
pha
lda $016a
pha
lda $016c
pha
lda $016d
pha
lda $0179
pha
lda #$e6
sta $0145
lda RgAudioCharacter
cmp #25
bne JRetireCv3
lda #0
sta $016a
lda #$58
sta $016c
lda #$be
sta $016d
lda #$ca
jsr $015a
JRetireCv3:
lda #0
sta $016a
lda #$c3
sta $016c
lda #$bf
sta $016d
lda #$9d
jsr $015a
pla
sta $0179
pla
sta $016d
pla
sta $016c
pla
sta $016a
pla
sta $0162
pla
sta $0145
lda #$e6
sta $5115
rts
JEvents:
.byte 8,9,10,11,9,10,12
JKirbyTracks:
.byte 2,44,19,29,34,35,3,40,12,6,8,13
JInitialMaps:
.byte 0,1,2,3,8,8,8,8
.segment "JUNIVERSAL"
JUniversal:
php
jsr JIsOwner
bcs JUniversalKeep
jsr JMenuOwner
bcs JUniversalKeep
lda GuestNativeEnable
and #15
sta GuestNativeEnable
lda GuestCombinedEnable
and #15
sta GuestCombinedEnable
sta $4015
lda #0
sta XgAudioStatus
sta XgAudioEvent
sta RgAudioRequest
sta $4011
lda #$ff
sta XgAudioCharacter
sta RgAudioCharacter
sta $5117
JUniversalKeep:
plp
lda #$e0
jmp $f063
JIsOwner:
lda OperMode
cmp #1
bne JNotOwner
lda RgAudioCharacter
cmp SelectedCharacter
bne JNotOwner
jsr JType
bcc JNotOwner
cmp XgAudioCharacter
bne JNotOwner
sec
rts
JNotOwner:
clc
rts
JMenuOwner:
lda CrossoverMenuState
cmp #8
bne JNotOwner
lda SoundTestPlaying
cmp #1
bne JNotOwner
lda SoundTestKind
bne JNotOwner
lda SoundTestReserved
cmp RgAudioCharacter
bne JNotOwner
cmp #13
beq JMenuKirby
cmp #17
beq JMenuSmb3
cmp #27
bne JNotOwner
lda FmAlts
and #8
bne JNotOwner
JMenuSmb3:
lda #$f3
bne JMenuTag
JMenuKirby:
lda #$f2
JMenuTag:
cmp XgAudioCharacter
bne JNotOwner
sec
rts
.segment "JSTATUS"
JStatus:
php
pha
txa
pha
tya
pha
tsx
lda $0106,x
sta $0103,x
jsr JIsOwner
bcc JStatusOld
lda XgAudioStatus
bpl JPoll
tsx
lda $0107,x
cmp #$74
bne JPoll
lda $0108,x
cmp #$a5
bne JPoll
lda XgAudioStatus
and #$7f
sta XgAudioStatus
lda #0
sta JParam
lda SelectedCharacter
cmp #13
beq JKirbyPlay
lda #3
bne JPlayMode
JKirbyPlay:
lda #1
JPlayMode:
sta JMode
jsr JCallBridge
tsx
lda GuestMixMask
and #8
ora GuestNativeEnable
sta $0103,x
JPoll:
tsx
lda $0103,x
and #$10
beq JPollOff
lda $4015
and #$10
bne JPollBusy
lda GuestNativeEnable
and #15
sta GuestNativeEnable
lda GuestCombinedEnable
and #15
sta GuestCombinedEnable
JPollOff:
lda $0103,x
and #15
jmp JStatusResult
JPollBusy:
lda $0103,x
ora #$10
jmp JStatusResult
JStatusOld:
tsx
lda $0104,x
pha
plp
lda $0103,x
jsr JLegacyStatus
JStatusResult:
tsx
sta $0103,x
pla
tay
pla
tax
pla
plp
ora #0
jmp JStatusExit
JStatusExit:
pha
txa
pha
tsx
lda $0102,x
sta $0104,x
pla
tax
pla
jmp $ed1a
JLegacyStatus:
pha
lda $7c0b
beq JLegacyOff
lda $4015
and #$10
beq JLegacyEnded
pla
ora #$10
rts
JLegacyEnded:
jsr $9a10
nop
nop
nop
nop
nop
JLegacyOff:
pla
and #15
rts
'''


@lru_cache(None)
def program():
    s=symbols();decl=declarations(s);k=Kirby.program();b=Smb3.program();ks=k['source'];bs=b['source']
    ks=ks.replace('lda #$80\nsta $5115','lda #$e8\nsta $5115')
    ks=ks.replace('lsr a\nora #$80\nsta $5115','lsr a\nclc\nadc #$e8\nsta $5115')
    for pc,target in((0x81d8,'JWrite0X'),(0x81f8,'JWrite4X'),(0x8218,'JWrite8X'),(0x8235,'JWriteCX'),
        (0x8278,'JWrite10'),(0x827d,'JWrite15'),(0x8282,'JWrite15'),(0x83ce,'JWrite12'),(0x83d4,'JWrite13'),
        (0xff23,'JWrite17'),(0xff2a,'JWrite17')):
        row=k['source_heads'][pc];old=f'K{pc:04X}:\n'+row['op'].lower()+' '+Kirby.V1.operand(row)
        ks=one(ks,old,f'K{pc:04X}:\njsr {target}')
    for kind in('Intro','Loop'):
        bs=one(bs,f'B323{kind}Banks:\n.byte '+','.join(['$00']*12),f'B323{kind}Banks:\n.byte '+','.join(['$6f']*12))
    bs=one(bs,'B323WriteApu:\nsta $4000,x\nrts','B323WriteApu:\njmp JWriteAllX')
    bs=one(bs,'B323SelectSample:\nsta B3SampleToken\nrts','B323SelectSample:\njmp JSelectSample')
    samples=sample_layout();oldaddr=[0x80,0xa6,0xaa,0x82,0xb8,0x60,0x6d];tokens=[0,1,2,4,5,7,9]
    extra=Voices.transform(WRITERS)+'JOldAddress:\n.byte '+','.join(f'${x:02x}'for x in oldaddr)+'\n'
    extra+='JNewAddress:\n.byte '+','.join(f'${samples["SMB3"][x]["hardware4012"]:02x}'for x in tokens)+'\n'
    extra+='JTokenBanks:\n.byte '+','.join(f'${samples["SMB3"][x]["bank"]|128:02x}'for x in range(10))+'\n'
    extra+='JCallLo:\n.byte <(KCallInit-1),<(KCallPlay-1),<(JSmb3Start-1),<(JSmb3Tick-1)\n'
    extra+='JCallHi:\n.byte >(KCallInit-1),>(KCallPlay-1),>(JSmb3Start-1),>(JSmb3Tick-1)\n'
    # Source programs may repeat their own field constants; all resolve to
    # the exact existing audio namespace. Components execute only in C108.
    ks,relaxation=Relax.transform(ks,decl,bs,extra)
    source=decl+ks+bs+extra
    first=Kirby.V1.assemble(source,{'KCORE':(0xc000,4096),'B3CORE':(0xcc00,4096),'JWRITERS':(0xd800,4096)})
    sizes={name:len(value)for name,value in first['images'].items()}
    layout={'KCORE':(0xc000,sizes['KCORE']),'B3CORE':(0xc000+sizes['KCORE'],sizes['B3CORE']),
        'JWRITERS':(0xc000+sizes['KCORE']+sizes['B3CORE'],0xd000-0xc000-sizes['KCORE']-sizes['B3CORE'])}
    c=Kirby.V1.assemble(source,layout)
    c['branch_relaxation']=relaxation
    cs=dict(c['symbols']);cs.update(s)
    e=Kirby.V1.assemble(declarations(cs)+E_SOURCE,{'JBRIDGE':(0xfd80,0xfe11-0xfd80)})
    ac=dict(cs);ac.update(e['symbols'])
    a=Kirby.V1.assemble(declarations(ac)+A_SOURCE,{'JENTRY':(0xb800,0x90),'JPRE':(0xb890,0x429),
        'JUNIVERSAL':(0xbcb9,0xa7),'JSTATUS':(0xbd60,0xc000-0xbd60)})
    allsyms=dict(s);allsyms.update(c['symbols']);allsyms.update(e['symbols']);allsyms.update(a['symbols'])
    guard='''.segment "JED"
pha
lda $0145
pha
lda #$e6
sta $0145
sta $5115
jmp JStatus
JEdReturn:
pla
sta $0145
lda #$9d
sta $5115
pla
rts
nop
'''
    ed=Kirby.V1.assemble(declarations(allsyms)+guard,{'JED':(0xed0a,28)})
    assert ed['symbols']['JEdReturn']==0xed1a
    c38='''.segment "JGATE"
cmp #13
beq JHostRelay
cmp #17
beq JHostRelay
jmp JExtraFamily
.segment "JEXTRA"
JExtraFamily:
cmp #27
bne JLegacyFamily
lda FmAlts
and #8
bne JBowserFallback
jmp JHostRelay
.segment "JLEGACY"
JLegacyFamily:
cmp #13
bcc JLegacyDone
cmp #19
lda #3
rol a
JLegacyDone:
plp
rts
.segment "JMAP"
lda #$e6
sta $5115
jmp JEntry
JBowserFallback:
lda #27
jmp JLegacyFamily
.segment "JRELAY"
JHostRelay:
jmp $c0af
'''
    gate=Kirby.V1.assemble(declarations(allsyms)+c38,{'JGATE':(0xcbcd,13),'JEXTRA':(0xc031,14),
        'JLEGACY':(0xc070,14),'JMAP':(0xc0af,14),'JRELAY':(0xcbe2,6)})
    return dict(c=c,a=a,e=e,ed=ed,gate=gate,symbols=allsyms,sample_layout=samples,
                funding=dict(core_bytes=sum(map(len,c['images'].values())),C_limit=0xd000,
                    core_layout=layout,host_bank=102,host_CPU=[0xb800,0xc000],E_banks=[109,110],
                    raw_Kirby_banks=[104,105,106,107,108],SMB3_stream_bank=111))


def parent():
    raw=ROM.read_bytes();assert H(raw)==PARENT,('Expected exact current75bf',H(raw));return raw


def construction(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    image=bytearray(raw);journal=plan()
    for row in journal:
        at=row['offset'];assert raw[at:at+len(row['before'])]==row['before'],('Source preimage',row['role'],row['bank'],hex(row['PC']))
        image[at:at+len(row['after'])]=row['after']
    image=bytes(image)
    assert image[:16]==raw[:16]and image[16+128*8192:]==raw[16+128*8192:]
    for bank in(100,101,115,119,120,125,127):
        at=off(bank,0xa000);assert image[at:at+8192]==raw[at:at+8192],('Protected full bank',bank)
    for row in Chip.plan():
        at=row['offset'];assert image[at:at+len(row['after'])]==raw[at:at+len(row['after'])],('Protected Chip journal',row['role'])
    assert image[off(63,0xb448):off(63,0xb5df)]==raw[off(63,0xb448):off(63,0xb5df)]
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image,journal


def compose(raw):return construction(raw)[0]
def inverse(image):
    image=bytes(image);raw=bytearray(image)
    for row in plan():
        at=row['offset'];assert image[at:at+len(row['after'])]==row['after'],row['role']
        raw[at:at+len(row['before'])]=row['before']
    raw=bytes(raw);assert H(raw)==PARENT and compose(raw)==image
    return raw


@lru_cache(None)
def authority():
    assert H(REVIEW.read_bytes())==REVIEW_SHA
    q=json.loads(REVIEW.read_bytes());assert q['passed']and q['parent_SHA256']==PARENT
    for name,digest in q['bindings'].items():
        p=Path(name);p=p if p.is_absolute()else ROOT/p
        assert H(p.read_bytes())==digest,('Changed source funding input',name)
    return q


def selectors():
    q=authority();values=[None]*252
    for record in q['records']:
        for use in record['uses']:
            values[63*use['table']+(use['family']-6)*7+use['role']]=record['id']
    assert None not in values
    result=bytes(values);assert H(result)==q['exact252_selectors_SHA256']
    return result


def descriptor_table():
    q=authority();roots=[row['root']for row in q['records']]
    result=bytes(b for b,pc in roots)+bytes(pc&255 for b,pc in roots)+bytes(pc>>8 for b,pc in roots)
    assert H(result)==q['exact66_current_descriptor_table_SHA256']
    return result


def source_music(at,size):
    bank=(at-16)//8192;pc=0xa000+((at-16)&8191)
    return Chip.retired_music_preimage(bank,pc,size)


@lru_cache(None)
def plan():
    q=authority();p=program();rows=[]
    def add(bank,pc,before,after,role):
        before,after=bytes(before),bytes(after);assert len(before)==len(after)
        if before!=after:rows.append(dict(bank=bank,PC=pc,offset=off(bank,pc),before=before,after=after,role=role))
    records={row['id']:row for row in q['records']}
    # Every encoded input is snapshotted from retained authenticated source
    # BEFORE any target write. Relocation never recompresses a live stream.
    blobs={}
    for identity,row in records.items():
        a,z=row['span'];blob=source_music(a,z-a);assert H(blob)==row['SHA256'],identity
        blobs[identity]=blob
    desc=bytearray(descriptor_table())
    for placement in q['packing']['placements']:
        identity=placement['id'];a,z=placement['new_span'];blob=blobs[identity]
        assert len(blob)==z-a and H(blob)==placement['SHA256']
        before=source_music(a,len(blob));bank=(a-16)//8192;pc=0xa000+((a-16)&8191)
        add(bank,pc,before,blob,f'Live legacy record {identity}')
        bank,pc=placement['new_root'];desc[identity]=bank;desc[66+identity]=pc&255;desc[132+identity]=pc>>8
    add(38,0xc0fc,descriptor_table(),desc,'54 live source descriptor roots')
    raw,_=Kirby.V1.source();payload=raw[128:];assert len(payload)==36864
    images={bank:bytearray(b'\xff'*8192)for bank in range(104,112)}
    for index,bank in enumerate(range(104,108)):images[bank][:]=payload[8192*index:8192*(index+1)]
    images[108][0x1000:]=payload[0x8000:]
    for name,code in p['c']['images'].items():
        pc=p['c']['instructions'][next(i for i,r in enumerate(p['c']['instructions'])if r['segment']==name)]['pc']
        images[108][pc&8191:(pc&8191)+len(code)]=code
    original_E=ROM.read_bytes()[off(127,0xe000):off(127,0xe000)+8192]
    # Fixed E is source-closed and unchanged by all post-December4 components.
    # Its exact current bytes are rebound by every construction's75bf input.
    review=json.loads((ROOT/'docs/qa/kirby-dmc-review-1211.json').read_bytes())
    assert H(original_E)==review['stages']['typed_E_clone_review']['exact_current_E127_SHA256']
    for bank in E_BANKS:
        clone=bytearray(original_E)
        for row in p['sample_layout']['SMB3'].values():
            if row['bank']==bank:clone[row['CPU']&8191:(row['CPU']&8191)+row['bytes']]=row['data']
        row=p['sample_layout']['Kirby']
        if row['bank']==bank:clone[row['CPU']&8191:(row['CPU']&8191)+row['bytes']]=row['data']
        bridge=p['e']['images']['JBRIDGE'];clone[0x1d80:0x1d80+len(bridge)]=bridge
        ed=p['ed']['images']['JED'];clone[0xd0a:0xd0a+len(ed)]=ed
        assert clone[0x1062]==0xe0;clone[0x1062]=0xe6
        assert clone[0x1069:0x106c]==bytes.fromhex('20eca4')
        clone[0x1069:0x106c]=b'\x20'+p['symbols']['JFinish'].to_bytes(2,'little')
        assert clone[0x1ffa:]==original_E[0x1ffa:]
        images[bank][:]=clone
    pool=Smb3.inputs()[3];assert len(pool)==7706;images[111][:len(pool)]=pool
    for bank,image in images.items():
        add(bank,0xa000,source_music(off(bank,0xa000),8192),image,f'Joint native bank {bank}')
    for name,code in p['a']['images'].items():
        pc=p['a']['instructions'][next(i for i,r in enumerate(p['a']['instructions'])if r['segment']==name)]['pc']
        add(102,pc,source_music(off(102,pc),len(code)),code,name)
    sel=selectors()
    originals={'JGATE':bytes.fromhex('c90d9007f00fc913a9032a2860'),
        'JRELAY':bytes.fromhex('186de95f2860')}
    for name,code in p['gate']['images'].items():
        pc=p['gate']['instructions'][next(i for i,r in enumerate(p['gate']['instructions'])if r['segment']==name)]['pc']
        before=originals[name][:len(code)]if name in originals else sel[pc-0xc000:pc-0xc000+len(code)]
        add(38,pc,before,code,name)
    rows.sort(key=lambda row:row['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:])), 'Overlapping source journal'
    return tuple(rows)


def describe(raw):
    p=program();image,journal=construction(raw);assert inverse(image)==bytes(raw)
    return dict(parent_SHA256=H(raw),candidate_SHA256=H(image),planned_parent=PARENT,source_only=True,ROM_files=0,Mesen=False,
        funding=p['funding'],symbols=p['symbols'],assembled={section:{name:len(code)for name,code in p[section]['images'].items()}
            for section in('c','a','e','ed','gate')},host_qualified=False,inverse_exact=True,
        journal=[dict(bank=r['bank'],PC=r['PC'],offset=r['offset'],bytes=len(r['after']),role=r['role'],before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in journal])


if __name__=='__main__':
    result=describe(parent());OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('KIRBY_SMB3_HOST_CONSTRUCTION '+json.dumps({k:result[k]for k in('parent_SHA256','candidate_SHA256','funding','assembled','inverse_exact','host_qualified')},separators=(',',':')),flush=True)
