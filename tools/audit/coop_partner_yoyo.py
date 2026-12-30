"""Hand-relative P2 Mike yo-yo, reusing PRG119's pose pointer space."""
from pathlib import Path
from unittest.mock import patch
import coop_partner_swing as prev
import coop_second_guest as guest
import coop_rygar_pair as pair
from coop_rygar_pair import at,H,QA,assemble
from coop_expanded_gate import read
from itertools import product
from py65.devices.mpu6502 import MPU


CHILD='804086bedf24b597bf3c605c31c957a3253ec32a3ca50fc62619f33c365c59d1'

def throws(tag,lead):
    result=read('rygar-'+tag)
    assert result['passed'] and result['candidate_SHA256']==CHILD and lead in result['rows']
    t=result['trace']
    assert all(r[2]==17 and not r[10] for r in t)
    launches=[k for k,r in enumerate(t) if r[5] and r[8]==3]
    assert len(launches)==3
    retained=[]
    by_update={r[0]:k for k,r in enumerate(t)}
    gaps=[]
    for start,left in zip(launches,(False,True,True)):
        for age,dx in enumerate(reach()):
            update=t[start][0]+age
            if update not in by_update:
                gaps.append(update)
                continue
            k=by_update[update]
            r=t[k]
            assert r[5] and r[8]==age+3 and bool(r[9]&64)==left
            assert r[6]-r[3]==(8-dx if left else dx) and r[7]==r[4]
            if [r[7],88,3,r[6]] not in r[12]:
                assert r[12]==t[k-1][12] and len(r[12])==1
                retained.append(r[0])
        assert t[by_update[t[start][0]+12]][5]==0
    # With two Mikes, input polling skips update 43. The next sprite
    # still shows the maximum extension. Require the following refresh.
    assert (gaps,retained)==(([43],[44]) if lead=='MIKE JONES' else ([],[]))
    return dict(lead=lead,launches=[t[k][0] for k in launches],unsampled=gaps,prior_sprite_positions=retained)

def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and read('swing-gate')['candidate_SHA256']==H(parent)
    for pose in ('standing','duck'):
        row=read('rygar-yoyo-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-swing-'+pose)['trace']
    stage=read('yoyo-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
                private_only=True,reach=list(reach()),poses=poses(parent,image),
                screen_edges=edges(image),launch_inputs=launches(parent,image),
                throws=[throws('yoyo','MARIO'),throws('yoyo-double','MIKE JONES')],
                scope='P2 yo-yo motion. Shared ring artwork, ordinary projectile contacts. No hardware test.')
    (QA/'coop-yoyo-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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
# AB42 tests owner 17 and enters with C set. The common host starts the
# throw at x+8 or x+0 with age 3. From the second update through catch
# supply the hand displacement instead of a constant shot velocity.
HAND="""
lda $5dad
beq @done
lda #$40
sta $5db6
ldx $5db3
inc $5db3
lda $ac17,x
beq @set
bit $5da2
bvc @set
eor #$ff
adc #$08
set:
sta $5dad
jmp $acd8
done:
rts
"""

# Carry is clear on the left. On the right an extra pixel in this
# overflow test rejects X=255, already clipped by the host at 248.
ANCHOR="""
lda $5d9d
sta $5daf
adc $5dad
ror a
eor $5dad
bpl @inside
lda #$00
sta $5dad
rts
inside:
lda $5d9e
sta $5db1
jmp $a979
"""
CAMERA="lda $071f\nsta $5db7\nrts"

# Keep the host's B edge latch, except for Tank's continuous fire.
# CMP/LSR supplies the carry for origin X. Reuse the initial age of
# three as the X bias and skip the launch height adjustment for Mike.
LAUNCH="""
cpy #$0e
beq @test
lda $dd
and #$40
cmp $5db6
sta $5db6
beq @run
tya
lsr a
bcs @test
lda $5daa
cmp #$02
bne @run
test:
bit $dd
bvc @run
ldx #$01
search:
lda $5dac,x
beq @free
dex
bpl @search
bmi @run
free:
lda #$04
bit $5da2
bvc @right
lda #$fc
right:
sta $5dac,x
lda #$03
sta $5db2,x
adc $5d9d
sta $5dae,x
lda $5d9e
cpy #$11
beq @height
sec
sbc #$08
height:
sta $5db0,x
lda $dd
and #$0c
beq @store
jsr $ab5d
store:
sta $5db4,x
lda $0105
ora #$20
sta $0105
.org a8fb
run:
"""

def reach():
    raw=Path('src/mike_jones_weapons.s').read_text()
    return bytes(map(int,raw.split('YoyoReach:.byte ')[1].splitlines()[0].split(',')))

# A980 has already loaded Y and decremented it for these three IDs.
# Only the first two Simon frames are AB pointers. Store Simon first.
LOOKUP=guest.PARTNER_POINTER.split('pose:')[0].replace('ldy $0768','')+"""
pose:
cpy #$0c
beq @table
txa
cpy #$06
bcc @base
adc #$04
base:
adc #$05
tax
table:
lda $ac0b,x
sta $09
cpx #$02
lda #$ab
adc #$00
sta $0a
rts
"""

def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    def change(pc,old,new):
        k=at(119,pc)
        assert parent[k:k+len(old)]==old,(hex(pc),parent[k:k+len(old)].hex(),bytes(old).hex())
        assert len(new)<=len(old),(hex(pc),len(new),len(old))
        out[k:k+len(old)]=new.ljust(len(old),b'\xea')
    ptr=guest.link_extension()
    assert len(ptr)==208
    lows=[]
    for group in (20,0,10):
        for k in range(group,group+5):
            assert ptr[k+5]==(171 if len(lows)<2 else 172)
            lows.append(ptr[k]-(3 if ptr[k+5]==172 else 0))
    arc=reach()
    assert len(arc)==12 and arc[0]==8 and min(arc[1:])>8
    change(0xac0b,ptr+assemble(guest.DISC.split('return:')[1],0xacdb),
           bytes(lows)+arc[1:]+bytes([0])+ptr[30:]+assemble(ANCHOR,0xacd8))
    change(0xab60,assemble(guest.PARTNER_POINTER,0xab60),assemble(LOOKUP,0xab60))
    change(0xab42,assemble(guest.POINTER,0xab42),assemble(guest.POINTER.replace('$aa98','$aa95'),0xab42))
    change(0xaa95,b'\xea'*3+assemble(guest.YOYO,0xaa98),assemble(HAND,0xaa95))
    # Test sign XOR carry once, instead of separate positive/negative adds.
    source=guest.GUEST.split('header:\n')[1]
    draw=source.split('ora #$00\nbmi @negative')[0]+'''sta $03
clc
adc $5d9d
sta $0203,x
ror a
eor $03
bpl @advance
hide:
'''+source.split('hide:\n')[1]
    change(0xa8d5,assemble(source,0xa8d5)+b'\xea',assemble(draw+'\n.org a979\n'+CAMERA,0xa8d5))
    k=at(110,0xa897)
    assert parent[k:k+4]==bytes.fromhex('a5dd2940')
    assert parent[k+100:k+105]==bytes.fromhex('a201200aa9')
    out[k:k+100]=assemble(LAUNCH,0xa897)
    return bytes(out)

def build():
    return compose(prev.build())

def route(text,old=pair.route):
    text=old(text)
    a=text.index(' for i=1,12 do')
    b=text.index(' qm.pair_selection=',a)
    text=text[:a]+"""
 if r(0x7309)==0 then edge(4) end
 for i=1,7 do
  if r(0x7309)==15 then break end
  edge(1)
 end
 assert(r(0x7309)==15 and r(0x6002)==16 and r(0x730b)&96==0)
"""+text[b:]
    return (text.replace('right=p==1,up=p==8','right=p==1,up=p==8,down=p==4')
            .replace('and (n%3==0 or n==35)','')
            .replace('r(i)<224 and r(i)>32','r(i)<224 and r(i)>32 and r(i+1)==88')
            .replace('r(0x14e),p,o','r(0x5db3),r(0x5da2),r(0x5dac),r(0xdd),o'))

def native(image,tag='yoyo',lead='MARIO'):
    with patch.object(pair,'route',route):
        pair.native(lambda:image,lead,tag)

def goomba(image):
    import coop_rygar_goomba as target
    def approach(text):
        return target.route(text,route).replace('g-x<=49','g-x<=42')
    with patch.object(pair,'route',approach):
        pair.native(lambda:image,'MARIO','yoyo-goomba')
    check_goomba(image)

def check_goomba(image):
    report=read('rygar-yoyo-goomba')
    assert report['passed'] and report['candidate_SHA256']==H(image)
    trace=report['trace']
    hit=next(k for k,r in enumerate(trace) if r[4]>=32)
    assert [r[8]-r[2] for r in trace[hit-4:hit+1]]==list(reach()[:5])
    assert trace[hit-1][4]==0 and trace[hit][3]-trace[hit][2]>32
    assert trace[hit][6]==0 and all(r[10]==192 and r[11]==0 for r in trace)

def cpu_for(image,bank):
    cpu=MPU(memory=bytearray(65536))
    addr=at(bank,0xa000)
    cpu.memory[0xa000:0xc000]=image[addr:addr+8192]
    return cpu

def run(cpu,addr,stops=(0x8000,)):
    cpu.pc,cpu.sp,cpu.p=addr,244,32
    cpu.stPushWord(0x7fff)
    for _ in range(1600):
        if cpu.pc in stops:return
        cpu.step()
    raise AssertionError(hex(cpu.pc))

def launches(parent,image):
    from coop_full_selector import PARTNERS
    cpus=[cpu_for(rom,110) for rom in (parent,image)]
    count=0
    for hero,left,tier,pad,held,free in product(sorted(set(PARTNERS.values())|{35}),
            (0,64),range(3),(0,8,64,65,68,69,72,74,76),(0,64),range(3)):
        states=[]
        for cpu in cpus:
            m=cpu.memory
            m[0x5d9c:0x5dbd]=bytes(33)
            m[0x768],m[0x5daa],m[0xdd],m[0x5da2]=hero,tier,pad,left
            m[0x5d9d],m[0x5d9e],m[0x5d9f]=240,180,tier
            m[0x5dac:0x5dae]=bytes((4 if free==0 else 0,4 if free<2 else 0))
            m[0x5db6],m[0x105]=held,0
            run(cpu,0xa880,(0xa90a,0xa903))
            states.append((m[0x5d9c:0x5dbd],m[0x105],cpu.sp,cpu.pc))
        if hero==17 and pad&64 and free and not held:
            assert states[0][0][19+free]==172
            states[0][0][19+free]=180
        assert states[0]==states[1],(hero,left,tier,pad,held,free,states)
        count+=1
    return count

def poses(parent,image):
    cpus=[cpu_for(rom,119) for rom in (parent,image)]
    count=0
    for hero,left,age,x,pad,air,slots in product((5,7,13),(0,64),range(13),
            (0,15,120,235,255),(0,1),(0,251),(0,2,60)):
        states=[]
        for cpu in cpus:
            m=cpu.memory
            m[0x200:0x300]=bytes([31])*256
            m[0x210:0x210+4*slots:4]=bytes([248])*slots
            m[0x768],m[0x5da2],m[0x5dac]=hero,left,age
            m[0x5d9d],m[0x5d9e],m[0xdd]=x,140,pad
            m[0x5d9f],m[0x5da3]=air,4
            m[0x146:0x150]=bytes(10)
            m[0x73e7]=m[0x73ee]=0
            run(cpu,0xa980)
            states.append((m[0x200:0x300],m[0x146:0x150],m[0x73e7],m[0x73ee],cpu.sp))
        assert states[0]==states[1],(hero,left,age,x,pad,air,slots)
        count+=1
    return count

def edges(image):
    cpu=cpu_for(image,119)
    host=cpu_for(image,110)
    count=0
    for x,left,age in product(range(241),(0,64),range(1,13)):
        m=cpu.memory
        m[0x768],m[0x5dad],m[0x5db3],m[0x5da2]=17,4,age+2,left
        m[0x5d9d],m[0x5d9e],m[0x71f],m[0x5db7]=x,128,age%2,255
        m[0x13c]=age%2
        run(cpu,0xab42)
        assert cpu.a==age%2 and m[0x5db6]==64
        host.memory[:0x8000]=m[:0x8000]
        host.memory[0x200:0x300:4]=bytes([248])*64
        run(host,0xa880)
        h=host.memory
        if age==12:
            assert h[0x5dad]==0
        else:
            dx=reach()[age]
            target=x+(8-dx if left else dx)
            assert bool(h[0x5dad])==(0<=target<248),(x,left,age,target,h[0x5dad])
            if h[0x5dad]:assert (h[0x5daf],h[0x5db1])==(target,128)
        count+=1
    return count

