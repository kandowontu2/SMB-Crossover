"""Private 6502 prototype. E-window audio alias use still requires qualification."""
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
            if '@' in line:
                op,key=line.split('@')
                addr=labels[key] if final else pc
                if op.startswith('b'):assert -128<=addr-pc-2<=127,line
                line=op+f'${addr:04x}'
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
    return bytes(image)

def mount(image,bank,source):
    assert bank in (43,109)
    start=16+bank*8192+0x880
    reference=16+127*8192+0x880
    code=assemble(source,0xa880)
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
lda $6002
beq @eligible
cmp #$08
bne @leave
eligible:
lda $0f
cmp #$08
beq @active
lda #$00
sta $5c00
leave:
rts
active:
lda $0767
cmp #$c2
bne @leave
cmp $5c00
beq @step
sta $5c00
lda $0571
clc
adc #$18
sta $5c01
lda $bd
clc
adc #$10
sta $5c02
lda #$00
sta $5c03
sta $5c04
sta $5c06
sta $5c07
sta $5c0c
lda $071f
sta $5c05
step:
lda $5c01
clc
adc $5c05
sec
sbc $071f
cmp #$f1
bcc @keep
lda #$00
keep:
sta $5c01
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
lda $5c02
sec
sbc #$01
jsr @pair
bne @stop
dec $5c02
inc $5c08
bne @up
jmp @draw
stop:
lda #$00
sta $5c03
draw:
jsr @contact
ldx #$10
scan:
lda $0200,x
cmp #$f0
bcc @next
lda $0204,x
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
lda $5c03
beq @walk
lda #$14
bne @pose
walk:
lda $dd
and #$03
beq @pose
lda $5c07
and #$0c
bne @pose
lda #$08
pose:
sta $0201,x
ora #$02
sta $0205,x
lda $5c06
ora #$01
sta $0202,x
sta $0206,x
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
rts
side:
sta $5c09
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
cmp #$06
bne @skip
lda $1f,x
cmp #$02
bcs @skip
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
clc
adc #$0c
cmp #$19
bcs @skip
lda $5c02
sec
sbc $be,x
clc
adc #$0f
cmp #$1e
bcc @overlap
skip:
dex
bpl @enemy
rts
overlap:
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
lda $0571
sta $5c01
lda $bd
clc
adc #$10
sta $5c02
lda #$00
sta $5c03
rts

"""
