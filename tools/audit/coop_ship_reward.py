"""Partner shot attribution and native reward slot experiments."""
import coop_vic_blocks as prev
from coop_vic_blocks import QA,H,at,assemble,read
from py65.devices.mpu6502 import MPU
from itertools import product
PARENT=prev.CHILD

def attribution(parent):
    assert H(parent)==PARENT
    out=bytearray(parent)
    def get(a,b):
        return parent[at(110,a):at(110,b)]
    def put(a,b,src):
        assert len(src)==b-a
        out[at(110,a):at(110,b)]=src
    # Y+8 and Y+11 never wrap after the $e8 bound. Fold the subsequent
    # subtraction of 32 into each caller. Both callers have carry clear.
    for pc,offset in ((0xa93e,8),(0xa96c,11)):
        assert get(pc,pc+5)==bytes((105,offset,32,5,170))
        out[at(110,pc+1)]=224+offset
    # Hold the X page carry while shifting the column, before calculating
    # the page parity. The aligned tile row remains in $09.
    tile=assemble("""
cmp #$d0
bcs @air
and #$f0
sta $09
lda $5dae,x
adc #$04
adc $071f
php
lsr a
lsr a
lsr a
lsr a
ora $09
tay
plp
lda $071d
adc #$00
lsr a
bcc @even
lda $03d0,y
bcs @filter
even:
lda $0300,y
filter:
beq @solid
and #$fe
cmp #$c2
solid:
rts
air:
lda #$00
rts
""",0xaa05)
    assert len(tile)==51
    put(0xaa05,0xaa38,tile)
    assert get(0xa98a,0xa98d)==bytes.fromhex('203caa')
    put(0xa98a,0xa98d,bytes.fromhex('2038aa'))
    # Subtract once and reject borrow. Return a tagged slot in Y above
    # every valid terrain index. Keep both projectile lanes intact.
    prefix=bytearray(get(0xaa3c,0xaa76))
    for k in (0xaa42,0xaa4c,0xaa5a,0xaa60,0xaa6e):
        prefix[k-0xaa3c+1]-=1
    body=assemble("""
sec
sbc $09
bcc @skip
cmp #$14
bcs @skip
lda $5db0,y
adc #$0b
cmp $be,x
bcc @skip
sbc $be,x
cmp #$14
bcc @impact
skip:
dex
bpl $aa3c
tya
tax
clc
rts
impact:
tya
pha
lda $04
pha
lda $0d
pha
stx $04
jsr $9a8f
lda $04
ora #$d0
tay
""",0xaa72)
    put(0xaa38,0xaaa3,prefix+body)
    # Kind's two special-case exits still target the CLC/RTS pair.
    for pc in (0xaab2,0xaab6):
        assert get(pc,pc+2)==assemble('beq $aa94',pc)
        put(pc,pc+2,assemble('beq $aa8f',pc))
    return bytes(out)


def contact_checks(parent,child):
    cpus=[]
    for image in (parent,child):
        m=bytearray(65536)
        p=at(110,0xa000)
        m[0xa000:0xc000]=image[p:p+8192]
        m[0x9a8f]=96
        cpus.append(MPU(memory=m))
    count=0
    for hero,slot,enemy,kind,delta,scroll in product((0,9,35,137),range(2),range(6),
            (0,2,6,8,21,45),(-14,-13,0,6,7),(0,231)):
        traces=[]
        for c in cpus:
            m=c.memory
            m[0x10:0x26]=bytes(22)
            m[0x10+enemy]=1
            m[0x17+enemy]=kind
            m[0x76+enemy]=(96+delta+scroll)%256
            m[0x5d+enemy]=(96+delta+scroll)//256
            m[0xbe+enemy]=100
            m[0xa5+enemy]=1
            m[0x13c]=1
            m[0x768],m[0x76b]=hero,29 if hero==35 else 0
            m[0x71f]=m[0x5db7]=scroll
            m[0x5dac:0x5db6]=bytes((128,128,96,96,100,100,128,128,0,0))
            c.pc,c.x,c.p,c.sp=0xa90a,slot,32,244
            c.stPushWord(0x7ffe)
            hits=[]
            for _ in range(400):
                if c.pc==0x7fff:break
                if c.pc==0x9a8f:hits.append((m[4],c.x))
                c.step()
            assert (c.pc,c.x,c.sp)==(0x7fff,slot,244)
            if c==cpus[1] and hits:
                assert hits==[(enemy,enemy)] and c.y==0xd0+enemy and not m[0x5dac+slot]
            traces.append((hits,m[0x5dac:0x5db8],m[4],m[13]))
        assert traces[0]==traces[1],traces
        count+=1
    return count

def actor_layout(image):
    """Outline repeated straight-line actor sequences. Never hide a branch target."""
    from py65.disassembler import Disassembler
    m=bytearray(65536)
    m[0xa000:0xc000]=image[at(75,0xa000):at(75,0xa000)+8192]
    d=Disassembler(MPU(memory=m))
    words={}
    links={}
    for pc,end in ((0xa000,0xa410),(0xa41f,0xb9b9)):
        while pc<end:
            n,s=d.instruction_at(pc)
            assert '?' not in s
            op=m[pc]
            words[pc]=bytes(m[pc:pc+n])
            if op in (32,76):links[pc]=int.from_bytes(words[pc][1:],'little')
            if op&31==16:links[pc]=pc+2+int.from_bytes(words[pc][1:],'little',signed=True)
            pc+=n
        assert pc==end
    start,end=0xa8dc,0xb5ad
    external={p:t for p,t in links.items() if start<t<end and not start<=p<end}
    assert set(external)=={0xa5c5,0xa611,0xa860},external
    pinned=set(links.values())|{start}
    assert not pinned.intersection(range(start,end))-words.keys()
    choices={}
    for p in words:
        if not start<=p<end:continue
        cursor=p
        while cursor<end and (cursor==p or cursor not in pinned):
            code=words[cursor][0]
            if code in (0,8,40,72,76,96,104,108,154,186) or code&31==16:break
            cursor+=len(words[cursor])
            if cursor>=p+5:
                choices.setdefault(bytes(m[p:cursor]),[]).append(p)
    used=set()
    groups=[]
    for code,sites in sorted(choices.items(),key=lambda item:(len(item[0])-3)*(len(item[1])-1),reverse=True):
        keep=[]
        for p in sites:
            if not used.intersection(range(p,p+len(code))) and (not keep or p>=keep[-1]+len(code)):
                keep.append(p)
        gain=len(keep)*(len(code)-3)-len(code)-1
        if gain>0:
            groups.append((gain,code,keep))
            for p in keep:used.update(range(p,p+len(code)))
    return words,links,external,groups

def outline(image):
    """Rebase the A75 actor functions and all three incoming code pointers."""
    words,links,external,groups=actor_layout(image)
    start,end=0xa8dc,0xb5ad
    first={p:k for k,(_,_,sites) in enumerate(groups) for p in sites}
    placement={}
    blocks=[]
    pc=start
    while pc<end:
        if pc in first:
            size=len(groups[first[pc]][1])
            blocks.append((pc,size,first[pc]))
        else:
            size=len(words[pc])
            blocks.append((pc,size,None))
        pc+=size
    assert pc==end
    # The ROM copy loop distinguishes ExRAM operands from absolute JSR/JMP
    # addresses but not all short branches. Pad only where required.
    pads=set()
    for _ in range(20):
        cur=start
        for pc,n,k in blocks:
            if pc in pads:cur+=1
            placement[pc]=cur
            cur+=n if k is None else 3
        bad=[]
        for p,t in links.items():
            if not start<=p<end or len(words[p])!=2:continue
            distance=placement[t]-placement[p]-2
            assert -128<=distance<128
            if 92<=distance<=95 and words[p][0]!=240:
                bad.append((p,t))
        if not bad:break
        for p,t in bad:
            pads.add(next(q for q,n,k in reversed(blocks) if p<q<=t and q not in pads))
    assert not bad
    helpers=[]
    for gain,code,sites in groups:
        helpers.append(cur)
        cur+=len(code)+1
    result=bytearray(image)
    def write(pc,data):
        i=at(75,pc)
        result[i:i+len(data)]=data
    def relocated(pc):
        op=words[pc]
        if pc not in links:return op
        target=placement.get(links[pc],links[pc])
        if len(op)==2:return bytes((op[0],(target-placement[pc]-2)&255))
        return op[:1]+target.to_bytes(2,'little')
    for pc in external:write(pc,relocated(pc))
    write(start,b'\xea'*(end-start))
    for p,n,k in blocks:
        if k is None:write(placement[p],relocated(p))
        else:write(placement[p],bytes([32])+helpers[k].to_bytes(2,'little'))
    for h,(_,code,sites) in zip(helpers,groups):
        p=sites[0]
        offset=0
        while offset<len(code):
            op=relocated(p+offset)
            assert all(relocated(q+offset)==op for q in sites)
            write(h+offset,op)
            offset+=len(op)
        write(h+offset,b'\x60')
    assert cur<=end and cur==end-sum(a for a,b,c in groups)+len(pads)
    return bytes(result),cur

VIC="""
; X is the departing shot, never P1's slot.
; Y = D0 + enemy index. $0800 mirrors the internal RAM base.
cpy #$d0
bcc @terrain
lda $0747,y
cmp #$2d
beq @done
inc $dd1c
lda $dd1c
cmp #$03
bcc @done
lda #$00
sta $dd1c
ldx #$03
search:
lda $dd30,x
beq @spawn
dex
bpl @search
bmi @return
spawn:
sta $dd34,x
lda $07a6,y
sec
sbc $071f
sta $dd30,x
lda $07ee,y
sta $dd2c,x
return:
done:
pla
tax
rts
terrain:
jmp $a678
tick:
loop:
lda $dd30,x
beq @next
inc $dd34,x
lda $dd34,x
lsr a
bcc @stay
dec $dd30,x
beq @next
stay:
lda $dd30,x
sta $03
lda $dd2c,x
sta $04
lda $5d9d
sec
sbc $03
clc
adc #$0c
cmp #$19
bcs @show
lda $5d9e
sec
sbc $04
clc
adc #$14
cmp #$19
bcs @show
inc $5daa
lda #$00
sta $dd30,x
beq @next
show:
lda $013c
bne @next
lda #$db
sta $05
lda #$01
jsr $a8ab
jsr $a8a5
lda $03
clc
adc #$08
sta $03
lda #$c3
jsr $a8ab
lda #$db
sta $05
lda #$c1
jsr $a8ab
next:
dex
bpl @loop
rts
"""

def candidate(parent):
    image,start=outline(attribution(parent))
    code=assemble(VIC,start)
    print('size',len(code),'capacity',0xb5ad-start,flush=True)
    assert start+len(code)<=0xb5ad
    out=bytearray(image)
    def put(pc,data):
        p=at(75,pc)
        out[p:p+len(data)]=data
    put(start,code)
    put(0xa670,assemble(f'sta $dd80,x\ntxa\npha\njmp ${start:04x}',0xa670)+image[at(75,0xa675):at(75,0xa690)])
    put(0xa3cb,assemble('beq $a3ff',0xa3cb))
    first=at(75,0xa3e6)
    end=at(75,0xa406)
    moved=bytearray(image[first:end])
    assert moved[-7:]==bytes.fromhex('b0c7a9008dac5d')
    moved[-6]-=3
    put(0xa3e6,bytes.fromhex('a000ea')+moved+bytes.fromhex('a203')+assemble(VIC+'jmp @tick',start)[-3:])
    return bytes(out)

def fixture(image,seed):
    if not seed:return image
    assert seed in (1,2)
    p=at(75,0xb5ad)
    s=image.index(bytes.fromhex('8dacdda9148de2dd'),p,p+560)
    out=bytearray(image)
    assert out[at(75,0xa78a):at(75,0xa790)]==b'\xea'*6
    out[at(75,0xa78a):at(75,0xa790)]=bytes([169,seed,141,28,221,96])
    out[s:s+3]=bytes.fromhex('208aa7')
    return bytes(out)


def native(image,seed=2,long=False):
    image=fixture(image,seed)
    import coop_ship_clone as clone
    import coop_mini_walk as mini
    from unittest.mock import patch
    key='vic-reward-route' if long else 'vic-reward'+str(seed)
    observe=mini.observe
    def run(rom,name,old,transform,**kw):
        def track(t,h):
            t=transform(t,h)
            for base in ('5','6'):
                t=t.replace(f'r(0x{base}dad)~=0 and r(0x{base}dac)~=0','pool()')
            begin=t.index('  emu.setInput({right=px<306')
            end=t.index('end),emu.eventType.inputPolled)',begin)
            script="""
local function vic(off) return emu.read(13*8192+off,emu.memType.nesWorkRam) end
local function pool()
 for k=3,11 do if vic(0x1d80+k)~=0 then return true end end
 return false
end
"""+t[:begin]+"""
  if not qm.prime then
   qm.prime=true
   assert(vic(0x1d1c)==SEED and vic(0x1d33)==0,'preflight')
  end
  emu.setInput({right=px<182},0,0)
  emu.setInput({right=x<300,up=y>182,a=n<420 and n%10<4,b=n>=505 and n<511},1,1)
 end
 qm.motion=qm.motion or {}
 local cap=vic(0x1d33)
 local pieces=0
 for j=0x210,0x2fc,4 do
  if r(j)<240 and (r(j+1)==219 or r(j+1)==221) then pieces=pieces+1 end
 end
 if n%20==0 or (n>=186 and cap>0) or r(0x5daa)>0 or vic(0x1d1c)~=qm.count then
  qm.count=vic(0x1d1c)
  table.insert(qm.motion,{n,px,x,y,vic(0x1d1c),cap,vic(0x1d2f),r(0x5daa),vic(0x1dda),vic(0x1dd8),pieces,r(0x75b),r(0x13c),mark})
 end
""".replace('SEED',str(seed))+t[end:]
            if long:
                assert seed==0
                a=script.index('  emu.setInput({right=px<182}')
                b=script.index(' end\n qm.motion',a)
                script=script[:a]+"""
  if r(0x1e)==0 and n>(qm.hold or -10)+4 then
   qm.hold=-10
   for _,edge in ipairs({448,608,736,912}) do
    if px>=edge-41 and px<edge then qm.hold=n+22 end
   end
  end
  emu.setInput({right=px<850 and (px<x-82 or r(0x1e)~=0) and (px<548 or vic(0x1d1c)==2 or x>726),a=n<=qm.hold,b=true},0,0)
  local target=182
  for _,edge in ipairs({448,608,736,912}) do
   if x>=edge-84 and x<edge+29 then target=112 end
  end
  local wait2=x>=637 and x<666 and vic(0x1d1c)==1
  local wait3=x>=765 and x<780 and vic(0x1d1c)==2
  if wait2 or wait3 or vic(0x1d33)>0 then target=182 end
  local hold=wait2 or wait3 or (x>=652 and x<661 and y>116)
  emu.setInput({right=not hold and x<890 and x-px<148,up=y>target,down=y<target,a=n%10<4,b=vic(0x1dda)>0},1,1)
""".replace('a=n<=qm.hold','a=n<=(qm.hold or -10)')+script[b:]
                script=script.replace('#qm.stage_Main_costs>=560','#qm.stage_Main_costs>=1180').replace('#audio.frames<=700','#audio.frames<=1300')
                script=script.replace("'Missing P2 sprites '..update", "'Missing P2 sprites '..update..' x '..(r(0x5d9d)+r(0x71f)+256*r(0x71d))..' y '..r(0x5d9e)..' lead '..(r(0x75)+256*r(0x5c))..' kills '..vic(0x1d1c)")
            return script
        return observe(rom,name,key,transform=track,**kw)
    with patch.object(mini,'observe',run),patch.object(clone,'check_natural',lambda *a:None):
        clone.natural_test(image,image,0)
    rows=read(key)['checks']['motion']
    print(len(rows),rows[::max(1,len(rows)//8)],rows[-1],flush=True)

CHILD='ba899d3e85766e65f408ba47bab3a36c3c1459b52092c01d03696ee4807ce74e'


def build():
    image=candidate(prev.build())
    assert H(image)==CHILD
    return image


def tiles(parent,image):
    # Compare the public shot step's two tile probes across page carries,
    # including the two passthrough tile IDs and the HUD boundary.
    cpus=[]
    for data in (parent,image):
        m=bytearray(65536)
        p=at(110,0xa000)
        m[0xa000:0xc000]=data[p:p+8192]
        cpus.append(MPU(memory=m))
    count=0
    for slot,x,y,scroll,tile in product((0,1),(0,11,12,127,247),range(0,232,4),
                                       (0,1,122,252,255),(0,81,193,194,195,196)):
        snapshots=[]
        for c in cpus:
            m=c.memory
            m[0x300:0x4a0]=bytes([tile])*416
            m[0x768],m[0x76b]=0,0
            m[0x71f]=m[0x5db7]=scroll
            m[0x71d],m[0x13c]=slot,1
            m[0x5dac:0x5db6]=bytes((128,128,x,x,y,y,1,1,0,0))
            c.pc,c.x,c.sp,c.p,c.y=0xa90a,slot,244,32,0
            c.stPushWord(0x7ffe)
            for _ in range(360):
                if c.pc==0x7fff:break
                c.step()
            assert c.pc==0x7fff and c.sp==244
            snapshots.append((c.x,m[0x5dac:0x5db6]))
        assert snapshots[0]==snapshots[1],(slot,x,y,scroll,tile,snapshots)
        count+=1
    return count

def qualify(parent):
    from coop_edn8_pair import PIN
    import coop_ship_clone as clone
    import coop_ship_fraction as base
    image=candidate(parent)
    assert H(image)==CHILD
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=PARENT,mapper_SHA256=PIN,
        scope='Native 1-1 first four Goombas, P1 Mario and P2 Vic. Extra counter trials use one Goomba. CPU hit tests intercept enemy defeat. No hardware qualification.',
        remaining=['Capsule animation and edge clipping','P2 bar','Parodius drops and Bells','Enemy-specific weapon contacts'],
        shared_contacts=contact_checks(parent,image),tile_tests=tiles(parent,image),
        openings=prev.verify(image,'reward-block',CHILD),paired_cpu=clone.qualify(base.build(),linked=image))
    stage=read('reward-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and not q.get('restarts')
    for pose in ('standing','duck'):
        row=read('rygar-reward-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        baseline=read('rygar-pre-reward-'+pose)
        assert baseline['passed'] and baseline['candidate_SHA256']==PARENT
        assert row['trace']==baseline['trace']
    for seed in (0,1,2):
        test=read('vic-reward'+str(seed))
        assert test['candidate_SHA256']==H(fixture(image,seed))
        rows=test['checks']['motion']
        assert rows[-1][4]==(seed+1)%3
        assert all(r[11]==0 for r in rows)
        assert any(r[5] for r in rows)==(seed==2)
        assert rows[-1][9]==int(seed==2)
    test=read('vic-reward-route')
    assert test['candidate_SHA256']==CHILD
    rows=test['checks']['motion']
    changes=[r for k,r in enumerate(rows) if k and r[4]!=rows[k-1][4]]
    assert [r[4] for r in changes]==[1,2,0,1]
    drops=[r for r in rows if r[5]]
    assert drops[0]==changes[2] and all(r[10]==4 for r in drops)
    assert all(a[5]-b[5] in (0,1) for a,b in zip(drops,drops[1:]))
    pickup,=[r for r in rows if r[7]]
    assert pickup[0]>drops[-1][0] and rows[-1][9]==1
    assert all(not r[11] for r in rows)
    report.update(kill_updates=[r[0] for r in changes],pickup_update=pickup[0],speed=rows[-1][9],
        rendered_samples=len(drops),fields='update, Mario X, Vic X/Y, defeat count, capsule screen X/Y, pending pickup, cursor, speed, capsule sprites, P1 tier, busy, enemies')
    return image,report


def install():
    import json
    from coop_expanded_gate import TARGET
    from pathlib import Path
    parent=TARGET.read_bytes()
    image,report=qualify(parent)
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==report['mapper_SHA256']
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert TARGET.read_bytes()==parent
    TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    (QA/'coop-vic-reward-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(H(image),report['kill_updates'],report['pickup_update'])
