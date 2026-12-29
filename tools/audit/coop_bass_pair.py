"""Private co-op automatic buster and machine gun. Same RAM12 allocation."""
import coop_machine_pair as base
from coop_machine_pair import START,H,QA,CHR,PAGES,assemble,g,patch,json,walk,at,read,product

# 99/22 = 4.5 updates, 99/15 = 6.6. A full pool still advances time.
# X and A are dead on entry to the shared guest vertical movement.
CODE="""
cmp #$8b
beq @bass
cmp #$83
beq @soldier
cmp #$85
bne @other
soldier:
lda $5daa
cmp #$01
bne @reset
; Both successful comparisons leave C set through BIT and LDX.
lda #$0e
bne @held
bass:
lda #$15
held:
bit $dd
bvc @reset
ldx $5db6
beq @reset
adc $5db8
cmp #$63
bcc @save
sbc #$63
ldx #$00
stx $5db6
; BIT absolute skips LDA #0 on rollover, keeping the remainder.
.hex 2c
reset:
lda #$00
save:
sta $5db8
direct:
jmp $c4b9
other:
"""+g.GROUND.replace('beq @rygar\njmp $c4b9','bne @direct')

def compose(parent):
    assert H(parent)==base.CHILD
    packet=bytearray(b''.join(parent[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))
    end=g.duck.PRE+len(assemble(g.duck.SETUP,g.duck.PRE))
    entry=g.ENTRY+len(assemble(g.GROUND,g.ENTRY))
    old=assemble(base.CODE,START)+assemble(g.GROUND,g.ENTRY)+assemble(g.SETUP,entry)
    new=assemble(CODE,START)
    setup=START+len(new)
    new+=assemble(g.SETUP,setup)
    assert packet[START-0xa000:end-0xa000]==old.ljust(end-START,b'\xea')
    assert len(new)<=end-START,(len(new),end-START)
    packet[START-0xa000:end-0xa000]=new.ljust(end-START,b'\xea')
    p=g.START-0xa000
    assert packet[p:p+3]==assemble(f'jsr ${entry:04x}',g.START)
    packet[p:p+3]=assemble(f'jsr ${setup:04x}',g.START)
    out=bytearray(parent)
    pos=CHR+PAGES[2]*1024
    out[pos:pos+1024]=packet[2048:3072]
    return bytes(out)

def build():
    return compose(base.build())

CHILD='4d91342ba5e1c824278cd1fe385e91dfdb1d80d4889398271e13c1c661a7aa28'

def native(image):
    assert H(image)==CHILD
    base.rygar(image,'rapid')
    for hero in ('bass','bill','lance'):
        base.native(image,hero=='lance',bass=hero=='bass',prefix='rapid')
    w=walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='rapid')
    w.wall.partners(builder=lambda:image,digest=CHILD,receipt='coop-rapid-opening.json')

def qualify():
    parent=base.build()
    assert H(parent)==read('machine-gate')['candidate_SHA256']
    base.verify(parent,compose(parent),walk.f.raw_input(),CHILD,'rapid',True)

def install():
    base.install_checked(build,'rapid',base.CHILD,CHILD,81)
