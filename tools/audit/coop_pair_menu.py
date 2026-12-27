"""Sequential controller ownership for the private pair harness.

Temporary selection state uses $0767..$076C before new-game initialization.
Phase zero keeps the ordinary menu. Port two Start at title arms phase one.
"""
from coop_mario_kernel import mount,assemble,DRAW

def roll_windows(image):
    """Rebase Roll's physical body and weapon publications and matching 8x16 references."""
    touched=set()
    for offset,slot in ((0x1061,6),(0x106e,7)):
        at=16+79*8192+offset
        assert image[at-1:at+4]==bytes([0xa0,slot,0x20,0x75,0xb0])
        image[at]=slot-2
        touched.add(at)
    base=16+121*8192
    for begin,end,count,allowed in ((0,3028,740,{0,129}),(3193,3391,46,{193})):
        pos=base+begin
        while pos<base+end:
            length=image[pos]
            assert 0<length<96 and length%4==0
            for i in range(pos+1,pos+length+1,4):
                assert image[i]&0xc1 in allowed
                if image[i]&1:
                    image[i]^=0x80
                    touched.add(i)
                count-=1
            pos+=length+1
        assert pos==base+end and count==0
    return touched

def compose(parent):
    image=bytearray(parent)
    roll_windows(image)
    visible_start(image)
    title=16+66*8192
    assert image[title+0xdae:title+0xdb0]==bytes.fromhex('4a 8a')
    assert image[title+0xdcf:title+0xde1]==bytes.fromhex('24 24 24 24 24 24 1c 1d 0a 1b 1d 24 24 24 24 24 24 24')
    image[title+0xdae]=0x46
    image[title+0xdcf:title+0xde1]=bytes(40 if c=='-' else '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ '.index(c) for c in '  START  P2 CO-OP ')
    entry=16+66*8192+0x10c0
    original=bytes.fromhex('a5 dc 05 dd aa 8e 08 73 4d 03 60 2d 08 73 8d 08 73 8e 03 60')
    assert image[entry:entry+20]==original
    # The parent has saved Y and P. The continuation reads only the edge
    # latch and restores X from the held mask before dispatch.
    image[entry:entry+20]=bytes.fromhex(
        '8d 6a 01 a9 9c 8d 6c 01 a9 aa 8d 6d 01 a9 f8 20 5a 01 ea ea')
    at=16+120*8192+0xa9c
    code=assemble(STATUS,0xaa9c)
    assert len(code)<=166,len(code)
    ref=16+127*8192+0xa9c
    assert image[at:at+len(code)]==image[ref:ref+len(code)]
    image[at:at+len(code)]=code
    mount(image,109,MENU)
    assert len(assemble(MENU,0xa880))<=0xf0
    at=16+109*8192+0x970
    ref=16+127*8192+0x970
    code=assemble(DRAW,0xa970)
    assert len(code)<=0xb42-0x970
    assert image[at:at+len(code)]==image[ref:ref+len(code)]
    image[at:at+len(code)]=code
    return bytes(image)

def visible_start(image):
    # Keep PPUMASK consistent with its mirror during foreground selector loads.
    # Enter the same forced CHR publish after its nonzero flag test, preserving
    # the original reload flag around the publisher's unconditional clear.
    fixed=16+126*8192
    assert image[fixed+0x92:fixed+0xae]==bytes.fromhex('ad4601d0034c2781ad450148a9be8d1551203da0aa688d15518a4c22')
    assert image[fixed+0x122:fixed+0x128]==bytes.fromhex('a2008e460160')
    at=16+14*8192+0x42e
    before=bytes.fromhex('ad077349080d71078500f0038e0120982098a4aa689500e8e008d0f8ad460148a9018d4601209280688d4601')
    assert image[at:at+len(before)]==before
    after=assemble("""
lda $7307
cmp #$02
bne @other
lda #$08
other:
eor #$08
ora $0771
sta $00
beq @visible
stx $2001
visible:
tya
jsr $a498
ldx #$f8
pop:
pla
sta $08,x
inx
bne @pop
lda $0146
pha
jsr $809a
pla
sta $0146
""",0xa42e)
    assert len(after)==len(before)
    image[at:at+len(before)]=after

MENU="""
lda $7307
bne @route
sta $076a
sta $0767
sta $0766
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
pad:
lda $dc,x
; P2 may only cycle variants whose P1 state we snapshot.
dex
bne @edges
ldx $7309
cpx #$02
bcc @edges
and #$df
edges:
tax
; Rising bits = (held OR previous) XOR previous.
ora $6003
eor $6003
sta $7308
stx $6003
ldy $7307
cpy #$02
bne @return
and #$90
beq @return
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
cpx #$11
; Vic and Parodius use P2's ExRAM for their option history and timers.
beq @reject
cpx #$18
bcc @store
reject:
lda #$02
sta $0105
bne @consume
brothers:
lda $730a
cmp #$02
bcc @store
sbc #$05
cmp #$02
bcs @reject
store:
lda $6002
sta $0767
lda $730a
sta $0769
lda $73dd
sta $076b
stx $076c
inc $076a
lda $dd
sta $6003
consume:
lda #$00
sta $7308
rts
second:
ldx $7309
beq @plain
dex
bne @reject
lda $73dd
beq @accept
; P2 Proto Man uses the high bit, with the low bit retaining Buster behavior.
ldx #$81
bne @chosen
plain:
lda $730a
cmp #$02
bcc @accept
sbc #$05
cmp #$02
bcs @reject
asl a
adc #$0a
tax
bne @chosen
accept:
ldx $6002
chosen:
lda #$00
sta $5daa
lda $076b
sta $73dd
lda $0767
sta $6002
lda $076c
sta $7309
lda $0769
sta $730a
stx $0768
lda #$c2
sta $0767
; Publish the restored lead before running the foreground loader.
inc $076a
rts
"""

# Expose the owner and availability on the same row as the canonical name.
# The first and last eight cells are outside the full 16-tile name field.
STATUS="""
jsr @status
sta $016a
lda #$80
sta $016c
lda #$a8
sta $016d
lda #$ed
jmp $015a
status:
lda $7307
cmp #$02
bne @done
ldx $076a
beq @done
cpx #$03
bcs @done
lda $dc
ora $dd
ora $04ae
ora $0774
bne @done
ldy $7309
beq @brother
cpx #$02
beq @second
cpy #$11
beq @locked
cpy #$18
bcc @available
bcs @locked
second:
cpy #$02
bcc @available
bcs @locked
brother:
lda $730a
cmp #$02
bcc @available
sbc #$05
cmp #$02
bcc @available
locked:
txa
ora #$80
ldy #$04
bne @check
available:
txa
ldy #$00
check:
cmp $0766
beq @done
sta $0766
stx $04b3
ldx #$03
copy:
lda $a980,y
sta $04b7,x
iny
dex
bpl @copy
ldx #$03
header:
lda $a988,x
sta $04af,x
dex
bpl @header
ldx #$02
other:
lda $a98c,x
sta $04b4,x
dex
bpl @other
lda #$00
sta $04bb
lda #$0c
sta $04ae
done:
rts
"""
