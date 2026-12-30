"""Co-op foot strikes and one-byte wrestler coordinates in RAM12."""
import coop_partner_pogo as prev
from coop_partner_pogo import assemble,at,H,read,QA
import coop_partner_ring as ring
from coop_partner_ring import CHR,BASE
from coop_expansion import PAGES

# Five biased X bits and two row bits. The top bit selects the frame's
# second vertical alignment. Only two poses skip tiles within a run.
PACK=ring.EXTRA.split('coords:')[0]+"""
ldy #$04
lda ($09),y
ldy $07
cmp #$90
bcc @point
cmp #$a0
bcs @small
cpy #$07
bcc @point
lda #$12
bne @skip
small:
cpy #$0f
bcc @point
lda #$02
skip:
clc
adc $0201,x
sta $0201,x
point:
iny
lda ($09),y
pha
and #$60
lsr a
sta $06
pla
bpl @dy
ldy #$04
lda ($09),y
ldy $07
iny
and #$0f
ora $06
sta $06
dy:
lda $5d9e
sec
sbc $06
sta $0200,x
lda ($09),y
and #$1f
sec
sbc #$08
ldy $08
"""+ring.EXTRA.split('lda ($09),y\nldy $08\n')[1]

def packed(parent):
    data=bytearray(assemble(PACK,0xbc00))
    out=bytearray(parent)
    head=CHR+990*1024
    pos=assemble(PACK+'\njmp @position',0xbc00)[-2:]
    out[head+0xf7:head+0xf9]=pos
    for name in ring.HEROES:
        k=ring.bodies.registry(True).index(name)
        addr=0xbc00+len(data)
        out[head+326+k],out[head+381+k]=addr&255,addr>>8
        buf=bytearray()
        offsets=[]
        for page,parts in ring.frames(name):
            offsets.append(len(buf))
            skip=[t-parts[0][0]-2*k for k,(t,_,_) in enumerate(parts)]
            tag=0x80
            if skip[-1]:
                tag=0x90 if skip[-1]==18 else 0xa0
                assert skip==[skip[-1] if k>=(3 if tag==0x90 else 11) else 0 for k in range(len(parts))]
            else:assert not any(skip)
            rem=max(y%16 for _,y,_ in parts)
            buf.extend((page&255,(page>>8)*64+63,parts[0][0]-7,len(parts),tag|rem))
            for _,y,x in parts:
                assert -8<=x<24 and y<64 and y%16 in (0,rem)
                buf.append(x+8+((y>>4)<<5)+(128 if y%16 else 0))
        data.extend([129,*((addr+10).to_bytes(2,'little'))])
        data.extend(offsets[k] for k in (0,1,2,1,2,2,0))
        data.extend(buf)
    assert len(data)<677
    out[BASE:BASE+677]=data.ljust(677,b'\xea')
    return out,len(data)

def render(parent,image):
    def check(name,left,x,slots,pad,speed,phase,a,b):
        assert a==b,(name,left,x,slots,pad,speed,phase,a[2][16:80].hex(),b[2][16:80].hex())
    return ring.bodies.skin.prior.render_checks(parent,image,changed=check,body_page=934)


# B0B1 normally starts with LDA $0768. Keep its extended and disc
# branches in place. Scrooge alone consumes a grounded Down+B edge
# before PRG120 clears the ground flag. An enemy rebound is airborne.
PROBE="""
lda $0768
cmp #$15
bne @exit
lda $5da4
lsr a
bcc @done
lda $dd
and #$44
eor #$44
ora $0706
ora $5d9f
ora $5dba
ora $0781
bne @done
lda $0753
beq @done
lda $04ae
cmp #$28
bcs @done
lda $5d9e
sec
sbc #$10
cmp #$d0
bcs @done
sta $05
and #$0f
bne @done
lda $5d9d
clc
adc #$08
sta $06
adc $071f
ldy $071d
bcc @page
iny
page:
lsr a
lsr a
lsr a
lsr a
ora $05
tax
tya
lsr a
bcc @even
lda $03d0,x
ldy $67a1,x
bcs @class
done:
lda #$15
exit:
rts
even:
lda $0300,x
ldy $66d1,x
class:
cmp #$51
beq @brick
cmp #$52
bne @special
cpy #$00
beq @brick
special:
cmp #$55
bcc @done
cmp #$61
bcc @item
cmp #$c0
beq @item
cmp #$c1
bne @done
item:
sta $5dba
stx $5dbb
lda #$07
sta $5da5
jsr $a821
bcs @done
lda #$00
sta $5dba
beq @done
brick:
jsr $bba4
jmp @done
"""

def compose(parent):
    assert H(parent)==prev.CHILD
    out,n=packed(parent)
    probe=assemble(PROBE,0xbe00)
    assert n==512 and len(probe)<=165,len(probe)
    block=CHR+212*1024+0x3a4
    assert parent[block:block+8]==bytes.fromhex('8ebb5d8dba5da506')
    out[BASE+n:BASE+n+len(probe)]=probe
    hook=CHR+PAGES[4]*1024+0xb1
    assert parent[hook:hook+5]==bytes.fromhex('ad6807c923')
    out[hook:hook+3]=bytes.fromhex('2000be')
    return bytes(out)

def play(image,lead='MARIO',start=218,stop=256,tag='cane',edit=lambda s:s):
    from unittest.mock import patch
    pair=prev.pair
    original=pair.route
    def route(text):
        text=original(text)
        a=text.index(' for i=1,12 do')
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 if r(0x7309)==0 then edge(4) end
 assert(r(0x7309)==8 and r(0x6002)==12 and r(0x73df)==0)
"""+text[b:]
        text=text.replace('right=p==1,up=p==8','right=p==1,up=p==8,down=p==4')
        a=text.index(' emu.setInput({b=n>=35')
        b=text.index('end),emu.eventType.inputPolled)',a)
        text=text[:a]+"""
 local x=r(0x5d9d)+r(0x71d)*256+r(0x71f)
 local px=r(0x75)+r(0x5c)*256
 if not qm.jumpAt and x>=START then qm.jumpAt=n end
 local dt=n-(qm.jumpAt or 999)
 local pogo=dt>=18 and dt<82
 emu.setInput({right=n>14 and px<170},0,0)
 emu.setInput({right=n>26 and x<STOP,a=dt>=0 and dt<12,down=pogo,b=pogo},1,1)
 if n>=30 and qm.last~=n and (n%10==0 or dt>=0 and dt<100) then
  qm.last=n
  qm.test=qm.test or {}
  table.insert(qm.test,{n,dt,x,r(0x5d9e),r(0x5d9f),r(0x440),r(0x27),r(0x28),r(0x75e),r(0x5dba),r(0x768),r(0xdd),r(0x766),r(0x75b),qm.hits or {}})
 end
 """.replace('START',str(start)).replace('STOP',str(stop))+text[b:]
        if stop>300:
            text=text.replace('right=n>26 and x<'+str(stop),'right=n>26 and (x<267 or dt>=58 and x<'+str(stop)+')')
            text=text.replace('dt>=0 and dt<12','(dt>=0 and dt<12) or (dt>=56 and dt<65)')
            text=text.replace('dt>=18 and dt<82','dt>=83 and dt<135')
            text=text.replace('dt<100','dt<150').replace('r(0x440)','r(0x444)')
            if stop==336:
                text=text.replace('px<170','px<193,a=n>=360 and n<375')
                text=text.replace('x<267 or dt>=58 and x<336','x<267 or dt>=58 and x<320 or dt>=122 and x<336')
                text=text.replace('dt>=83 and dt<135','dt>=141 and dt<200')
                text=text.replace('(dt>=56 and dt<65)','(dt>=56 and dt<65) or (dt>=120 and dt<130)')
                text=text.replace('dt<150','dt<260').replace('r(0x444)','r(0x445)')
                text=text.replace('>=186','>=455').replace('#audio.frames<=192','#audio.frames<=580')
                text=text.replace('qm.hits or {}}','qm.hits or {},r(0x15),r(0x1c),r(0x24),r(0xc3),r(0x5daa)}')
        return edit(text.replace('>=186','>=355').replace('#audio.frames<=192','#audio.frames<=450'))+"""
emu.addMemoryCallback(guarded(function()
 if r(0x5dba)==0 then return end
 qm.hits={r(0x5dba),r(0x75)+256*r(0x5c),r(5),r(9)+256*r(10),r(0x5da5),r(0x5d9e),r(0x5daa),r(0x759)}
end),emu.callbackType.exec,0x9ef5)
"""
    key=tag+'-'+lead.lower().replace(' ','-')
    with patch.object(pair,'route',route):
        pair.native(lambda:image,lead,key)
    t=read('rygar-'+key)['trace']
    print([r[:10] for r in t if r[1]>=0 and r[1]%10==0],t[-1],flush=True)


def block_checks(image,forward=False):
    from coop_mario_kernel import MPU
    from coop_partner_charge import Bus
    from itertools import product
    m=Bus(image)
    m.map(1,12)
    m[0x145]=12
    cpu=m.cpu=MPU(memory=m)
    fields=(0x75,0x5c,0xbd,0x8e,0x759,0x75b,0x717,0x0d)
    count=0
    def test(tile,x=120,scroll=0,page=0,tier=0,solid=0,protect=0,wet=0,pad=68,air=0,busy=0,budget=0,
             left=False,phase=5,latch=0,y=144):
        nonlocal count
        m[0x200:0x300]=[248]*256
        m[0x300:0x4a0]=[0x51]*416
        m[0x5d9c:0x5dbd]=[0]*33
        m[0x13c],m[0x768],m[0xdd],m[0x706]=1,21,pad,wet
        m[0x5da4],m[0x5d9d],m[0x5d9e],m[0x5d9f],m[0x5daa]=1,x,128,air,tier
        m[0x753],m[0x71d],m[0x71f],m[0x781],m[0x4ae]=1,page,scroll,busy,budget
        m[0x27]=m[0x28]=17 if protect else 0
        m[0x5be]=0
        local=x+8
        if forward:
            m[0xdd]=pad&0x40
            m[0x5da2],m[0x5dac],m[0x5dad]=64*left,phase,latch
            m[0x5d9e],m[0x5da4]=y,0
            m[0x300:0x4a0]=[0]*416
            local=x+(-8 if left else 24)
        world=page*256+local+scroll
        ptr=0x300+208*((world>>8)&1)+(world//16)%16
        m[ptr+112]=tile
        m[ptr+112+0x66d1-0x300]=solid
        for k,v in zip(fields,(101,2,176,251,1,0,0,77)):m[k]=v
        before=[m[k] for k in fields]
        cpu.pc,cpu.sp,cpu.p=0xb0b1,244,32
        cpu.stPushWord(0x7ffe)
        hits=[]
        for _ in range(5000):
            if cpu.pc==0x7fff:break
            if cpu.pc==0x9ef5:
                hits.append((cpu.a,m[0x75]+256*m[0x5c],m[5],m[9]+256*m[10],m[0x75b]))
                cpu.pc=cpu.stPopWord()+1
                continue
            cpu.step()
        assert cpu.pc==0x7fff and cpu.sp==244 and m.maps[1]==12,hex(cpu.pc)
        assert m[0x5daa]==tier and m[0x5dba]==0
        assert [m[k] for k in fields]==before,([m[k] for k in fields],before)
        valid=tile==81 or tile==82 and not solid or 85<=tile<=96 or tile in (192,193)
        if protect or wet or busy or budget>=40:valid=False
        if forward:
            if not (0<local<256 and 2<=phase<=7 and not latch and 136<=y<=158):valid=False
        elif pad&68!=68 or air:valid=False
        expect=(tile,world&0xfff0,112,ptr,max(1,tier) if tile in (81,82) else tier)
        assert hits==([expect] if valid else []),(hits,expect,valid,x,scroll,page)
        count+=1
        m.reads.clear()
        m.writes.clear()
    if forward:
        for tile,side,solid in product(range(256),range(2),range(2)):
            test(tile,left=side,solid=solid,air=252)
        for tile,side,x,scroll,tier in product((81,85,192,193),range(2),(0,8,9,120,231,232,240),range(0,256,19),range(3)):
            test(tile,x,scroll,1,tier,left=side)
        for side,phase,y in product(range(2),range(13),range(134,161)):
            test(192,left=side,y=y,phase=phase,pad=0)
        for key in ('protect','wet','busy','latch','budget'):test(81,**{key:40})
        return count
    for tile,page,solid in product(range(256),range(2),range(2)):
        test(tile,page=page,solid=solid)
    for tile,tier,x,scroll in product((81,82,85,96,192,193),range(3),(0,120,240),range(0,256,7)):
        test(tile,x,scroll,0,tier)
    for tile in (81,192):
        for key in ('protect','wet','air','busy'):test(tile,**{key:1})
        for pad in (0,4,64):test(tile,pad=pad)
        for budget in (39,40):test(tile,budget=budget)
    return count


def wrestlers(image):
    from unittest.mock import patch
    mini=ring.bodies.runs.mini
    old=mini.observe
    def observe(data,name,tag,**kw):
        return old(data,name,'cane-'+tag,**kw)
    with patch.object(mini,'observe',observe):
        ring.native(image,same=True)


CHILD='4e43bea430e63b10f6942bf4789f0914c622496642c7807fc8328a5eb35df696'


def build():
    return compose(prev.build())


def opening(label,lead,tile,x):
    row=read('rygar-cane-'+label+lead.lower().replace(' ','-'))
    assert row['passed'] and row['candidate_SHA256']==CHILD and lead in row['rows']
    trace=row['trace']
    assert trace[0][5]==tile
    impact=next(r for r in trace if r[5]!=tile)
    assert impact[3:5]==[128,250] and impact[11]&68==68,impact
    assert x<=impact[2]+8<x+16
    assert trace[-1][14]==[tile,x,112,976+(x-256)//16,7,128,int(tile==81),int(tile!=81)]
    assert all(r[10]==21 and r[12:14]==[2,0] for r in trace)
    assert trace[-1][5]==(0 if tile==81 else 196)
    assert any(r[3]<100 for r in trace if r[0]>impact[0])
    report=dict(lead=lead,tile=tile,x=x,y=144,hit_update=impact[0],final_cell=trace[-1][5])
    if tile==193:
        rising=[r for r in trace if r[15:17]==[1,46]]
        assert {r[17] for r in rising}==set(range(1,18))
        assert all(r[18]==137-r[17] and r[19]==0 for r in rising)
        gain=next(r for r in trace if r[19])
        assert gain[0]==rising[-1][0]+1 and gain[15:]==[0,0,0,119,1]
        report.update(p2_pickup_update=gain[0],p1_tier=gain[13],p2_tier=gain[19])
    return report


def qualify():
    import json
    import check_karnov_bomb_1112 as k
    from coop_edn8_pair import PIN
    from unittest.mock import patch
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('pogo-gate')['candidate_SHA256']
    assert k.M.address(k.Cpu.Flower.Host.C.Start.W.bundle(image),'MmSolidTerrain')==0x66d1
    def replay(key):
        return read('cane-'+key if key.startswith('ring-') else key)
    with patch.object(ring,'read',replay),patch.object(ring,'CHILD',CHILD):
        poses={name:ring.verify_hero(name,True) for name in ring.HEROES}
    for pose in ('standing','duck'):
        row=read('rygar-cane-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-pogo-'+pose)['trace']
        assert row['rows']['LEONARDO']['receipt']['native_lag_NMI']<=7
    stage=read('cane-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    cases=[opening('',lead,192,256) for lead in ('MARIO','LUIGI','SCROOGE MCDUCK')]
    cases.append(opening('brick-','MARIO',81,320))
    cases.append(opening('mushroom-','MARIO',193,336))
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        private_only=True,openings=cases,blocks=block_checks(image),stomps=prev.collisions(image),
        render=render(parent,image),wrestlers=poses,bootstrap=prev.previous.prev.mount(image),
        scope='P2 Down+B foot contact on 1-1 question and brick tiles. Protected underground terrain checked in simulation. No physical hardware test.')
    (QA/'coop-cane-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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
