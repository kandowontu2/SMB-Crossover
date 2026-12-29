"""Extend the private partner set entirely within existing co-op workers."""
from hashlib import sha256
from coop_mario_kernel import assemble


def selector():
    # The ordinary status call already has the raw ID in A. CMP #7 sets
    # carry for 9..14. IDs below seven wrap past all six DEX decisions.
    return assemble("""
eight:
.org a9b0
none:
.org a9b3
tank:
.org a9b6
rygar:
.org a9b9
iceSlot:
.org a9c0
cmp #$13
bne @otherSlot
jmp $ac0b
otherSlot:
cmp #$14
beq @iceSlot
cmp #$19
beq @eight
cmp #$07
beq @rygar
sbc #$09
tax
beq @bass
dex
beq @ryu
dex
beq @tank
dex
beq @scrooge
dex
beq @kirby
dex
bne @none
lda $5fe1
asl a
asl a
asl a
ora #$03
rts
scrooge:
lda $73df
bne @none
lda #$15
rts
bass:
lda $5fe5
and #$20
ora $5feb
bne @none
lda #$8b
rts
ryu:
bit $5fe5
bvs @none
lda #$8d
rts
kirby:
jmp $aa76
.org aa10
""",0xa999)[0x27:]


def direct():
    from coop_second_guest import DIRECT
    # The pointer helper for 5/7/13 reloads Y. Other paths overwrite it.
    # The successful CMP for Dale leaves carry set. Use ADC #6.
    code=DIRECT.replace('cpy #$01','dey').replace('cpy #$03','cpy #$02').replace('cpy #$0b','cpy #$0a')
    code=code.replace('mike:\n','mike:\ncpy #$21\nbne @original\njmp $aa5c\noriginal:\n')
    code=code.replace('dale:\ntxa\nclc\nadc #$07','dale:\ntxa\nadc #$06')
    code=code.replace('ldy #$00\njmp @read','ldy #$00\nbeq @read')
    code=code.split('read:\n')[0]+'read:\n'
    return assemble(code,0xa980)


def install(image):
    from coop_pose_space import install as share
    from coop_kirby_partner import install as mount
    from coop_second_guest import DIRECT
    packed=share(image)
    assert packed['released_bytes']==113
    worker=mount(image)
    journal=[]
    def replace(bank,pc,old,new):
        off=16+bank*8192+(pc&8191)
        assert len(old)==len(new),(bank,hex(pc),len(old),len(new))
        assert image[off:off+len(old)]==old,(bank,hex(pc))
        journal.append(dict(offset=off,before=old.hex(),after=new.hex()))
        image[off:off+len(old)]=new
    replace(119,0xa980,assemble(DIRECT,0xa980),direct())
    old=bytes.fromhex('ad0260 c913 d003 4c0bac c914 f0eb c919 f0c7 c907 f0e0 '
                      'c909 f021 c90a f02a c90b f0d1 c90c d008 addf73 d0c5 a915 60 '
                      'c90e d0be ade15f 0a0a0a 0903 60 ade55f 2920 0deb5f d0ab a98b 60 '
                      '2ce55f 70a3 a98d 60')
    replace(125,0xa9c0,old,selector())
    # X is zero. Reject Meta Knight without changing the lead's variant.
    replace(125,0xaa76,b'\xea'*10,assemble('lda $5fe9\nbne @deny\nlda #$21\nrts\ndeny:\ntxa\nrts',0xaa76))
    return dict(parent_SHA256=packed['parent_SHA256'],candidate_SHA256=sha256(image).hexdigest(),
                shared=packed,kirby=worker,journal=journal)
