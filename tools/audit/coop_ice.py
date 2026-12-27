"""Controller-two Popo/Nana poses from the existing Ice Climber atlas."""
from coop_mario_kernel import assemble

ICE=('popo','nana')
IDS=(29,31)

NORMALIZE="""
ldx $5c0b
cpx #$1e
bcc @ready
txa
sbc #$1e
tax
ready:
rts
"""

RENDER="""
; The turtle gateway saved the original C bank and left the partner ID in X.
txa
lsr a
and #$01
adc #$00
sta $06
ldx #$00
lda $5dac
beq @normal
ldx #$14
cmp #$08
bcs @pose
ldx #$12
cmp #$04
bcs @pose
ldx #$0e
bne @pose
normal:
lda $5d9f
beq @ground
ldx #$0c
bne @pose
ground:
lda $dd
and #$03
beq @pose
lda $5da3
lsr a
and #$06
tax
pose:
bit $5da2
bvc @right
inx
right:
lda $c380,x
sta $09
lda $c39e,x
sta $0a
lda $c3bc,x
clc
adc #$c8
jmp PUBLICATION
"""

def mount(image):
    from coop_turtles import publication_address
    start=16+70*8192+0x380
    original=image[start:start+180]
    tables=bytearray()
    for offset in (0,60,120):
        first=original[offset:offset+30]
        assert len(first)==30 and first==original[offset+30:offset+60]
        tables.extend(first)
    normalizer=assemble(NORMALIZE,0xc3da)
    assert len(normalizer)==12
    render=assemble(RENDER.replace('PUBLICATION',f'${publication_address():04x}'),0xc3e6)
    assert len(render)<=78,len(render)
    render=render.ljust(78,b"\xea")
    packed=tables+normalizer+render
    assert len(packed)==180
    hook=16+62*8192+0x8fd
    before=bytes.fromhex('ae0b5c bd80c3 8d066b bdbcc3 8d076b bdf8c3')
    assert image[hook:hook+18]==before,image[hook:hook+18].hex()
    after=bytes.fromhex('20dac3 bd80c3 8d066b bd9ec3 8d076b bdbcc3')
    image[start:start+180]=packed
    image[hook:hook+18]=after
    return [(70,0x380,180),(62,0x8fd,18)]
