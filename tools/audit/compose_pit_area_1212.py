"""Add two five-area Pit playlists to the current joint MMC5 host."""
from functools import lru_cache
import compose_pit_core_1212 as Core
import compose_pit_ingress_menu_1212 as Menu

Gate,Prior,Joint=Core.Gate,Core.Prior,Core.Joint
Area,ROOT,ROM,H,off,PARENT=Core.Area,Core.ROOT,Core.ROM,Core.H,Core.off,Core.PARENT
NAMES,ROLES,TRACKS,one=Core.NAMES,Core.ROLES,Core.TRACKS,Prior.one
INIT='''
JInitPi:
ldx JParam
lda XgAudioSelection
beq JPiIndex
txa
clc
adc #5
tax
JPiIndex:
lda JPiHeaders,x
sta JParam
lda #10
sta JMode
jsr JPiBridge
jmp JInitDone
JPiBridge:
tya
pha
lda CurrentBankC
pha
lda #$ae
sta $5116
lda JMode
cmp #10
bne JPiTick
jsr PiCold
jmp JPiReturn
JPiTick:
jsr PiTick
JPiReturn:
pla
sta $5116
pla
tay
rts
JPiHeaders:
'''
# Raw 6 also serves as the common SFX browser's legacy proxy. Only actual
# area requests can acquire the driver. Preserve legacy Star, intro, stop
# and event routing, including a zero queue after an event.
PRE='''
JPiPre:
lda OperMode
cmp #1
bne JPiFallback
lda CrossoverMenuState
cmp #8
bne JPiGame
lda SoundTestKind
bne JPiFallback
JPiGame:
lda PitVariant
cmp #2
bcs JPiFallback
lda EventMusicQueue
bne JPiFallback
lda AreaMusicQueue
beq JPiContinue
cmp #$20
bcs JPiFallback
sec
sbc #1
and AreaMusicQueue
bne JPiFallback
jmp JPre
JPiContinue:
lda XgAudioCharacter
cmp #$f6
bne JPaOldCall
jmp JPre
JPiFallback:
lda XgAudioCharacter
cmp #$f6
beq JPaRelease
jmp JPaOldCall
'''
MENU='''
JPiMenu:
lda PitVariant
cmp XgAudioSelection
bne JPaMenuReject
lda #$f6
jmp JMenuTag
'''


@lru_cache(None)
def program():
    base=Area.program()
    sy=dict(base['symbols'])
    keys=('PiCold','PiTick','PiWrite')
    sy.update({k:Core.program()['symbols'][k] for k in keys})
    w=Joint.Old.T.W
    sy['PitVariant']=w.address(w.Symbols.bundle(),'PitVariant')
    assert sy['PitVariant']==0x5fe0
    a=base['sources']['a']
    a=one(a,'JDwNotType:\ncmp #18','''JDwNotType:
cmp #6
bne JPaType
lda #$f6
sec
rts
JPaType:
cmp #18''')
    a=one(a,'cmp #18\nbne JReady\nlda VvVariant\ncmp XgAudioSelection','''cmp #6
bne JPaIdentity
lda PitVariant
jmp JCheckSelection
JPaIdentity:
cmp #18
bne JReady
lda VvVariant
JCheckSelection:
cmp XgAudioSelection''')
    a=one(a,'sta RgAudioCharacter\ncmp #18\nbne JPaOriginalE\nlda VvVariant','''sta RgAudioCharacter
cmp #6
bne JPaCheckE
lda PitVariant
jmp JSetSelection
JPaCheckE:
cmp #18
bne JPaOriginalE
lda VvVariant
JSetSelection:''')
    a=one(a,'JInitSmb3:\ncmp #18','JInitSmb3:\ncmp #6\nbne JPaInitCheck\njmp JInitPi\nJPaInitCheck:\ncmp #18')
    headers=Core.emit([Core.program()['rows'][k]['header']for row in TRACKS for k in row])
    a=one(a,'JDwMenuCheck:',INIT+headers+'JDwMenuCheck:')
    a=one(a,'JDwPlay:\nlda #7\nsta JMode\njsr JDwCallBridge\njmp JPlayReturn','JDwPlay:\njmp JPiOrDw')
    a=one(a,'JDwMenuCheck:','''JPiOrDw:
cmp #6
beq JPiPlay
lda #7
sta JMode
jsr JDwCallBridge
jmp JPlayReturn
JPiPlay:
lda #11
sta JMode
jsr JPiBridge
jmp JPlayReturn
JDwMenuCheck:''')
    a=one(a,'JPaPre:\nlda VvVariant','''JPaPre:
lda SelectedCharacter
cmp #6
beq JPiPre
lda VvVariant''')
    a=one(a,'bne JPaOldCall\nlda #0\nsta XgAudioStatus','bne JPaOldCall\nJPaRelease:\nlda #0\nsta XgAudioStatus')
    a=a.replace('bne JPaOldCall','bne JPaRouteOld')
    a=one(a,'JPaOldCall:\nlda $0145','JPaRouteOld:\njmp JPaOldCall\n'+PRE+'JPaOldCall:\nlda $0145')
    a=one(a,'lda #18\nsta $016a','lda SelectedCharacter\nsta $016a')
    a=one(a,'JPaLegacy:\nlda VvVariant','JPaLegacy:\nlda SelectedCharacter\ncmp #6\nbeq JPaOther\nlda VvVariant')
    a=one(a,'JPaMenuOther:\ncmp #12',MENU+'JPaMenuOther:\ncmp #6\nbeq JPiMenu\ncmp #12')
    asm=Joint.Kirby.V1.assemble(Joint.declarations(sy)+a,Prior.SLOTS)
    for k in ('JEntry','JPre','JStatus','JUniversal','JPaPre'):
        assert asm['symbols'][k]==sy[k]
    sy.update(asm['symbols'])
    return dict(base,symbols=sy,a=asm,sources=dict(base['sources'],a=a))


@lru_cache(None)
def host_rows():
    rows=[]
    for k,blob in program()['a']['images'].items():
        pc,cap=Prior.SLOTS[k]
        prev=Area.program()['a']['images'][k]
        oldsize=len(Prior.program()['a']['images'][k])
        assert len(prev)<=oldsize and len(blob)<=cap
        before=bytes(prev).ljust(oldsize,b'\xea')
        if len(before)<len(blob):
            before+=Joint.source_music(off(102,pc)+len(before),len(blob)-len(before))
        after=bytes(blob).ljust(len(before),b'\xea')
        if before!=after:rows.append(dict(role=k,bank=102,PC=pc,offset=off(102,pc),before=before,after=after))
    return tuple(rows)


@lru_cache(None)
def changes():
    rows=sorted((*host_rows(),*Core.plan(),*Menu.program()['records'],
                 dict(bank=38,PC=0xdfe8,offset=off(38,0xdfe8),before=Gate.OLD,after=Gate.NEW,role='Resident ingress')),
                key=lambda r:r['offset'])
    assert all(a['offset']+len(a['before'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return tuple(rows)


@lru_cache(None)
def compose(raw):
    assert H(raw)==PARENT
    assert Gate.apply(raw)==Prior.apply(raw,Gate.plan(raw))
    assert Menu.plan(raw)==Menu.program()['records']
    return Prior.apply(raw,changes())


def inverse(image):
    raw=Prior.apply(image,changes(),True)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


if __name__=='__main__':
    print({k:len(b)for k,b in program()['a']['images'].items()},flush=True)
    raw=parent()
    image=compose(raw)
    assert inverse(image)==raw
    print(H(image))
