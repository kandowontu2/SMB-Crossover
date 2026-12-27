"""Private P2 reader for native four-byte sprite lists in the C window."""
from coop_mario_kernel import assemble

def extension(image):
    from coop_pair_shots import COINS
    page=image[16+31*8192:16+32*8192]
    for lo,hi in ((0x4d6,0x5d2),(0x6ce,0x7ca)):
        for pose in (0,1,2,3,4,7):
            addr=page[lo+pose]+256*page[hi+pose]-0xc000
            assert 0<=addr<0x4d6 and page[addr]==(24 if pose==7 else 16)
            assert page[0x8c6+pose]==(214 if pose==7 else 213)
    from coop_pair_menu import MENU
    consume=0xa880+assemble(MENU,0xa880).index(bytes.fromhex('a9008d087360'))
    gate=assemble(GATE.replace('CONSUME',f'${consume:04x}'),0xac3e)
    assert len(gate)==29
    tail=gate+assemble(READER,0xac5b)
    code=assemble(COINS,0xab92)
    assert code[58:121]==bytes([234])*63
    return ((0xb92,code[:58]),(0xc0b,code[121:]),(0xc3e,tail))

GATE="""
dex
bne @pit
lda $5fe7
bne @deny
ldx #$0d
jmp $ab42
pit:
dex
bne @deny
lda $5fe0
bne @deny
ldx #$09
jmp $ab42
deny:
jmp CONSUME
"""

READER="""
lda $0768
eor #$09
ora $013c
beq @start
return:
rts
start:
lda $7da1
pha
lda #$9f
sta $7da1
sta $5116
ldx #$07
bit $dd
bvs @pose
ldx #$04
lda $5d9f
bne @pose
lda $dd
and #$03
beq @stride
lda $5da3
lsr a
lsr a
and #$03
stride:
tax
pose:
lda $c8c6,x
sta $014e
ldy #$00
sty $73e7
inc $0146
pointer:
bit $5da2
bvs @left
lda $c6ce,x
sta $09
lda $c7ca,x
bne @ready
left:
lda $c4d6,x
sta $09
lda $c5d2,x
ready:
sta $0a
lda ($09),y
sta $05
ldx #$10
scan:
lda $0200,x
cmp #$f0
bcc @next
iny
lda ($09),y
ora #$c1
sta $0201,x
iny
lda ($09),y
ora #$01
sta $0202,x
iny
lda ($09),y
clc
adc $5d9e
sec
sbc #$18
sta $0200,x
iny
lda ($09),y
clc
bmi @negative
adc $5d9d
bcs @hide
bcc @save
negative:
adc $5d9d
bcs @save
hide:
lda #$f8
sta $0200,x
save:
sta $0203,x
cpy $05
beq @done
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
"""
