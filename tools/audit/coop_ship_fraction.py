"""Free partner code space by encoding ordinary sprite offsets in nibbles."""
import coop_ship_motion as prev
from coop_ship_motion import SHIPS,QA,read,H,assemble,at,CHR,PAGES

def packet(image):
    return bytearray(b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))

def pack(data):
    sizes=[next(k+1 for k,v in enumerate(data[562:575]) if i<v) for i in range(63)]
    result=bytearray()
    for base,index,suffix in ((800,436,'y'),(963,499,'x')):
        left={0,1,2,7,8,9,10,15,16,24,240,248,249,250,255}
        values=[list(range(data[index+i],data[index+i]+size)) for i,size in enumerate(sizes)]
        side=[int(min(seq)>=64 if suffix=='y' else not all(data[base+j] in left for j in seq)) for seq in values]
        pairs=[]
        for group in range(2):
            locations=sorted({k for seq,g in zip(values,side) if g==group for k in seq})
            symbols=sorted(set(data[base+j] for j in locations))
            assert len(symbols)<=16
            pairs.append((locations,symbols))
        if suffix=='x':
            loc=pairs[0][0]
            pad=next(k for k in range(8) if all(loc.index(seq[0])+k!=63 for seq,g in zip(values,side) if g==0))
            loc[:0]=[-1]*pad
        start=0xa320+len(result)
        result.extend(bytes(pairs[0][1]).ljust(16,b'\0')+bytes(pairs[1][1]).ljust(16,b'\0'))
        cut=(len(pairs[0][0])+1)//2
        for g,(locations,symbols) in enumerate(pairs):
            for i,seq in enumerate(values):
                if side[i]==g:
                    data[index+i]=locations.index(seq[0])+2*cut*g
                    if suffix=='x':assert data[index+i]!=63
            ids=[symbols.index(data[base+j]) if j>=0 else 0 for j in locations]+[0]
            result.extend(ids[i]+16*ids[i+1] for i in range(0,len(locations),2))
        code=assemble(f"""
lsr a
tay
lda ${start+31:04x},y
bcc @low
lsr a
lsr a
lsr a
lsr a
low:
and #$0f
cpy #${cut+1:02x}
bcc @lookup
ora #$10
lookup:
tay
lda ${start:04x},y
rts
""",0xa320+len(result))
        pc=0xa320+len(result)
        result.extend(code)
        if suffix=='y':yaddr=pc
        else:xaddr=pc
    code=assemble(f"""
adc $04
jsr ${yaddr:04x}
sta $06
lda $5d9e
sec
sbc $06
sta $0200,x
lda $07
clc
adc $05
jsr ${xaddr:04x}
ldy $08
beq @normal
sta $06
lda #$08
sec
sbc $06
normal:
ora #$00
""",0xa0fa)
    assert len(code)<=39
    data[250:289]=code.ljust(39,b'\xea')
    return result


def compose(parent,*,flight=True):
    assert H(parent)==prev.CHILD
    data=packet(parent)
    buf=pack(data)
    origin=0xa320+len(buf)
    if flight:
        body=assemble("""
cpy #$35
beq @both
lda $dd
and #$03
beq @both
lda $dd
and #$0c
beq @both
ldx #$00
lda $dd
lsr a
jsr @step
bcc @vertical
jsr $c4db
vertical:
ldx #$01
lda $dd
lsr a
lsr a
lsr a
step:
lda $5da6,x
bcc @minus
adc #$b4
sta $5da6,x
rts
minus:
sbc #$b4
sta $5da6,x
bcc @yes
clc
rts
yes:
sec
rts
both:
jsr $c4db
sec
rts
""",origin)
        buf.extend(body)
        source=prev.SOURCE.replace('eor #$01\ncmp #$01\nlda #$ff\nadc #$00\nora #$fe\nsta $5d9f',
            'ldx #$fe\ncmp #$01\nbne @pitY\ninx\npitY:\nstx $5d9f')
        source=source.replace('jsr $c4db',f'jsr ${origin:04x}').replace('sta $5da0\nand #$0c','sta $5da0\nbcc @done\nand #$0c')
        code=assemble(source,0xb400)
        assert len(code)<=271,len(code)
        data[0x1400:0x150f]=code.ljust(271,b'\xea')
    assert len(buf)<=363,len(buf)
    data[800:1163]=buf.ljust(363,b'\xea')
    out=bytearray(parent)
    for k,p in enumerate(PAGES):
        pos=CHR+1024*p
        out[pos:pos+1024]=data[k*1024:k*1024+1024]
    return bytes(out)


def observe(image,n):
    from unittest.mock import patch
    import coop_mini_walk as mini
    original=mini.observe
    def route(*args,transform,**kw):
        def change(t,h):
            t=transform(t,h).replace('qm.shipMotion=true','qm.shipFractions=true')
            a=t.index(' local pad={up=n>=54')
            b=t.index('a=n>=40 and n<115',a)
            t=t[:a]+"""
 local pad={up=n>=44 and n<65 or n>=75 and n<87,
  down=n>=65 and n<75 or n>=116 and n<165,
  right=n>=44 and n<55 or n>=65 and n<71 or n>=82 and n<87,
  left=n>=55 and n<61 or n>=71 and n<82,
  """+t[b:]
            return t.replace('r(0x6da3),r(0x71f),r(0x6db6)',
                'r(0x5c54),r(0x5c8c),r(0x6da6),r(0x6da7)')
        return original(*args,transform=change,**kw)
    with patch.object(mini,'observe',route):
        prev.observe(image,n,'fraction')


def mixed(image,n):
    from unittest.mock import patch
    import coop_mini_walk as mini
    original=mini.observe
    def route(*args,transform,**kw):
        def change(t,h):
            t=transform(t,h).replace('qm.shipMotion=true','qm.shipPartner=true')
            return t.replace('r(0x5da3),r(0x71f),r(0x5db6)',
                'r(0x5da6),r(0x5da7),r(0x71f)')
        return original(args[0],args[1],'shipfraction-ground'+str(n),transform=change,**kw)
    with patch.object(mini,'observe',route):
        prev.mixed(image,n)


def points(parent,image):
    from py65.devices.mpu6502 import MPU
    a,b=packet(parent),packet(image)
    cpus=[MPU() for _ in range(2)]
    for cpu,data in zip(cpus,(a,b)):
        cpu.memory[0xa000:0xb800]=data
    maximum=count=0
    for layout in range(63):
        size=next(j+1 for j,v in enumerate(a[562:575]) if layout<v)
        for side in (0,64):
            for part in range(size):
                samples=[]
                for cpu,data in zip(cpus,(a,b)):
                    m=cpu.memory
                    m[4],m[5]=data[436+layout],data[499+layout]
                    m[7],m[8],m[0x5d9e]=part+2,side,175
                    cpu.pc,cpu.sp,cpu.x,cpu.y,cpu.a,cpu.p=0xa0fa,245,36,part+2,part+2,32
                    cpu.processorCycles=0
                    for _ in range(90):
                        if cpu.pc==0xa121:break
                        cpu.step()
                    assert cpu.pc==0xa121 and cpu.sp==245 and cpu.x==36
                    samples.append((cpu.a,cpu.p&128,m[0x224]))
                assert samples[0]==samples[1],(layout,side,part,samples)
                maximum=max(maximum,cpus[1].processorCycles-cpus[0].processorCycles)
                count+=1
    return dict(layouts=63,mirror_coordinates=count,max_extra_cycles_per_piece=maximum)

def phases(image):
    from coop_guest_marios import NAMES,g
    from itertools import product
    m=g.FlightBus(image)
    count=0
    for name in SHIPS:
        m[0x768],m[0x76b]=35,NAMES.index(name)
        for pad,frac in product((1,2,4,8,5,6,9,10),range(256)):
            m[0xdd]=pad
            m[0x5d9d],m[0x5d9e]=96,144
            m[0x5da6],m[0x5da7]=frac,255-frac
            g.tick(m)
            step=181 if pad in (5,6,9,10) and name!=SHIPS[0] else 256
            assert m[0x5d9d]*256+m[0x5da6]==96*256+frac+step*(bool(pad&1)-bool(pad&2))
            assert m[0x5d9e]*256+m[0x5da7]==144*256+255-frac+step*(bool(pad&4)-bool(pad&8))
            count+=1
    return count


CHILD='8040d66fd22b6c1f70c584441c94d4208fa05abb9d7e00b203bcca7114b2f7a6'

def build():
    return compose(prev.build())

def qualify():
    import json
    import coop_partner_cane as cane
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=prev.CHILD,mapper_SHA256=PIN,
        sprite_layouts=points(parent,image),render_cases=cane.render(parent,image),
        phase_cases=phases(image),other=prev.compare(parent,image),native={},
        scope='Mesen opening, normal starting speed in unobstructed air. No full stage or hardware qualification.',
        remaining=['Capsules, upgrades, P2 meter and individual weapons','Terrain collisions and respawn behavior'])
    assert proof['render_cases']==5940 and proof['phase_cases']==8192
    for n,ship in enumerate(SHIPS):
        pair=read('shipmotion-fraction'+str(n))
        mixed_row=read('shipfraction-ground'+str(n))
        for src in (pair,mixed_row):
            assert src['candidate_SHA256']==CHILD and src['name']==ship
            chk=src['checks']
            assert chk['readback']==6144 and chk['cookie']==165
            assert [r[0] for r in chk['motion']]==list(range(35,113))
            assert any(r[-1] or r[-2] for r in chk['motion'])
        matched=pair['checks']['motion']
        assert {r[2]&15 for r in matched}>={5,6,9,10}
        for r in matched:
            assert r[1]==r[2] and r[5]-r[3]==16 and r[6]-r[4]==40
            assert r[10:12]==r[12:14]
        ground=mixed_row['checks']['motion']
        for a,b in zip(ground,ground[1:]):
            mask=b[2]&15
            assert mask in (0,1,8,9)
            step=181 if mask==9 and n else 256
            assert (b[5]+b[12]-a[5]-a[12])*256+b[10]-a[10]==(step if mask&1 else 0)
            assert (a[6]-b[6])*256+a[11]-b[11]==(step if mask&8 else 0)
        proof['native'][ship]=dict(matching_updates=len(matched),mario_updates=len(ground),
            diagonal_inputs=sorted({r[2]&15 for r in matched if r[2]&3 and r[2]&12}))
    (QA/'coop-shipfraction-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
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
