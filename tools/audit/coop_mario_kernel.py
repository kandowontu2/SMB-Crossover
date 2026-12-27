"""Private 6502 prototype. E-window audio alias use still requires qualification."""
from coop_pair_shots import SHOTS
from coop_second_guest import GUEST,records
from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU

def assemble(source,base):
    # Absolute labels only. Check branch reach before py65 can truncate it.
    asm=Assembler(MPU())
    labels={}
    for final in (False,True):
        out=bytearray()
        for line in source.strip().splitlines():
            line=line.partition(';')[0].strip()
            if not line:continue
            pc=base+len(out)
            if line.endswith(':'):
                labels[line[:-1]]=pc
                continue
            if line.startswith('.hex '):
                out.extend(bytes.fromhex(line[5:]))
                continue
            if '@' in line:
                op,key=line.split('@')
                key,_,suffix=key.partition(',')
                addr=labels[key] if final else pc
                if op.startswith('b'):assert -128<=addr-pc-2<=127,line
                line=op+f'${addr:04x}'+(','+suffix if suffix else '')
            out.extend(asm.assemble(line,pc))
    return out

def probe(parent):
    image=bytearray(parent)
    hook=16+126*8192+0x429
    assert image[hook:hook+12]==bytes.fromhex('a9b48d6c01a9a78d6d01a9d6')
    # Enter the worker through A, leaving the hardware E selection alone.
    image[hook+1]=0x80
    image[hook+6]=0xa8
    image[hook+11]=0xab
    mount(image,43,SOURCE)
    mount(image,110,SHOTS)
    mount(image,119,GUEST)
    return bytes(image)

def mount(image,bank,source):
    assert bank in (43,109,110,119)
    start=16+bank*8192+0x880
    reference=16+127*8192+0x880
    code=assemble(source,0xa880)
    if bank==119:
        assert len(code)<=256
        code=code.ljust(256,b"\xea")+records()
    assert len(code)<=0xb42-0x880,len(code)
    assert image[start:start+len(code)]==image[reference:reference+len(code)]
    image[start:start+len(code)]=code

SOURCE="""
; Forward the original argument through the standard draw FarCall.
sta $016a
lda #$b4
sta $016c
lda #$a7
sta $016d
lda #$d6
jsr $015a
lda $0767
cmp #$c2
bne @leave
lda $0f
; Growth, injury blink and flower belong to P1. Only reset on
; death or the lower numbered transition/entrance states.
cmp #$0b
beq @reset
cmp #$08
bcs @active
reset:
lda #$00
sta $5c00
leave:
rts
active:
lda #$c2
cmp $5c00
beq @step
sta $5c00
jsr @respawn
lda $5c01
clc
adc #$18
sta $5c01
lda #$00
ldx #$1f
clear:
sta $5c00,x
dex
cpx #$0e
bne @next
dex
next:
cpx #$02
bne @clear
lda $071f
sta $5c1b
sta $5c05
step:
lda $5c01
clc
adc $5c05
sec
sbc $071f
sta $5c01
cmp #$f1
bcc @keep
; The camera overtook P2. Rejoin at P1's feet instead of pushing
; the trailing player through solid tiles along the screen boundary.
jsr @respawn
keep:
lda $071f
sta $5c05
lda $dd
and #$03
beq @vertical
cmp #$01
bne @left
lda #$00
sta $5c06
lda $5c01
cmp #$f0
bcs @vertical
lda #$0e
jsr @side
bne @vertical
inc $5c01
jmp @vertical
left:
lda #$40
sta $5c06
lda $5c01
beq @vertical
lda #$01
jsr @side
bne @vertical
dec $5c01
vertical:
lda $dd
and #$80
beq @edge
bit $5c04
bmi @edge
lda $5c03
bne @edge
lda $5c02
clc
adc #$10
jsr @pair
beq @edge
lda #$f9
ldx $0768
beq @launch
; Slightly higher takeoff for Luigi, same shared gravity.
lda #$f8
launch:
sta $5c03
edge:
lda $dd
sta $5c04
inc $5c07
lda $5c07
and #$03
bne @move
lda $5c03
cmp #$06
beq @move
inc $5c03
move:
lda $5c03
bmi @rise
bne @count
lda #$01
count:
sta $5c08
fall:
lda $5c02
clc
adc #$10
jsr @pair
bne @stop
inc $5c02
lda $5c02
cmp #$e0
bcc @more
lda #$00
sta $5c00
rts
more:
dec $5c08
bne @fall
jmp @draw
rise:
sta $5c08
up:
jsr @head
sec
sbc #$01
jsr @pair
beq @freeHead
sta $5c1e
stx $5c1f
jmp @stop
freeHead:
dec $5c02
inc $5c08
bne @up
jmp @draw
stop:
lda #$00
sta $5c03
draw:
lda #$00
sta $5c0f
jsr @contact
sta $016a
lda #$80
sta $016c
lda #$a8
sta $016d
lda #$f7
jmp $015a
head:
lda $5c02
ldy $5c0e
beq @short
sec
sbc #$10
short:
rts
side:
sta $5c09
jsr @head
clc
adc #$02
jsr @tile
bne @done
lda $5c02
clc
adc #$02
jsr @tile
bne @done
lda $5c02
clc
adc #$0e
jmp @tile
pair:
sta $5c0a
lda #$03
sta $5c09
lda $5c0a
jsr @tile
bne @done
lda #$0c
sta $5c09
lda $5c0a
tile:
cmp #$20
bcc @roof
cmp #$f0
bcs @air
and #$f0
sec
sbc #$20
sta $5c0b
lda $5c01
clc
adc $5c09
clc
adc $071f
tax
lda $071d
adc #$00
and #$01
tay
txa
lsr a
lsr a
lsr a
lsr a
clc
adc $5c0b
tax
cpy #$00
beq @even
lda $03d0,x
jmp @filter
even:
lda $0300,x
filter:
cmp #$c2
beq @air
cmp #$00
done:
rts
roof:
lda #$01
rts
air:
lda #$00
rts

; P2 contact after the shared enemy step. Only walking Goombas here.
contact:
lda $5c0c
beq @check
dec $5c0c
rts
check:
ldx #$05
enemy:
lda $10,x
cmp #$01
bne @skip
lda $17,x
cmp #$2e
beq @item
cmp #$06
bne @skip
lda $1f,x
cmp #$02
bcs @skip
bcc @common
item:
lda $1f,x
bpl @skip
lda $34,x
cmp #$02
bcs @skip
common:
lda $a5,x
cmp #$01
bne @skip
lda $76,x
sec
sbc $071f
sta $5c0d
lda $5d,x
sbc $071d
bne @skip
lda $5c0d
sec
sbc $5c01
bcs @positive
eor #$ff
adc #$01
positive:
cmp #$0d
bcs @skip
lda $5c02
sec
sbc $be,x
clc
adc #$0f
cmp #$1e
bcc @overlap
ldy $5c0e
beq @skip
cmp #$2e
bcc @overlap
skip:
dex
bpl @enemy
rts
overlap:
ldy $17,x
cpy #$2e
beq @collect
cmp #$08
bcs @hurt
lda $5c03
beq @hurt
bmi @hurt
lda #$04
sta $1f,x
ora $0105
sta $0105
lda #$10
sta $0793,x
lda #$01
sta $010d,x
lda $5c0d
sta $0114,x
lda $be,x
sta $011b,x
lda #$30
sta $0129,x
lda #$fc
sta $5c03
rts
hurt:
lda #$40
sta $5c0c
lda $5c0e
beq @respawn
dec $5c0e
rts
respawn:
lda $0571
sta $5c01
lda $bd
clc
adc #$10
sta $5c02
lda #$00
sta $5c03
rts

collect:
; Pass the winning enemy slot to the draw worker, consumed once.
inx
stx $5c0f
rts
"""

# Slot 5 is only borrowed for Mario/Luigi. Keep $5c02 at the lower
# row so growth and shrinking never change the feet or floor probes.
DRAW="""
jsr @body
sta $016a
lda #$80
sta $016c
lda #$a8
sta $016d
lda #$ee
jmp $015a
body:
ldx $5c0f
beq @render
dex
jsr @collect
render:
lda $0768
cmp #$01
bne @brother
rts
brother:
; Index one of five poses in the lower or upper half of the pair table.
lda #$04
ldy $5c03
bne @index
lda $dd
and #$03
beq @index
lda $5c07
lsr a
lsr a
and #$03
bne @index
lda #$02
index:
ldy $5c0e
beq @small
clc
adc #$05
small:
ldy $0768
beq @mario
clc
adc #$0a
mario:
tax
asl a
asl a
asl a
tay
lda @banks,x
bank:
cmp $014c
bne @publish
bit $73e5
bpl @ready
publish:
sta $014c
lda #$00
sta $73e5
inc $0146
ready:
ldx #$10
scan:
lda $0200,x
cmp #$f0
bcc @next
lda $0204,x
cmp #$f0
bcc @next
lda $5c0e
beq @found
cpx #$f4
bcs @next
lda $0208,x
cmp #$f0
bcc @next
lda $020c,x
cmp #$f0
bcs @found
next:
txa
clc
adc #$04
tax
cmp #$fc
bcc @scan
rts
found:
lda $5c02
sta $0200,x
sta $0204,x
jsr @row
lda $5c0e
beq @finish
txa
clc
adc #$08
tax
lda $5c02
sec
sbc #$10
sta $0200,x
sta $0204,x
row:
lda @poses,y
sta $0201,x
iny
lda @poses,y
eor $5c06
sta $0202,x
iny
lda @poses,y
sta $0205,x
iny
lda @poses,y
eor $5c06
sta $0206,x
iny
lda $5c01
bit $5c06
bvs @flip
sta $0203,x
clc
adc #$08
sta $0207,x
rts
flip:
sta $0207,x
clc
adc #$08
sta $0203,x
finish:
rts
collect:
lda $34,x
clc
adc #$01
cmp $5c0e
bcc @reward
sta $5c0e
reward:
jsr $8d2f
lda #$20
ora $0104
sta $0104
lda #$06
sta $010d,x
lda $5c0d
sta $0114,x
lda $be,x
sta $011b,x
lda #$30
sta $0129,x
rts
"""

def pair_tables():
    """Translate existing right-facing descriptors to slot 5, lower row first."""
    from pathlib import Path
    import re
    luigi=Path('src/luigi_metasprites.inc').read_text()
    banks=bytearray()
    poses=bytearray()
    for guest in (False,True):
        for large in (0,1):
            for i,name in enumerate(('STAND','WALK1','WALK2','WALK3','JUMP')):
                if guest:
                    body=luigi.split(f'XgLUIGI{large}_{name}Right:',1)[1].split('XgLUIGI',1)[0]
                    parts=[(int(t,16),int(a,16)) for t,a in re.findall(
                        r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..)',body)]
                    banks.append(0xde if large and i else 0xdd)
                else:
                    t=(0,4,8,12,20)[i]
                    parts=[(t,0),(t+2,0)]
                    if large:parts.extend([(t+32,0),(t+34,0)])
                    banks.append(16 if large else 18)
                assert len(parts)==2+2*large
                for tile,flags in parts[2:]+parts[:2]:
                    assert tile<64 and tile%2==0 and flags&3==0
                    poses.extend([tile|0x41,flags|1])
                if not large:poses.extend(bytes(4))
    return '\nbanks:\n.hex '+banks.hex()+'\nposes:\n.hex '+poses.hex()

DRAW+=pair_tables()
