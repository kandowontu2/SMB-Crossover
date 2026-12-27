"""Sequential controller ownership for the private pair harness.

Temporary selection state uses $0767..$076C before new-game initialization.
Phase zero keeps the ordinary menu. Port two Start at title arms phase one.
"""
from coop_mario_kernel import mount,assemble,DRAW

def compose(parent):
    image=bytearray(parent)
    entry=16+66*8192+0x10c0
    original=bytes.fromhex('a5 dc 05 dd aa 8e 08 73 4d 03 60 2d 08 73 8d 08 73 8e 03 60')
    assert image[entry:entry+20]==original
    # The parent has saved Y and P. The continuation reads only the edge
    # latch and restores X from the held mask before dispatch.
    image[entry:entry+20]=bytes.fromhex(
        '8d 6a 01 a9 80 8d 6c 01 a9 a8 8d 6d 01 a9 ed 20 5a 01 ea ea')
    mount(image,109,MENU)
    assert len(assemble(MENU,0xa880))<=0xe0
    at=16+109*8192+0x960
    ref=16+127*8192+0x960
    code=assemble(DRAW,0xa960)
    assert len(code)<=0xb42-0x960
    assert image[at:at+len(code)]==image[ref:ref+len(code)]
    image[at:at+len(code)]=code
    return bytes(image)

MENU="""
lda $7307
bne @route
sta $076a
sta $0767
lda $dd
and #$10
beq @normal
inc $076a
normal:
lda $dc
ora $dd
jmp @edges
route:
cmp #$02
bne @normal
ldx $076a
dex
cpx #$02
bcs @normal
lda $dc,x
edges:
tax
; Rising bits = (held OR previous) XOR previous.
ora $6003
eor $6003
sta $7308
stx $6003
lda $7307
cmp #$02
bne @return
lda $7308
cmp #$80
beq @confirm
cmp #$10
bne @return
confirm:
ldx $076a
dex
beq @save
dex
beq @second
return:
rts
save:
ldx $7309
beq @brothers
cpx #$04
bcs @reject
cpx #$02
bne @store
lda $5fee
bne @reject
beq @store
brothers:
lda $730a
lsr a
bne @reject
store:
lda $6002
sta $0767
lda $730a
sta $0769
lda $73dd
sta $076b
lda $6c05
sta $076c
inc $076a
lda $dd
sta $6003
jmp @consume
second:
ldx $7309
beq @plain
dex
bne @reject
lda $73dd
beq @accept
bne @reject
plain:
lda $730a
lsr a
bne @reject
accept:
sta $5fee
sta $5c0e
ldx $6002
lda $076b
sta $73dd
lda $076c
sta $6c05
lda $0767
sta $6002
and #$07
sta $7309
lda $0769
sta $730a
stx $0768
lda #$c2
sta $0767
rts
reject:
lda #$02
sta $0105
consume:
lda #$00
sta $7308
rts
"""
