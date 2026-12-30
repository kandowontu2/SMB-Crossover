"""Two-player card with centered player groups and a faster guest sprite clear."""
import coop_lives_pair as card
import coop_partner_yoyo as prev
from coop_lives_pair import H,at,assemble
from coop_expanded_gate import QA,read
from unittest.mock import patch

SPARSE=bytes.fromhex('a917850bade006186913c9189002e9188de00620d2b6ade006902118690dc9189002e918f00fa8bee106f0032094a0c60b10e8301d2061a2a900f0f338e90db0026918f010a8bee106f0032094a0c60b10ea4cbaa12061a2a900f0f2')
LEGACY=bytes.fromhex('a917850bade006186913c9189002e9188de00620d2b6ade006b02c38e90db0026918f015a8bee106f009e0fcb0054820f1a368c60b10e4302c2061a2a900f0f32061a2a900f01a18690dc9189002e918f0eea8bee106f009e0fcb0054820f1a368c60b10e2')
# The first JSR leaves either $A03A or $A157 on the stack. Both
# paths already use the same seed, direction, firebar and empty guards.
# The only difference inside the loop is the occupied-slot callback.
CALLBACK="""
cpx #$fc
bcs @skip
pha
tsx
lda $0104,x
cmp #$50
ldx $06e1,y
tya
bcc @sparse
jsr $a3f1
pla
rts
sparse:
jsr $a09e
pla
skip:
rts
"""
# Only called after the ready publisher and before the P2 draw. Use
# two symmetric groups spanning X=24..232, clear of the world number.
CENTER="""
loop:
lda $0203,y
sec
sbc #$48
sta $0203,y
iny
iny
iny
iny
bne @loop
lda #$c5
sta $04b4
rts
"""
# A02E supplies X=28 and A=F8. Each pass hides one sprite per group
# of eight. The last LDX/LDA restores the original X and result flags.
FAST='loop:\n'+''.join(f'sta ${0x200+k*32:04x},x\n' for k in range(8))+"""
dex
dex
dex
dex
bpl @loop
ldx #$00
lda #$f8
rts
"""

def edits():
    worker=card.worker_source().replace('lda #$b0\nsta $5d9d','jsr $a07f\nlda #$a8\nsta $5d9d')
    with patch.object(card,'worker_source',lambda:worker):
        ranges=list(card.edits())
    assert SPARSE[:25]==LEGACY[:25]
    # Keep A038/A155 and A094/A09E external entry addresses unchanged.
    # The old loop jumps to A1BA after negative traversal, and in the
    # positive direction branches to that JMP. Replace it with RTS and
    # retarget the two backward branches that cross the shortened tail.
    body=SPARSE[25:].replace(bytes.fromhex('2094a0'),bytes.fromhex('2077a1'))
    assert body.endswith(bytes.fromhex('4cbaa12061a2a900f0f2'))
    body=body[:-10]+bytes.fromhex('602061a2a900f0f4')
    # The positive direction and negative zero-turn branches both cross
    # the old final JMP site only if they target the last firebar handler.
    body=body.replace(bytes.fromhex('f010a8'),bytes.fromhex('f00ea8'))
    sparse=bytes.fromhex('205ba14cbaa1')+body+assemble(CENTER,0xa07f)
    assert len(sparse)==len(SPARSE)
    legacy=bytes.fromhex('205ba14cbaa1')+SPARSE[:25]+bytes.fromhex('4c3ea0')
    assert len(legacy)==34
    legacy+=assemble(CALLBACK,0xa177)
    fast=0xa155+len(legacy)
    legacy+=assemble(FAST,fast)
    assert len(legacy)<=len(LEGACY),len(legacy)
    # Empty guard originally discards its own return and jumps to A1BA.
    # It now returns through the shared iterator's entry veneer.
    ranges[1]=(at(4,0xa02e),bytes.fromhex('a200a9f8202ca3'),bytes(assemble(f'ldx #$1c\nlda #$f8\njsr ${fast:04x}',0xa02e)))
    return ranges+[(at(4,0xa038),SPARSE,sparse),(at(4,0xa155),LEGACY,legacy.ljust(len(LEGACY),b'\xea')),
                   (at(4,0xb6f9),bytes.fromhex('4cbaa1'),bytes.fromhex('60eaea'))]

def compose(parent):
    assert H(parent)==prev.CHILD
    image=bytearray(parent)
    for pos,old,new in edits():
        assert len(old)==len(new) and image[pos:pos+len(old)]==old,(hex(pos),image[pos:pos+len(old)].hex())
        image[pos:pos+len(old)]=new
    return bytes(image)

def build():
    return compose(prev.build())

def order(parent,image):
    """Compare both live slot walkers including the actual empty guard."""
    from itertools import product
    from py65.devices.mpu6502 import MPU
    cpus=[]
    for data in (parent,image):
        bank=at(4,0xa000)
        m=bytearray(65536)
        m[0xa000:0xc000]=data[bank:bank+8192]
        cpus.append(MPU(memory=m))
    count=0
    for entry,seed,flip,occupied in product((0xa038,0xa155),range(24),range(2),range(26)):
        runs=[]
        for cpu in cpus:
            m=cpu.memory
            m[0x6e0:0x6f9]=bytes([seed])+bytes(24)
            m[14]=flip
            m[23]=27 if occupied==24 else 0
            m[0x7eb4]=0
            if occupied==25:m[0x6e2:0x6f9]=bytes(range(233,256))
            elif 1<=occupied<=23:m[0x6e1+occupied]=65
            cpu.pc,cpu.sp,cpu.p=entry,217,32
            events=[]
            for _ in range(1500):
                if cpu.pc==0xa1ba:break
                if cpu.pc in (0xa09e,0xa3f1,0xa261):
                    events.append((cpu.pc,cpu.y,cpu.x,m[11]))
                    cpu.pc=cpu.stPopWord()+1
                    cpu.a,cpu.x,cpu.y,cpu.p=81,95,29,97
                else:cpu.step()
            assert cpu.pc==0xa1ba and cpu.sp==217,(entry,seed,flip,occupied,hex(cpu.pc))
            runs.append((events,cpu.a,cpu.x,cpu.y,m[11],m[0x7eb4]))
        assert runs[0]==runs[1],(entry,seed,flip,occupied,runs)
        count+=1
    return count

CHILD='d4ed3c233bc02dae2c79f7249cbe096d1f9318d1a34d2beae5b7716468fed63a'

def qualify():
    import json
    import coop_card_native as native
    import check_coop_lives_pair as cpu
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and read('yoyo-gate')['candidate_SHA256']==H(parent)
    native.original(parent)
    undo=bytearray(image)
    for pos,old,new in reversed(edits()):
        assert undo[pos:pos+len(new)]==new
        undo[pos:pos+len(old)]=old
    assert undo==parent
    cards={}
    for label,players in [('leo',[19,137,0]),('mario',[0,137,0]),('mike',[16,17,0]),
                          ('dk',[28,35,11]),('last',[0,0,0]),('out',[0,0,0])]:
        grant={'last':0,'out':255}.get(label,2)
        test=image if grant==2 else native.reserves(image,grant)
        r=read('rygar-fast-'+label)
        assert r['passed'] and r['candidate_SHA256']==H(test)
        c=r['trace'][0]
        assert c['players']==players+[2,grant,3] and c['mask']&24==24
        assert c['ready']['task']==6 and c['visible']['task']==7
        assert c['ready']['state']==c['visible']['state']==[0]*33
        count=(grant+1)&255
        cells=[(x,t) for x,t in enumerate(c['lines'][2]) if t!=36]
        assert cells==[(7,41),(10,3),(25,41),(28,count)],cells
        for start,end in ((1,7),(18,25)):
            assert any(start*8<=p[3]<end*8 for p in c['oam'])
            assert sum(sum(row[start:end]) for row in c['bands'][4:8])>0
        cards[label]=dict(players=c['players'],lives=[3,count],seeded=grant!=2,
                          frame=c['frame'],test_SHA256=H(test))
    lag={}
    for pose in ('standing','duck'):
        row=read('rygar-fastcard-'+pose)
        before=read('rygar-yoyo-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert before['candidate_SHA256']==H(parent)
        lag[pose]=[r['rows']['LEONARDO']['receipt']['native_lag_NMI'] for r in (before,row)]
        assert lag[pose][1]<=lag[pose][0]
    stage=read('fastcard-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
                private_only=True,cards=cards,simulated=cpu.check(image),
                clear=card.clear_checks(parent,image),slot_order_cases=order(parent,image),
                rygar_lag_before_after=lag,stage_leads=['MARIO','LUIGI'],
                scope='Mesen initial cards, two seeded P2 grants, 1-1 transitions. CPU slot tests stub draw callbacks. P2 uses gameplay art and shared palettes. Counts use native crown format through 19. No hardware test.')
    (QA/'coop-card-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (prev.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
