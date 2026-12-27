"""Private P2 Final Fantasy decoder. No ROM allocation or installation."""
from itertools import product
from pathlib import Path
from py65.devices.mpu6502 import MPU
from coop_mario_kernel import assemble

# Input A = class 0..3. Preserve existing P2 movement and attack timing.
SELECT="""
ldx $013c
beq @choose
rts
choose:
bit $dd
bvs @attacking
ldy $5d9f
beq @walk
ldx #$04
bne @decode
attacking:
ldx #$05
bne @decode
walk:
pha
lda $dd
and #$03
beq @idle
lda $5da3
lsr a
lsr a
and #$03
bne @step
lda #$02
step:
tax
idle:
pla
decode:
"""

# X = stand, three steps, jump, attack (also used in the air).
# P2 Y is the top of the lower 16 pixels. Always emit the second (ink) layer.
READER="""
tay
lda $7da1
pha
lda #$dd
sta $7da1
sta $5116
lda @classes,y
clc
adc @poses,x
tax
lda $d028,x
tax
lda $d0c6,x
sta $09
lda $d116,x
sta $0a
ldy #$00
lda ($09),y
and #$1f
clc
adc #$f4
sta $014e
lda #$82
adc #$00
sta $73e7
iny
sty $73ee
inc $0146
lda ($09),y
sta $05
ldx #$10
iny
lda ($09),y
sta $04
iny
scan:
lda $0200,x
cmp #$f0
bcc @next
lda ($09),y
asl a
ora #$c1
sta $0201,x
lda ($09),y
and #$20
bne @ink
lda ($09),y
asl a
rol a
rol a
and #$03
bne @face
lda #$01
bne @face
ink:
lda #$03
face:
ora $5da2
sta $0202,x
iny
lda ($09),y
and #$38
asl a
adc $5d9e
sec
sbc #$1d
sta $0200,x
lda ($09),y
and #$07
bit $5da2
bvc @place
eor #$ff
clc
adc #$06
place:
asl a
asl a
asl a
sec
sbc #$10
clc
bmi @negative
adc $5d9d
bcc @store
bcs @hide
negative:
adc $5d9d
bcs @store
hide:
lda #$f8
sta $0200,x
store:
sta $0203,x
dec $04
bne @advance
dec $05
beq @done
iny
lda ($09),y
sta $04
advance:
iny
next:
inx
inx
inx
inx
bne @scan
done:
pla
sta $7da1
sta $5116
rts
classes:
.hex 0024486c
poses:
.hex 000201020c05
"""

def check(image):
    cpu=MPU()
    m=cpu.memory
    code=assemble(SELECT+READER,0xa880)
    assert len(code)<=255
    m[0xa880:0xa880+len(code)]=code
    base=16+93*8192
    m[0xc000:0xe000]=image[base:base+8192]
    count=0
    for hero,pose,face,x,free in product(range(4),range(7),(0,64),(0,120,252),(0,3,48)):
        m[0x200:0x300]=[42]*256
        slots=[0x210+4*i for i in range(60) if i%5][:free]
        for slot in slots:m[slot]=248
        m[0x5d9d],m[0x5d9e],m[0x5da2]=x,192,face
        m[0x7da1]=m[0x5116]=0x93
        m[0x146]=0
        m[0xdd]=(0,1,2,1,1,64,65)[pose]
        m[0x5d9f]=252 if pose in (4,6) else 0
        m[0x5da3]=pose*4
        cpu.a,cpu.x,cpu.pc=hero,255,0xa880
        cpu.stPushWord(0x7fff)
        for _ in range(3000):
            if cpu.pc==0x8000:break
            cpu.step()
        assert cpu.pc==0x8000 and cpu.sp==255 and m[0x5116]==m[0x7da1]==0x93
        index=m[0xd028+36*hero+(0,2,1,2,12,5,5)[pose]]
        p=m[0xd0c6+index]+256*m[0xd116+index]
        assert m[p]&128 and m[p+1]==2
        page=756+(m[p]&31)
        assert (m[0x73e7],m[0x14e],m[0x73ee],m[0x146])==(128+page//256,page%256,1,1)
        p+=2
        parts=[]
        for layer in range(2):
            n=m[p]
            p+=1
            for _ in range(n):
                tile,pos=m[p:p+2]
                p+=2
                dx=(pos%8)*8-16
                sx=x+(8-dx if face else dx)
                sy=192+16*((pos>>3)&7)-29
                attr=3 if tile&32 else (tile>>6 or 1)
                parts.append([sy if 0<=sx<256 else 248,193+2*(tile&31),face|attr,sx if 0<=sx<256 else 248])
        for slot,part in zip(slots,parts):
            assert m[slot:slot+4]==part,(hero,pose,face,x,slot,m[slot:slot+4],part)
        assert all(m[i:i+4]==[42]*4 for i in range(0x200,0x300,4) if i not in slots)
        count+=1
    # A retained-OAM frame must skip both the body and CHR requests.
    m[0x13c]=1
    before=m[:]
    cpu.pc=0xa880
    cpu.stPushWord(0x7fff)
    for _ in range(3):cpu.step()
    assert cpu.pc==0x8000 and cpu.sp==255
    assert m[:0x1fe]==before[:0x1fe] and m[0x200:]==before[0x200:]
    return count,len(code)

if __name__=='__main__':
    print(check(Path('build/coop-local/SMB-Crossover-2P-MMC5.nes').read_bytes()))
