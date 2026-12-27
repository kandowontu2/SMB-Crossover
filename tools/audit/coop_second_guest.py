"""Generate private second-player poses from the existing guest atlas."""
from pathlib import Path
import re

def records():
    source=Path('src/megaman_metasprites.inc').read_text()
    banks=[int(x,16) for x in re.findall(r'\$(..)',source.split('MegaManSpriteBanks:')[1].splitlines()[1])]
    result=bytearray()
    for form,base in [('HAIR',0),('HELMET',16)]:
        for pose,i in [('STAND',0),('WALK1',1),('WALK2',2),('WALK3',3),('JUMP',10),('SHOOT',5),('JUMPSHOOT',11)]:
            body=source.split(f'MmMM_{form}_{pose}Right:',1)[1].split('MetaspriteData',1)[0]
            pieces=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
            assert len(pieces)==int(body.splitlines()[1].split()[1])//4
            record=bytearray([banks[base+i],len(pieces)])
            for t,a,y,x in pieces:
                tile,attr=int(t,16),int(a,16)
                assert attr&0x3c==0 and tile<64 and 0<=int(y)<64
                assert int(y)+8<64
                record.extend((tile|(attr&192),(int(y)+8)|((attr&3)<<6),int(x)&255))
            assert len(record)<=32
            result.extend(record.ljust(32,b'\0'))
    return result

GUEST="""
lda $013c
bne @next
lda $0768
lsr a
bcc @next
jsr @mega
next:
sta $016a
lda #$70
sta $016c
lda #$a9
sta $016d
lda #$ed
jmp $015a
mega:
ldx #$00
lda $5d9f
beq @ground
ldx #$04
bne @attack
ground:
lda $dd
and #$03
beq @attack
lda $5da3
lsr a
lsr a
and #$03
bne @walking
lda #$02
walking:
tax
attack:
bit $dd
bvc @form
ldx #$05
lda $5d9f
beq @form
inx
form:
ldy $0768
cpy #$03
bne @buster
lda $ab42,x
sta $09
lda $ab49,x
sta $0a
jmp @header
buster:
jsr $ab50
header:
ldy #$00
lda ($09),y
cmp $014e
beq @start
publish:
sta $014e
sty $73e7
inc $0146
start:
"""

POINTER="""
txa
ldx $5daa
beq @pointer
clc
adc #$07
pointer:
clc
adc #$04
ldx #$a9
cmp #$08
bcc @low
inx
cmp #$10
bcc @low
inx
low:
stx $0a
asl a
asl a
asl a
asl a
asl a
sta $09
rts
"""

GUEST+="""
iny
lda ($09),y
sta $5dbc
iny
ldx #$10
scan:
lda $0200,x
cmp #$f0
bcs @part
seek:
txa
clc
adc #$04
tax
bne @scan
rts
part:
lda ($09),y
and #$3f
ora #$c1
sta $0201,x
lda ($09),y
and #$c0
eor $5da2
sta $0202,x
iny
lda ($09),y
and #$3f
clc
adc $5d9e
sec
sbc #$20
sta $0200,x
lda ($09),y
and #$c0
asl a
rol a
rol a
bne @flags
lda #$01
flags:
ora $0202,x
sta $0202,x
iny
lda ($09),y
bit $5da2
bvc @right
eor #$ff
clc
adc #$09
right:
clc
adc $5d9d
sta $0203,x
cmp $5d9d
bcc @minus
sbc $5d9d
cmp #$20
bcc @advance
bcs @hide
minus:
sec
sbc $5d9d
cmp #$e0
bcs @advance
hide:
lda #$f8
sta $0200,x
advance:
iny
dec $5dbc
beq @done
jmp @seek
done:
rts
"""

def proto_records():
    source=Path('src/protoman_art.inc').read_text()
    labels=re.findall(r'<Proto(\w+)Right',source.split('ProtoPoseRightLo:')[1].splitlines()[1])
    banks=re.findall(r'PROTO_CHR_FIRST\+(\d+)',source.split('ProtoPoseChrLo:')[1].splitlines()[1])
    poses=('STAND','WALK1','WALK2','WALK3','JUMP','SHOOT','JUMPSHOOT')
    out=bytearray(14)
    for i,name in enumerate(poses):
        addr=0xa9c0+len(out)
        out[i],out[7+i]=addr&255,addr>>8
        body=source.split(f'Proto{name}Right:\n')[1].split('Proto')[0]
        parts=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
        assert len(parts)*4==int(body.splitlines()[0].split()[1])
        out.extend([int(banks[labels.index(name)]),len(parts)])
        for t,a,y,x in parts:
            tile,attr=int(t,16),int(a,16)
            assert tile<64 and attr&60==0 and 0<=int(y)<64
            assert int(y)+8<64
            out.extend([tile|(attr&192),(int(y)+8)|((attr&3)<<6),int(x)&255])
    return out

# The high bit dispatch in the shared movement bank selects this renderer.
PROTO='lda $013c\nbne @next\njsr @mega\nnext:'+GUEST.split('next:',1)[1].split('form:',1)[0]+"""
form:
lda $a9c0,x
sta $09
lda $a9c7,x
sta $0a
ldy #$00
lda ($09),y
sta $014e
lda #$81
sta $73e7
lda #$01
sta $73ee
sta $0146
start:
"""+GUEST.split('start:',1)[1]

def samus_records(pointer):
    source=Path('src/samus_metasprites.inc').read_text()
    labels=re.findall(r'<SmP0_(\w+)Right',source.split('SamusPoseRightLo:')[1].splitlines()[1])
    banks=re.findall(r'\$(..)',source.split('SamusPoseBanks:')[1].splitlines()[1])
    out=bytearray(14)+pointer
    for i,name in enumerate(('STAND','WALK1','WALK2','WALK3','JUMP','SHOOT','JUMPSHOOT')):
        addr=0xab42+len(out)
        out[i],out[i+7]=addr&255,addr>>8
        body=source.split(f'SmP0_{name}Right:\n')[1].split('SmP')[0]
        pieces=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
        assert 0<len(pieces)*4==int(body.splitlines()[0].split()[1])
        out.extend([int(banks[labels.index(name)],16),len(pieces)])
        for t,a,y,x in pieces:
            tile,attr=int(t,16),int(a,16)
            assert tile<64 and attr&56==0 and 0<=int(y)+16<64
            out.extend((tile|(attr&192),(int(y)+16)|((attr&3)<<6),int(x)&255))
    return out
