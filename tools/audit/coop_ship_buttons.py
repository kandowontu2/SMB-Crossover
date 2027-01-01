"""Controller two ship fire. Reserve B for the upgrade bar."""
import coop_ship_header as prev
from coop_ship_header import at,assemble,read,H,QA
from coop_expansion import CHR,PAGES
from coop_fleet import SHIPS

MOTION="""
txa
sec
sbc #$1d
cmp #$02
bcc @ship
sbc #$17
cmp #$02
bcc @ship
jmp $a7ad
ship:
ldx #$ff
stx $5dab
inx
stx $5d9f
lda $dd
sta $5da0
and #$c0
bpl @reset
dec $5da3
bpl @wait
ldx #$13
reset:
stx $5da3
.hex 2c
wait:
and #$40
store:
sta $5db6
jsr $c4db
jsr $c4db
lda #$02
sta $09
lda $dd
and #$0c
cmp #$08
beq @rise
cmp #$04
bne @done
down:
lda $5d9e
cmp #$d0
bcs @done
jsr $c7dc
bne @done
inc $5d9e
inc $5d9f
dec $09
bne @down
beq @done
rise:
lda $5d9e
beq @done
jsr $c7b2
sec
sbc #$01
jsr $c7ea
bne @done
dec $5d9e
dec $5d9f
dec $09
bne @rise
done:
sec
rts
"""
def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    def patch(lo,hi,body):
        assert len(body)==hi-lo,(hex(lo),len(body),hi-lo)
        out[at(110,lo):at(110,hi)]=body
    # A ship sets the high latch bit on a firing tick and otherwise
    # mirrors B to suppress the standard ground attack edge.
    patch(0xa880,0xa89b,assemble("""
jsr $aabd
lda #$00
sta $5dba
ldy $0768
tya
and #$c5
cmp #$05
beq $a903
cpy #$0e
beq $a8b3
bit $5db6
bmi $a8b7
""",0xa880))
    assert parent[at(110,0xaaac)]==96
    # Incorporate the pending block load into the hit routine. Zero
    # already fails the minimum test. C0/C1 collapse to 60 on shift.
    patch(0xaabd,0xaad7,assemble("""
lda $5dba
cmp #$51
bcc $aaac
cmp #$61
bcc @test
lsr a
cmp #$60
bne $aaac
test:
lda $0781
bne $aaac
lda $0753
beq $aaac
""",0xaabd))
    patch(0xaad7,0xab5e,parent[at(110,0xaad6):at(110,0xab5d)])
    patch(0xab5e,0xab68,assemble("""
cpy #$09
beq $aba1
cpy #$83
bcs $ab84
bcc $abc7
""",0xab5e))
    patch(0xa8ed,0xa8f0,assemble('jsr $ab5e',0xa8ed))
    p=CHR+PAGES[5]*1024+0x2e
    body=assemble(MOTION,0xb42e)
    assert len(body)==0xb4ab-0xb42e
    out[p:p+len(body)]=body
    return bytes(out)


def observe(image,n):
    import coop_mini_walk as m
    def track(t,h):
        assert 'b=n>=40 and n<155,a=false' in t
        return t.replace('b=n>=40 and n<155,a=false',
                         'b=n>=30 and n<55 or n>=115 and n<155,a=n>=55 and n<155').replace(h,h+"""
   qm.motion=qm.motion or {}
   local k=r(0xdd)&192
   local idx=tostring(k)
   local row=qm.motion[idx] or {0,0,0}
   row[1]=row[1]+1
   if r(0x6dac)~=0 or r(0x6dad)~=0 then row[2]=row[2]+1 end
   if r(0x6db6)>=128 then row[3]=row[3]+1 end
   qm.motion[idx]=row
""")
    m.observe(image,SHIPS[n],'shipbuttons'+str(n),transform=track)
    print(read('shipbuttons'+str(n))['checks']['motion'],flush=True)


def verify(parent,image):
    from coop_guest_marios import NAMES,g
    from itertools import product
    from py65.devices.mpu6502 import MPU
    from coop_full_selector import PARTNERS
    m=g.FlightBus(image)
    clocks=0
    for ship in SHIPS:
        m[0x768],m[0x76b]=35,NAMES.index(ship)
        m[0x5d9c:0x5dbd]=bytes(33)
        for pad in (0,64,128,192,64,192,0,128):
            for n in range(45):
                m[0xdd]=pad
                m[0x5d9d],m[0x5d9e]=100,160
                m[0x5dac]=m[0x5dad]=0
                g.tick(m)
                assert m[0xdd]==m[0x5da0]==pad
                m[0xa000:0xc000]=image[at(110,0xa000):at(110,0xa000)+8192]
                g.tick(m,0xa880)
                expected=bool(pad&128 and (clocks%360 in (90,110,130,150,170,225,245,265,315,335,355)))
                assert bool(m[0x5dad])==expected,(ship,pad,n,m[0x5dad],m[0x5db6],m[0x5da3])
                clocks+=1
    def machine(data):
        c=MPU()
        c.memory[0xa000:0xc000]=data[at(110,0xa000):at(110,0xa000)+8192]
        return c
    cpus=list(map(machine,(parent,image)))
    def shot(c,hero,sub,pad,held,block,gate):
        mem=c.memory
        mem[0x768],mem[0x76b]=hero,sub
        mem[0x5d9c:0x5dbd]=bytes(33)
        mem[0x5dba],mem[0x781],mem[0x753]=block,gate,1
        mem[0x5d9d],mem[0x5d9e],mem[0x5daa]=100,128,2
        mem[0x105],mem[0xdd],mem[0x5db6]=2,pad,held
        c.pc,c.sp,c.p,c.a,c.x,c.y=0xa880,244,32,0,0,0
        for _ in range(500):
            if c.pc in (0xa90a,0xa903,0x9ef5):
                return (c.pc,c.sp,mem[0x5d9c:0x5dbd],mem[0x105],mem[0x75],mem[0x5c],mem[0xbd],mem[0x759],mem[0x75b])
            c.step()
        raise AssertionError(hex(c.pc))
    count=0
    for name,pad,held in product((*NAMES,*PARTNERS),(0,64,128,192,72,68),(0,64)):
        if name in SHIPS:continue
        states=[shot(c,PARTNERS.get(name,35),NAMES.index(name) if name in NAMES else 0,pad,held,0,0) for c in cpus]
        assert states[0]==states[1],(name,pad,held,states)
        count+=1
    for b,gate in product(range(256),range(2)):
        assert shot(cpus[0],35,0,64,0,b,gate)==shot(cpus[1],35,0,64,0,b,gate),b
    return dict(other_fire_inputs=count,block_inputs=512,ship_updates=clocks)


CHILD='30c44d5abfecafa0358d9c6c1439cef25fb33fa82370eb2886cb7f06654ceea7'

def build():
    return compose(prev.build())

def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD
    samples={}
    for n,name in enumerate(SHIPS):
        r=read('shipbuttons'+str(n))
        assert r['candidate_SHA256']==CHILD and r['name']==name
        q=r['checks']['motion']
        assert q['64'][0]>10 and q['64'][1:]==[0,0]
        assert q['128'][1]>15 and q['128'][2]>=1 and q['192'][1]>0
        samples[name]=q
    report=dict(candidate_SHA256=CHILD,parent_SHA256=prev.CHILD,mapper_SHA256=PIN,
        private_only=True,checks=verify(parent,image),native=samples,
        scope='Mesen matched ship pairs at opening. Per button mask: samples, live projectile samples, fire requests. CPU comparisons stop at shot update or native block ingress.',
        remaining=['P2 capsule collection, B purchase, upgrades and separate meter',
            'P2 uses shared shot lanes with 20-update fire interval; variant-specific weapons and timing pending'])
    (QA/'coop-shipbuttons-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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
