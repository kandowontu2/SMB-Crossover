"""Mount the seven admitted area requests on the delivered MMC5 music host.

The raw-18 ingress precedes the compressed player. Other families retain the
same C38 decision tree. Only the old Parodius dispatcher uses JPaPre.
"""
from functools import lru_cache
import json
import compose_parodius_core_1212 as Core
import compose_shared_parodius_music_v3_1204 as Old
import compose_darkwing_joint_host_v3_1211 as Base

ROOT,H,ROM,PARENT,off=Core.ROOT,Core.H,Core.ROM,Core.PARENT,Core.off
Joint=Base.Joint
OUT=ROOT/'build/pa-host-1212/receipt.json'
NAMES=('OCTOPUS','TWINBEE','PENTAROU')
ROLES=('ground','water','underground','castle','bonus')
TRACKS=tuple((v,0x5e,0x72,0x6a,0x7a) for v in (0x52,0x56,0x5a))
SLOTS={'JENTRY':(0xb800,0x90),'JPRE':(0xb890,0x429),'JUNIVERSAL':(0xbcb9,0xa7),
       'JSTATUS':(0xbd60,0x100),'JPA':(0xbe60,0x1a0)}


def one(text,a,b):
    assert text.count(a)==1,(a,text.count(a))
    return text.replace(a,b,1)


# Unsupported bits go to the original family score. Empty queue means
# continue the active owner, including a previous fallback such as star.
PRE='''
.segment "JPA"
JPaPre:
lda VvVariant
beq JPaFallback
cmp #4
bcs JPaFallback
lda OperMode
cmp #1
bne JPaFallback
lda EventMusicQueue
bne JPaFallback
lda AreaMusicQueue
beq JPaContinue
cmp #$20
bcs JPaFallback
tax
dex
stx JParam
and JParam
bne JPaFallback
jmp JPre
JPaContinue:
lda XgAudioCharacter
cmp #$f0
bne JPaOldCall
jmp JPre
JPaFallback:
lda XgAudioCharacter
cmp #$f0
bne JPaOldCall
lda #0
sta XgAudioStatus
sta XgAudioEvent
sta RgAudioRequest
sta GuestNativeEnable
lda GuestMixMask
and #8
sta GuestCombinedEnable
sta $4015
lda #0
sta $4011
lda #$ff
sta $5117
sta RgAudioCharacter
sta XgAudioCharacter
JPaOldCall:
'''
# Keep all foreground operands around the legacy player. Its Gradius tail
# expects the two return bytes placed by the SFC, even on a zero queue.
LEGACY='''
JPaLegacy:
lda VvVariant
bne JPaOther
lda #0
sta $016c
lda #$a0
sta $016d
lda #$fa
jmp $fe2c
JPaOther:
jmp $99fe
JPaVariantOwner:
cmp #$f0
bne JPaOwnerOK
lda VvVariant
cmp XgAudioSelection
bne JPaNo
JPaOwnerOK:
sec
rts
JPaNo:
clc
rts
JPaMenuOther:
cmp #12
beq JPaMenuDw
cmp #18
bne JPaMenuReject
lda VvVariant
beq JPaMenuReject
cmp #4
bcs JPaMenuReject
lda #$f0
jmp JMenuTag
JPaMenuReject:
jmp JNotOwner
JPaMenuDw:
jmp JDwMenuCheck
JPaPlayChoice:
cmp #22
bne JPaMaybe
jmp JFfPlay
JPaMaybe:
cmp #18
beq JPaPlay
lda #3
jmp JPlayMode
JPaPlay:
lda #9
sta JMode
jsr JPaCallBridge
jmp JPlayReturn
'''
INIT='''
JInitPa:
ldx JParam
bne JPaArea
ldx XgAudioSelection
lda JPaGround-1,x
jmp JPaRequest
JPaArea:
lda JPaOthers-1,x
JPaRequest:
sta JParam
lda #8
sta JMode
jsr JPaCallBridge
jmp JInitDone
JPaGround:
.byte $52,$56,$5a
JPaOthers:
.byte $5e,$72,$6a,$7a
'''


@lru_cache(None)
def program():
    base=Base.program()
    w=Joint.Old.T.W
    b=w.Symbols.bundle()
    symbols=dict(base['symbols'])
    for key in ('VvVariant','XgAudioSelection','CurrentBank','CurrentBankC'):
        symbols[key]=w.address(b,key)
    core=Core.program()
    symbols.update(JPaCallBridge=0xf6b5,JPaCoreReturn=0xf6c1)
    a=one(base['sources']['a'],'$04,$06,$06,$07,$0b','$04,$06,$09,$07,$0b')
    a=one(a,'JDwNotType:\nclc\nrts','''JDwNotType:
cmp #18
bne JPaInvalid
lda VvVariant
beq JPaInvalid
cmp #4
bcs JPaInvalid
lda #$f0
sec
rts
JPaInvalid:
clc
rts''')
    a=one(a,'cmp SelectedCharacter\nbne JAcquire\njmp JReady','''cmp SelectedCharacter
bne JAcquire
cmp #18
bne JPaReady
lda VvVariant
cmp XgAudioSelection
bne JAcquire
JPaReady:
jmp JReady''')
    a=one(a,'sta RgAudioCharacter\nlda #$ed\nsta $5117','''sta RgAudioCharacter
cmp #18
bne JPaOriginalE
lda VvVariant
sta XgAudioSelection
lda #$ab
bne JPaCommitBank
JPaOriginalE:
lda #$ed
JPaCommitBank:
sta $5117''')
    a=one(a,'JInitSmb3:\ncmp #22','JInitSmb3:\ncmp #18\nbeq JInitPa\ncmp #22')
    a=one(a,'JDwMenuCheck:',INIT+'JDwMenuCheck:')
    a=one(a,'cmp #12\nbne JNotOwner\njmp JDwMenuCheck','jmp JPaMenuOther')
    check='cmp XgAudioCharacter\nbne JNotOwner\nsec\nrts'
    assert a.count(check)==2
    a=a.replace(check,'cmp XgAudioCharacter\nbne JNotOwner\njmp JPaVariantOwner')
    a=one(a,'cmp #22\nbeq JFfPlay\nlda #3\nbne JPlayMode','jmp JPaPlayChoice')
    env=Old.PRE_ENVELOPE.split('OM26PreEnvelope:\n')[1]
    env=one(env,'lda #$aa','lda #$e6')
    env=one(env,'lda #$12\nsta $016c\nlda #$b8','lda #<JPaLegacy\nsta $016c\nlda #>JPaLegacy')
    env=one(env,'lda #$e7','lda #$e6')
    a+=PRE+env+LEGACY
    assembled=Joint.Kirby.V1.assemble(Joint.declarations(symbols)+a,SLOTS)
    for k in ('JEntry','JPre','JUniversal','JStatus'):
        assert assembled['symbols'][k]==base['symbols'][k]
    symbols.update(assembled['symbols'])
    assert symbols['JPaPre']==0xbe60
    p=dict(base)
    p.update(a=assembled,symbols=symbols,sources=dict(base['sources'],a=a),pa=core)
    return p


@lru_cache(None)
def host_rows():
    rows=[]
    p=program()
    def add(bank,pc,old,new,role):
        assert len(old)==len(new)
        if old!=new:rows.append(dict(bank=bank,PC=pc,offset=off(bank,pc),role=role,before=bytes(old),after=bytes(new)))
    for seg,blob in p['a']['images'].items():
        pc,cap=SLOTS[seg]
        assert len(blob)<=cap
        prior=bytearray(Base.program()['a']['images'].get(seg,b''))
        if seg=='JPRE':
            i=Base.program()['symbols']['JDwTracks']+2-pc
            assert prior[i]==6
            prior[i]=9
        if len(prior)<len(blob):
            prior.extend(Joint.source_music(off(102,pc)+len(prior),len(blob)-len(prior)))
        add(102,pc,prior[:len(blob)],blob,seg)
    old=bytes.fromhex('48ad450148a9b38d45018d15514c00b4688d4501a99d8d15516860ea')
    new=bytes.fromhex('48ad450148a9e68d45018d15514c60bd688d4501a99d8d15516860ea')
    add(43,0xed0a,old,new,'Joint status and return ABI')
    add(43,0xf062,[0xaa],[0xe6],'Joint owner at NMI')
    return tuple(rows)


def apply(raw,rows,reverse=False):
    image=bytearray(raw)
    for r in rows:
        a=r['offset']
        old,new=r['before'],r['after']
        if reverse:old,new=new,old
        assert image[a:a+len(old)]==old,(r['role'],r['bank'],hex(r['PC']),reverse)
        image[a:a+len(new)]=new
    return bytes(image)


@lru_cache(None)
def ingress():
    return tuple(dict(bank=38,PC=pc,offset=off(38,pc),role='Raw18 pre-dispatch',before=before,after=after)
                 for pc,before,after in ((0xdff0,b'\xaa',b'\xe6'),(0xdff5,b'\x30\xbd',b'\x60\xbe')))


@lru_cache(None)
def plan(raw):
    assert H(raw)==PARENT
    rows=sorted((*host_rows(),*ingress(),*Core.plan(raw)),key=lambda r:r['offset'])
    assert all(a['offset']+len(a['before'])<=b['offset'] for a,b in zip(rows,rows[1:]))
    for r in rows:
        a=r['offset']
        assert raw[a:a+len(r['before'])]==r['before'],r['role']
    return tuple(rows)


def compose(raw):
    raw=bytes(raw)
    return apply(raw,plan(raw))


def inverse(image):
    raw=Core.inverse(apply(image,host_rows()+ingress(),True))
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


if __name__=='__main__':
    raw=parent()
    Core.Adapter.baseline(raw)
    image=compose(raw)
    assert inverse(image)==raw
    for bank,pc,size in ((43,0xf140,1281),(109,0xfd80,145),(110,0xfd80,145),
                         (126,0x8000,68),(29,0xa920,13),(29,0xa4fd,3)):
        a=off(bank,pc)
        assert raw[a:a+size]==image[a:a+size]
    for bank in (43,109,110,119,120,125,127):
        a=off(bank,0xfffa)
        assert raw[a:a+6]==image[a:a+6]
    a=off(43,0xed0a)
    b=off(109,0xed0a)
    assert image[a:a+28]==raw[b:b+28]
    assert raw[:16]==image[:16] and raw[16+1048576:]==image[16+1048576:]
    q=dict(passed=True,source_only=True,parent_SHA256=PARENT,candidate_SHA256=H(image),
           inverse_exact=True,ROM_files=0,driver=Core.AUTHORITY_SHA,
           tracks=dict(zip(NAMES,TRACKS)),roles=ROLES,
           changed=sum(a!=b for a,b in zip(raw,image)),mapper=5,
           journal=[dict(bank=r['bank'],pc=r['PC'],size=len(r['after']),role=r['role'],
                         before=H(r['before']),after=H(r['after'])) for r in plan(raw)])
    OUT.parent.mkdir(exist_ok=True,parents=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Checked source',q['candidate_SHA256'],q['changed'],len(q['journal']))
