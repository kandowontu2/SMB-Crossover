"""Co-op-only OAM reservation in Giant's existing RAM3 draw row."""
from hashlib import sha256
from pathlib import Path
from coop_mario_kernel import assemble

def compose(image):
    start=1048592+214*1024
    meta=image[start-2048:start-1024]
    cookie=16+84*8192+0x1eec
    scene=Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()
    code=image[start:start+1024]
    def signature():
        # The scene producer inserts the selector at +200 after hashing.
        return sha256(meta+code[:512]+b'\xff'*128+code[640:]+scene).digest()[:8]
    assert image[cookie:cookie+12]==bytes((167,0,9,2))+signature()
    assert code[283:288]==bytes.fromhex('ae80a3a981')
    assert code[387:390]==bytes.fromhex('8d6a01')
    assert code[300:303]==bytes.fromhex('2d8ea3')
    code[300:303]=bytes.fromhex('2020a3')
    code[283:288]=bytes.fromhex('2080a2eaea')
    code[387:390]=bytes.fromhex('4c00a3')
    publish=assemble("""
sta $016a
lda $0767
cmp #$c2
bne @native
dey
dey
native:
jmp $a186
""",0xa300)
    reserve=assemble("""
ldx $a380
lda $0767
cmp #$c2
beq @pair
lda #$ff
sta $a38b
lda #$81
rts
pair:
; Leave contiguous entries before Giant so P2 wins sprite evaluation.
ldy #$02
lda $5daa
beq @kind
ldy #$04
kind:
lda $0768
lsr a
bcc @room
ldy #$0a
room:
iny
iny
skip:
lda #$f8
sta $0200,x
inx
inx
inx
inx
beq @full
dey
bne @skip
; At most floor(remaining entries / 8 rows) columns per row.
txa
eor #$ff
clc
adc #$01
lsr a
lsr a
lsr a
lsr a
lsr a
tay
lda @masks,y
inc $a38c
pha
lda $a38c
and #$07
tay
pla
rotate:
dey
bmi @ready
cmp #$80
rol a
jmp @rotate
full:
lda #$00
ready:
sta $a38b
lda #$01
rts
masks:
.hex 0001112555ad77ef
""",0xa280)
    row=assemble("""
; Stagger the gaps, applying the original screen clip independently.
asl $a38b
bcc @clip
inc $a38b
clip:
and $a38b
and $a38e
rts
""",0xa320)
    assert len(reserve)<=128 and len(publish)<=32 and len(row)<=96 and code[640:896]==b'\xff'*256
    code[640:640+len(reserve)]=reserve
    code[768:768+len(publish)]=publish
    code[800:800+len(row)]=row
    image[start:start+1024]=code
    image[cookie+4:cookie+12]=signature()
    return {start+i for at,n in ((283,5),(300,3),(387,3),(640,len(reserve)),(768,len(publish)),(800,len(row))) for i in range(at,at+n)}|set(range(cookie+4,cookie+12))
