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
                record.extend((tile|(attr&192),int(y)|((attr&3)<<6),int(x)&255))
            assert len(record)<=32
            result.extend(record.ljust(32,b'\0'))
    return result

GUEST="""
lda $0768
cmp #$01
bne @next
jsr @mega
next:
sta $016a
lda #$60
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
low:
stx $0a
asl a
asl a
asl a
asl a
asl a
sta $09
ldy #$00
lda ($09),y
cmp $014e
beq @start
publish:
sta $014e
sty $73e7
inc $0146
start:
iny
lda ($09),y
sta $5dbc
iny
ldx #$10
scan:
lda $0200,x
cmp #$f0
bcs @part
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
sbc #$18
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
txa
clc
adc #$04
tax
bne @scan
done:
rts
"""
