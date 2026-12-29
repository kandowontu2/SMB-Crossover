"""Sequential controller ownership for the private pair harness.

Temporary selection state uses $0767..$076C before new-game initialization.
Phase zero keeps the ordinary menu. Port two Start at title arms phase one.
"""
from coop_mario_kernel import mount,assemble,DRAW
from hashlib import sha256
import json

def fourth_windows(image):
    """Give slot 7 to the partner without changing the art or world slots."""
    changed=set()
    def replace(at,old,new):
        assert image[at]==old and at not in changed,(at,image[at],old)
        image[at]=new
        changed.add(at)
    for at,page in ((622194,50),(622413,50),(105706,55)):
        assert image[at-5:at]==bytes((0xa9,page,0xa2,3,0xa0))
        replace(at,7,5)
    for at in (105772,105780):
        assert image[at-1]==9
        replace(at,193,65)
    tiles={}
    for table,count in ((604465,22),(604509,66),(606114,4)):
        for entry in range(table,table+count*2,2):
            offset=16+73*8192+(int.from_bytes(image[entry:entry+2],'little')&8191)
            for i in range(offset,offset+64,4):
                if not image[i]:break
                tile=image[i+1]
                if tile&1:
                    assert tile>=193
                    tiles[i+1]=(tile&62|64,tile)
                else:assert tile<64
            else:raise AssertionError('Unterminated Gimmick pose')
    # Bind all operands against the historical private-window census.
    assert len(tiles)==190
    assert sha256(json.dumps(sorted(tiles.items())).encode()).hexdigest()=='305c78d232b84d18186a912f3549d0946ba5f23d89ef47804758605866290376'
    for at,(_,tile) in tiles.items():replace(at,tile,tile^128)
    # DK Jr publishes 959,960,961,961. Stop at the first copy of 961.
    pages=(817,833,847,856,867,881,882,883,959,960,961)
    def cookie():
        data=b''.join(image[1048592+i*1024:1049616+i*1024] for i in pages)
        return sha256(data).digest()[:13]
    assert image[534485:534501]==bytes((167,40,1))+cookie()
    at=1048592+961*1024+11022-10240-22
    assert image[at-5:at+3]==bytes.fromhex('2012d7c8c00890ee')
    replace(at,8,7)
    for i,v in enumerate(cookie(),534488):replace(i,image[i],v)
    return changed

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

def compose(parent, *, expanded=True):
    image=bytearray(parent)
    roll_windows(image)
    fourth_windows(image)
    from coop_giant import compose as giant
    giant(image)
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
        '8d 6a 01 a9 9a 8d 6c 01 a9 aa 8d 6d 01 a9 fd 20 5a 01 ea ea')
    from coop_ff import mount_partner
    mount_partner(image)
    from coop_turtles import mount as turtles
    turtles(image)
    from coop_ice import mount as ice
    ice(image)
    from coop_camera import install as camera
    camera(image)
    from coop_land import mount as land
    land(image)
    at=16+120*8192+0xa9a
    from coop_smb2 import reader
    code=assemble(DISPATCH,0xaa9a)+reader(image)
    assert len(code)<=0xb50-0xa9a,len(code)
    ref=16+127*8192+0xa9a
    assert image[at:at+len(code)]==image[ref:ref+len(code)]
    image[at:at+len(code)]=code
    mount(image,109,MENU)
    assert len(assemble(MENU,0xa880))<=0xf0
    at=16+109*8192+0x970
    ref=16+127*8192+0x970
    code=assemble(DRAW,0xa970)
    assert len(code)<=0xb3f-0x970
    assert image[at:at+len(code)]==image[ref:ref+len(code)]
    image[at:at+len(code)]=code
    at=16+109*8192+0xb3f
    ref=16+127*8192+0xb3f
    code=assemble(COMMIT,0xab3f)
    assert len(code)<=83
    assert image[at:at+len(code)]==image[ref:ref+len(code)]
    image[at:at+len(code)]=code
    from coop_native_pose import extension
    assert len(assemble(DRAW.split('body:')[0],0xa970))==21
    for offset,code in extension(image):
        assert offset+len(code)<={0xb92:0xbcc,0xc0b:0xc3e,0xc3e:0xd0a}[offset],(offset,len(code))
        at=16+109*8192+offset
        ref=16+127*8192+offset
        assert image[at:at+len(code)]==image[ref:ref+len(code)]
        image[at:at+len(code)]=code
    from coop_nmi import install
    install(image)
    if expanded:
        from coop_partner_extension import install as extend
        extend(image)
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

SAVE_LEAD="""
ldx #$0f
variants:
lda $5fe0,x
sta $5dad,x
dex
bpl @variants
ldx #$02
stash:
lda $7309,x
sta $5da4,x
lda $73dd,x
sta $5da7,x
dex
bpl @stash
; The partner form is uninitialized until both selections commit.
lda $7ffc
and #$80
sta $5daa
lda $6002
sta $0767
lda $73f8
sta $0769
lda $6c05
sta $5dab
lda $dd
sta $6003
inc $076a
rts
"""

MENU="""
ldy $7307
bne @route
sty $076a
sty $0767
sty $0766
lda $dd
and #$10
beq @normal
inc $076a
normal:
lda $dc
ora $dd
jmp @edges
route:
cpy #$02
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
cpx #$19
bcs @mask
cpx #$12
bcs @edges
cpx #$10
bcc @edges
mask:
and #$df
edges:
tax
; Rising bits = (held OR previous) XOR previous.
ora $6003
eor $6003
sta $7308
stx $6003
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
lda #$50
sta $016c
lda #$ab
sta $016d
lda #$f8
jsr $015a
jmp @consume
reject:
sty $0105
consume:
lda #$00
sta $7308
rts
second:
ldx $016a
bne @chosen
legacy:
ldx $7309
beq @plain
dex
bne @samus
lda $73dd
beq @accept
ldx #$81
bne @chosen
samus:
dex
bne @contra
lda $5fee
bne @reject
ldx #$87
bne @chosen
contra:
dex
bne @sword
lda $6c05
asl a
adc #$83
bne @partner
sword:
dex
beq @links
jmp $ac3e
links:
lda $73f8
asl a
ora #$05
bne @partner
plain:
lda $730a
cmp #$02
bcc @accept
sbc #$04
beq @celeste
cmp #$04
bcs @reject
asl a
adc #$08
partner:
tax
bne @chosen
accept:
ldx $6002
bpl @chosen
celeste:
ldx #$12
bit $7ffc
bpl @chosen
inx
inx
chosen:
jmp $ab3f
.org a95b
stx $0768
lda $5fe0
sta $076b
ldy #$0f
variants:
lda $5dad,y
sta $5fe0,y
dey
bpl @variants
rts
"""

COMMIT="""
; Clear the parked partner state only when starting with a vehicle.
lda $0767
sta $6002
cmp #$12
bne @ready
sbc #$12
sta $6d9c
sta $6daa
ready:
lda $5dab
sta $6c05
lda $7ffc
and #$7f
ora $5daa
sta $7ffc
lda $076c
sta $5eaf
ldy #$02
; Retire the menu status cache even if the OK packet is still pending.
sty $0766
restore:
lda $5da4,y
sta $7309,y
lda $5da7,y
sta $73dd,y
dey
bpl @restore
iny
sty $5daa
lda $0769
sta $73f8
jsr $a95b
lda #$c2
sta $0767
; Publish the restored lead before running the foreground loader.
inc $076a
rts
"""

# Expose the owner and availability on the same row as the canonical name.
# The first and last eight cells are outside the full 16-tile name field.
DISPATCH="""
cmp #$d1
bcs @eight
eor #$80
cmp #$11
bcc @old
lda #$fd
jmp $015a
old:
cmp #$09
bne @action
jsr $ab90
action:
jmp $a88a
.org aab3
eight:
"""

STATUS="""
jsr $a9a1
lda $6002
cmp #$16
bne @mike
lda $5fef
asl a
ora #$91
bne @selected
mike:
cmp #$17
bne @notSunny
lda #$10
bne @selected
notSunny:
cmp #$10
bne @ordinary
lda $730b
and #$60
ora #$11
bne @selected
ordinary:
jsr $a9c0
selected:
sta $016a
jsr @status
lda #$80
sta $016c
lda #$a8
sta $016d
lda #$ed
jmp $015a
status:
lda $7307
cmp #$02
bne @exit
ldx $076a
beq @exit
cpx #$03
bcc @valid
exit:
rts
valid:
lda $dc
ora $dd
ora $04ae
ora $0774
bne @done
cpx #$02
bne @available
second:
ldy $7309
beq @brother
regular:
lda $016a
bne @available
cpy #$07
bcs @locked
castle:
cpy #$05
bne @early
lda $5fe7
beq @available
bne @locked
early:
cpy #$02
bne @available
lda $5fee
beq @available
bne @locked
brother:
lda $730a
cmp #$02
bcc @available
sbc #$04
cmp #$04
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
header:
lda $a988,x
sta $04af,x
lda $a98c,x
sta $04b4,x
dex
bpl @header
ldx #$03
copy:
lda $a980,y
sta $04b7,x
iny
dex
bpl @copy
inx
stx $04bb
lda #$0c
sta $04ae
done:
rts
"""
