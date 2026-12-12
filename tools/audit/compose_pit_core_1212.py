"""Compact music-only interpreter for the supplied Rev 1 Kid Icarus score.

The controller dispatch, SFX and RNG are not needed to interpret the music.
Keep the original order of channel updates, rests, repeat counters, envelope
phase and late loop restart. Relink only the score intervals used by the
admitted requests. Never serialize score or assembled ROM bytes.
"""
from functools import lru_cache
from pathlib import Path
import json
import profile_pit_music_1212 as Profile
import compose_pit_ingress_1212 as Gate

S,Area=Profile.S,Gate.Area
ROOT,H,ROM,off,PARENT=Area.ROOT,Area.H,Area.ROM,Area.off,Gate.PARENT
Prior=Area.Fast.Prior
Joint=Prior.Joint
NAMES=('PIT','GB PIT')
ROLES=Area.ROLES
TRACKS=((1,2,4,8,32),(2,4,8,64,16))
SONGS=sorted(set().union(*TRACKS))
assert all(len(set(t))==5 for t in TRACKS) and all(x!=y for x,y in zip(*TRACKS))
SLOTS={'PI_TABLES':(0xc225,219),'PI_PLAYER':(0xd500,2816)}
PROFILE=ROOT/'docs/qa/pit-music-profile-1212.json'
OUT=ROOT/'build/pit-music-core-1212/receipt.json'


def emit(data):
    return '.byte '+','.join(map(str,data))+'\n'


def source():
    raw=S.SOURCE.read_bytes()
    assert H(raw)==S.PIN
    return S.Memory(raw)


@lru_cache(None)
def score():
    doc=json.loads(PROFILE.read_bytes())
    assert doc['passed'] and doc['source']==S.PIN and doc['script']==H(Path(Profile.__file__).read_bytes())
    m=source()
    tables=''' 
.segment "PI_TABLES"
PiPitch:
'''+emit(m[0xaafa:0xab80])+'PiLength:\n'+emit(m[0xab86:0xaba9])+'PiNoise:\n'+emit(m[0xa100:0xa10a])
    roots=[m[i]+256*m[i+1]for i in range(0xac64,0xac6a,2)]
    tables+='PiCurve:\n'+emit([0]+[r-roots[0] for r in roots])+'PiEnvelope:\n'+emit(m[roots[0]:0xac88])
    streams=''
    head='PiHeaders:\n'
    rows={}
    for index,k in enumerate(SONGS):
        i=k.bit_length()-1
        r=doc['rows'][i]
        assert (r['queue'],r['mask'])==(0x385,k) and r['repeat'][1]>700
        assert str(0xa999)not in r['data']
        ((lo,hi),)=r['data'][str(0xa9a4)]
        base=0xac88+m[0xabab+7-i]
        fields=m[base:base+13]
        assert fields[1]==255 and fields[3]<=3 and fields[4]<=3
        # Resolve each request's original pulse timbres once at link time.
        target=0xabd7+(7-i)*2
        entry=m[target]+256*m[target+1]
        assert m[entry]==0x4c
        duty=m[entry+1]+256*m[entry+2]
        assert duty in (0xac3f,0xac58,0xac5e)
        timbre=[m[duty+1],m[duty+1] if duty==0xac3f else m[duty+3]]
        head+=emit(timbre+fields[:5])
        streams+=f'PiStream{k}:\n'+emit(m[lo:hi])
        for j in (5,7,9,11):
            ptr=fields[j]+256*fields[j+1]
            assert not ptr or lo<=ptr<hi
            head+=f'.word PiStream{k}+{ptr-lo}\n' if ptr else '.word 0\n'
        rows[k]=dict(original=lo,size=hi-lo,header=index*15,repeat=r['repeat'],frames=r['frames'])
    return tables,head+streams,rows


# Private state follows the original $03xx offsets for lockstep comparison.
# Only the two-byte stream pointer borrows zero page, for the duration of
# an advancing frame. The C banking wrapper runs entirely from A102.
PLAYER='''
.segment "PI_PLAYER"
PiCold:
ldx #$60
lda #0
PiClear:
sta $7400,x
dex
bpl PiClear
lda JParam
sta $7450
lda #2
sta $744f
rts

PiTick:
lda #$c0
sta $4017
lda $e6
pha
lda $e7
pha
jsr PiStep
pla
sta $e7
pla
sta $e6
rts

PiStep:
lda $744f
beq PiRun
cmp #2
bne PiRestart
ldx #0
lda #$10
jsr PiWrite
ldx #4
jsr PiWrite
ldx #12
jsr PiWrite
ldx #8
lda #0
jsr PiWrite
ldx #17
jsr $f641
PiRestart:
ldx $7450
lda PiHeaders,x
sta $7428
lda PiHeaders+1,x
sta $7429
ldy #0
PiHeaderCopy:
lda PiHeaders+2,x
sta $742b,y
inx
iny
cpy #13
bne PiHeaderCopy
lda #0
sta $744f
ldx #3
PiStartVoice:
sta $7438,x
lda #1
sta $7440,x
lda #0
dex
bpl PiStartVoice
lda #$7f
sta $7444
sta $7445
PiRun:
ldx #1
PiAttack:
lda $7440,x
cmp #1
bne PiNextAttack
sta $745b,x
PiNextAttack:
dex
bpl PiAttack
inx
PiChannel:
stx $7448
txa
asl a
tay
lda $7431,y
beq PiNext
dec $7440,x
bne PiNext
sta $e7
lda $7430,y
sta $e6
PiCommand:
jsr PiByte
beq PiEnd
tay
cmp #$ff
beq PiRepeat
cmp #$c0
bcc PiDuration
and #$3f
sta $7424,x
dec $7424,x
lda $7438,x
sta $743c,x
jmp PiCommand
PiRepeat:
lda $7424,x
beq PiCommand
dec $7424,x
lda $743c,x
sta $7438,x
jmp PiCommand
PiEnd:
lda #1
sta $744f
rts
PiByte:
ldy $7438,x
inc $7438,x
lda ($e6),y
rts
PiNext:
inx
cpx #4
bne PiChannel
ldx #0
jsr PiPulse
inx
jmp PiPulse
PiDuration:
and #$b0
cmp #$b0
bne PiNote
tya
and #15
clc
adc $742b
tay
lda PiLength,y
sta $7420,x
cpx #2
bne PiReadNote
tay
lda $742d
and #15
bne PiTriangle
lda $742d
beq PiLinear
lda #$ff
bne PiTriangle
PiLinear:
tya
sec
sbc #1
asl a
asl a
cmp #60
bcc PiTriangle
lda #60
PiTriangle:
sta $742a
PiReadNote:
jsr PiByte
tay
PiNote:
cpx #3
beq PiPercussion
txa
asl a
asl a
tax
lda PiPitch+1,y
beq PiRest
sta $7400,x
lda PiPitch,y
ora #8
sta $7401,x
ldy $7448
lda $7428,y
jmp PiVolume
PiRest:
cpx #8
beq PiVolume
lda #$10
PiVolume:
ldy $7448
sta $745d,y
cpy #2
beq PiOpen
lda $742e,y
bne PiFrequency
lda $745d,y
PiOpen:
jsr PiWrite
PiFrequency:
lda $7400,x
inx
inx
jsr PiWrite
dex
dex
lda $7401,x
inx
inx
inx
jsr PiWrite
dex
dex
ldy $7448
lda $7444,y
jsr PiWrite
ldx $7448
PiReload:
lda $7420,x
sta $7440,x
jmp PiNext
PiPercussion:
ldx #12
lda PiNoise,y
jsr PiWrite
ldx #14
lda PiNoise+1,y
jsr PiWrite
inx
lda PiNoise+2,y
jsr PiWrite
ldx #3
bne PiReload

PiPulse:
lda $742e,x
beq PiDone
tay
lda $745d,x
cmp #16
bne PiCurveStep
inc $745b,x
jmp PiEmit
PiCurveStep:
lda PiCurve,y
clc
adc $745b,x
tay
lda PiEnvelope,y
cmp #$ff
beq PiHold
sta $7449
inc $745b,x
lda $7428,x
and #$f0
ora $7449
jmp PiEmit
PiHold:
lda $7428,x
PiEmit:
cpx #0
beq PiWrite
ldx #4
jsr PiWrite
ldx #1
PiDone:
rts

PiWrite:
sta GuestNativeApu,x
cpx #12
bcc PiOut
pha
lda GuestMixMask
and #8
bne PiMasked
pla
PiOut:
sta $4000,x
sta GuestApuLast,x
pha
lda #0
sta GuestNativeDirty,x
pla
rts
PiMasked:
lda #1
sta GuestNativeDirty,x
pla
rts
'''


@lru_cache(None)
def program():
    tables,streams,rows=score()
    declarations=Joint.declarations(Area.program()['symbols'])
    asm=Joint.Kirby.V1.assemble(declarations+tables+PLAYER+streams,SLOTS)
    return dict(asm,rows=rows)


def plan():
    rows=[]
    for seg,blob in program()['images'].items():
        pc=SLOTS[seg][0]
        assert len(blob)<=SLOTS[seg][1]
        before=Area.Core.preimage(46,pc,len(blob))
        rows.append(dict(role=seg,bank=46,PC=pc,offset=off(46,pc),before=before,after=bytes(blob)))
    return tuple(rows)


if __name__=='__main__':
    raw=Gate.parent()
    print({k:len(v)for k,v in program()['images'].items()})
    print(H(Prior.apply(raw,plan())))
