"""Sequential controller ownership for the private pair harness.

Temporary offscreen player state $0767..$076A is scoped to the Mario pair only.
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
lda #$00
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
lda $076a
cmp #$01
beq @first
cmp #$02
bne @normal
lda $dd
jmp @edges
first:
lda $dc
edges:
tax
sta $7308
eor $6003
and $7308
sta $7308
stx $6003
lda $7307
cmp #$02
bne @return
lda $7308
and #$90
beq @return
lda $7308
and #$60
bne @return
lda $076a
cmp #$01
beq @save
cmp #$02
beq @second
return:
rts
save:
lda $730a
cmp #$02
bcs @reject
lda $6002
beq @firstReady
cmp #$08
bne @reject
firstReady:
lda $7309
bne @reject
lda $6002
sta $0767
lda $7309
sta $0768
lda $730a
sta $0769
inc $076a
lda $dd
sta $6003
jmp @consume
second:
lda $730a
cmp #$02
bcs @reject
lda $7309
bne @reject
lda $6002
beq @accept
cmp #$08
bne @reject
accept:
pha
lda $0767
sta $6002
lda $0768
sta $7309
lda $0769
sta $730a
pla
sta $0768
inc $076a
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
