"""P2 Diskarmor. Use solo reach, initial delay and hand-relative return."""
import json
from unittest.mock import patch
import coop_rygar_pair as pair
from coop_rygar_pair import assemble,START,H,at,QA
from coop_survivor_pipe import CHR,PAGES

# Lane zero stays idle. Its velocity byte stores throw facing and return flag.
# The lane-one age byte holds unsigned extension. Windup steps 16/20 do
# not enter the common hit test. 80 requests zero lateral movement there.
DISC="""
lda $5db3
bne @advance
lda $dd
and #$40
beq @idle
lda $5db6
bne @idle
lda $5da2
and #$40
sta $5db2
lda #$00
sta $5db5
lda $0105
ora #$20
sta $0105
lda #$0c
advance:
ldy #$40
sty $5db6
bit $5db2
bmi @back
cmp #$18
bcc @extend
ldy $5dad
beq @turn
ldx $5daa
cpx #$02
bcc @tier
ldx #$02
tier:
cmp @limits,x
bcc @extend
turn:
lda #$80
ora $5db2
sta $5db2
lda $5db3
back:
sec
sbc #$04
cmp #$14
bcs @anchor
catch:
lda #$00
sta $5dad
sta $5db3
idle:
rts
limits:
.hex 28 40 58
extend:
clc
adc #$04
cmp #$18
bcs @anchor
sta $5db3
rts
anchor:
sta $5db3
bit $5db2
bvc @right
lda $5d9d
clc
adc #$06
sec
sbc $5db3
bcc @catch
bcs @place
right:
clc
adc $5d9d
bcs @catch
adc #$04
bcs @catch
place:
cmp #$04
bcc @catch
cmp #$f4
bcs @catch
sta $03
sta $5daf
lda $071f
sta $5db7
lda #$80
sta $5dad
lda $5d9e
sec
sbc #$08
sta $5db1
sta $04
lda $013c
bne @idle
"""+pair.DISC[pair.DISC.index('lda $5da3'):].replace('lda $03\nsec\nsbc $5d9d\nbcc @left\ncmp #$14\nbcc @done','bit $5db2\nbvs @left').replace('cmp #$f5\nbcs @done\n','').replace('bcc @done','bcc @empty').replace('bne @scan\nrts','bne @scan\nempty:\nrts')

def compose(parent,tier=None):
    assert H(parent)==pair.CHILD
    out=bytearray(parent)
    packet=bytearray(b''.join(parent[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))
    offset=START-0xa000
    assert packet[offset:offset+304]==assemble(pair.DISC,START).ljust(304,b'\xea')
    assert tier in (None,1,2,-1)
    seed='' if tier is None else f'lda #${tier:02x}\nsta $5daa\n'
    if tier==-1:seed='lda $5daa\nbne @armed\ninc $5daa\narmed:\n'
    code=assemble(seed+DISC,START)
    assert len(code)<=304
    packet[offset:offset+304]=code.ljust(304,b'\xea')
    p=CHR+PAGES[2]*1024
    out[p:p+1024]=packet[2048:3072]
    # Keep the extended arm during windup and terrain-triggered retraction.
    pos=at(120,0xab9f)
    k=out.index(bytes.fromhex('ad ad 5d f0 02 a2 28'),pos,pos+27)
    out[k+1]=0xb3
    return bytes(out)

def build():
    return compose(pair.build())

def route(text, original=pair.route):
    text=original(text)
    return (text.replace('n>=45 and n<80','n>=40 and n<91')
            .replace('n>=98 and n<=124','n>=94 and n<=99')
            .replace('n>=115 and n<119','n>=101 and n<105')
            .replace('n>=144 and n<149','n>=140 and n<145')
            .replace('and (n%3==0 or n==35)','')
            .replace('r(i)<224 and r(i)>32','r(i)<224 and r(i)>32 and r(i+1)>=193 and r(i+1)<=197')
            .replace('r(0x14e),p,o','r(0x14e),{r(0x5daa),r(0x75b),r(0x5db3),r(0x5db2)},o'))

def native():
    parent=pair.build()
    with patch.object(pair,'route',route):
        for tier,name,lead in ((None,'base','LEONARDO'),(1,'mushroom','LEONARDO'),(2,'flower','LEONARDO'),(None,'double','RYGAR')):
            pair.native(lambda:compose(parent,tier),lead,'reach-'+name)

def test(image,*,contact_pc=None,body_height=0):
    from itertools import product
    from py65.devices.mpu6502 import MPU
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    def bank(n):
        return image[at(n,0xa000):at(n,0xa000)+8192]
    contact=bank(43)
    pickup=0xa000+contact.index(bytes.fromhex('ae ab 5d a9 00 8d ab 5d ad a8 5d'+(' f0 04 ce a8 5d 60' if contact_pc is None else '')))
    if contact_pc is not None:assert pickup==contact_pc
    common=bank(110)
    count=0
    for tier,face,kind,hold,move,p1 in product(range(3),(-1,1),('enemy','brick','air'),(0,1),(0,1),range(3)):
        m=bytearray(65536)
        cpu=MPU(memory=m)
        def run(blob,pc):
            m[0xa000:0xa000+len(blob)]=blob
            cpu.pc,cpu.sp=pc,255
            cpu.stPushWord(0x7fff)
            for _ in range(1500):
                if cpu.pc==0x8000:
                    assert cpu.sp==255
                    return
                cpu.step()
            raise AssertionError(hex(cpu.pc))
        m[0x768],m[0x75b]=137,p1
        m[0x5dbc]=body_height
        m[0x5d9d],m[0x5d9e],m[0x5da2]=128,192,64 if face<0 else 0
        for item in range(tier):
            m[0x15],m[0x1c],m[0xaa],m[0x7b],m[0xc3]=1,46,1,128,192
            m[0x24],m[0x39],m[0x5dab]=128,item,0
            run(contact,pickup)
            assert m[0x5daa]==item+1 and m[0x5dab]==6 and m[0x75b]==p1,(item,m[0x5daa],m[0x5dab])
            m[0x15]=0
        m[0x9a8f:0x9a94]=bytes.fromhex('e6 01 c6 10 60')
        travel=[]
        limit=(40,64,88)[tier]
        for frame in range(45):
            m[0x200:0x300:4]=bytes([248])*64
            m[0xdd]=64 if hold or not frame else 0
            x=128+(frame%12)*move
            m[0x5d9d],m[0x5d9e]=x,192-frame*move
            m[0x71f]=(250+frame*move)&255
            m[0x71d]=int(250+frame*move>=256)
            anchor=x+(4 if face>0 else 6)
            if frame==5 and kind!='air':
                target=anchor+36*face
                world=target+256*m[0x71d]+m[0x71f]
                if kind=='enemy':
                    m[0x10],m[0x17],m[0xa5],m[0x76],m[0x5d],m[0xbe]=1,6,1,world%256,world//256,m[0x5d9e]
                else:
                    m[0x300+208*(((world+4)//256)%2)+(m[0x5d9e]&240)-32+((world+4)//16)%16]=81
            run(packet,START)
            reach=m[0x5db3]
            if reach:travel.append(reach)
            if m[0x5dad]:
                assert m[0x5daf]==anchor+reach*face and m[0x5db1]==m[0x5d9e]-8
                assert sorted(m[i+3] for i in range(0x210,0x300,4) if m[i]<240 and m[i+1] in (193,195))==[m[0x5daf]-4,m[0x5daf]+4]
            run(common,0xa880)
            assert m[0x75b]==p1 and m[0x5daa]==tier and not m[0x5dac]
        assert m[1]==int(kind=='enemy'),(kind,face,travel)
        maximum=limit if kind=='air' else 36
        expected=list(range(16,maximum+1,4))+list(range(maximum-4,19,-4))
        assert travel==expected and not m[0x5dad],(kind,face,travel)
        count+=1
    return count

def natural(lead='MARIO',flower=False):
    import coop_natural as n
    base=n.route
    def play(text,select=pair.route):
        menu=select(text)
        keep=' emu.setInput({right=(n>=50'
        joined=menu[:menu.index(' emu.setInput({b=n>=35')]+text[text.index(keep):]
        joined=base(joined)
        if flower:
            joined=joined.replace('n>=435 and n<595 and x<421','n>=502 and n<575 and x<337').replace('n>=595 and x>415','n>=435 and n<488 and x>295').replace('a=jump or','a=(n>=488 and n<=520) or jump or').replace('x<336 or','n<435 and x<336 or')
        script=joined.replace('right=n>106','b=n>=620 and n<625,right=n>106').replace(' if n%25==0 then','''
 if n%10==0 or (n>=620 and n<650) then
  qm.test=qm.test or {}
  local t={n,px,cam,x,r(0x5d9e),r(0x5daa),r(0x75b),r(0x5db3),r(0x5daf),r(0x768)}
  for i=0,5 do if r(16+i)==1 then
   table.insert(t,{r(23+i),r(31+i),r(0x76+i)+256*r(0x5d+i),r(0xbe+i)})
  end end
  table.insert(qm.test,t)
 end
 if n%25==0 then''')
        return script.replace('n>=620 and n<650','n>=620 and n<665') if flower else script
    with patch.object(pair,'route',play):
        pair.native((lambda:compose(pair.build(),-1)) if flower else build,lead,'reach-bloom' if flower else 'reach-pickup')

CHILD='481bc9a60e54b970129bbd91f21e69a8a279371f5d8c8a80249d58934861a044'

def samples(parent):
    from coop_expanded_gate import read
    results={}
    for tier,name in ((0,'base'),(1,'mushroom'),(2,'flower'),(0,'double')):
        r=read('rygar-reach-'+name)
        assert r['passed'] and r['candidate_SHA256']==H(compose(parent,tier or None))
        limit=(40,64,88)[tier]
        trace=r['trace']
        assert all(row[2]==137 and row[9][:2]==[tier,0] for row in trace)
        assert max(row[9][2] for row in trace)==limit
        assert not trace[-1][9][2]
        directions=set()
        samples=0
        for row in trace:
            if not row[5]:continue
            _,_,_,x,y,dx,disc,height,bank,(_,_,reach,flags),oam=row
            left=bool(flags&64)
            directions.add((left,bool(flags&128)))
            assert 20<=reach<=limit and dx==128 and height==y-8
            assert disc==x+(6-reach if left else 4+reach)
            halves=sorted((sx,sy) for sy,t,a,sx in oam if t in (193,195) and a&3==2)
            if halves==[(disc-4,height),(disc+4,height)]:
                assert any(t==197 and sx==disc+(12 if left else -12) for sy,t,a,sx in oam)
                samples+=1
        assert len(directions)==4 and samples>=15,(name,samples,directions)
        results[name]=dict(limit=limit,aligned_samples=samples,fixture=bool(tier),sha=r['candidate_SHA256'])
    return results

def edges(image):
    from py65.devices.mpu6502 import MPU
    m=bytearray(65536)
    cpu=MPU(memory=m)
    p=CHR+PAGES[2]*1024
    m[0xa800:0xac00]=image[p:p+1024]
    m[0x5d9e]=192
    count=0
    for x in range(241):
        for side in (0,64):
            for reach in range(20,89,4):
                m[0x200:0x300:4]=bytes([248])*64
                m[0x5d9d],m[0x5db2],m[0x5db3],m[0x5dad]=x,128|side,reach+4,128
                cpu.pc,cpu.sp=START,255
                cpu.stPushWord(0x7fff)
                for _ in range(512):
                    if cpu.pc==0x8000:break
                    cpu.step()
                assert cpu.pc==0x8000 and cpu.sp==255
                center=x+(6-reach if side else 4+reach)
                visible=4<=center<244
                assert bool(m[0x5dad])==visible
                if visible:assert m[0x5daf]==center
                else:assert not m[0x5db3] and min(m[0x200:0x300:4])==248
                count+=1
    return count

def qualify():
    from coop_expanded_gate import read
    from coop_expanded_checks import check_mount
    from coop_edn8_pair import PIN
    from coop_contact_checks import check
    parent=pair.build()
    image=compose(parent)
    assert H(image)==CHILD
    assert read('rygar-gate')['candidate_SHA256']==H(parent)==pair.CHILD
    assert check_mount(image)==read('wall-gate')['bootstrap']
    assert len(image)==len(parent)
    changes=[i for i,(a,b) in enumerate(zip(parent,image)) if a!=b]
    first=CHR+PAGES[2]*1024+(START&1023)
    assert all(first<=i<first+304 or at(120,0xab9f)<=i<at(120,0xabba) for i in changes)
    assert test(image)==216 and edges(image)==8676
    assert check(image)==read('rygar-gate')['combat']
    pickup=read('rygar-reach-pickup')
    assert pickup['candidate_SHA256']==CHILD and pickup['passed']
    t=pickup['trace']
    assert all(v[6]==0 and v[9]==137 for v in t)
    assert any(a[0]==46 and a[1]>=128 for v in t for a in v[10:])
    assert t[0][5]==0 and t[-1][5]==1
    assert [v[7] for v in t if v[7]]==list(range(16,65,4))+list(range(60,19,-4))
    bloom=read('rygar-reach-bloom')
    assert bloom['candidate_SHA256']==H(compose(parent,-1)) and bloom['passed']
    u=bloom['trace']
    assert all(v[6]==0 and v[9]==137 for v in u)
    assert any(a[0]==46 and a[1]>=128 and a[2]==336 for v in u for a in v[10:])
    assert u[0][5]==1 and u[-1][5]==2 and max(v[7] for v in u)==88
    assert [v[7] for v in u if v[7]]==list(range(16,89,4))+list(range(84,19,-4)) and not u[-1][7]
    proof=dict(candidate_SHA256=CHILD,parent_SHA256=pair.CHILD,private_only=True,mapper_SHA256=PIN,
        tests=216,edges=8676,changed_bytes=len(changes),openings=samples(parent),
        flower_fixture=dict(sha=bloom["candidate_SHA256"],first_observed=next(v[0] for v in u if v[5]==2),max_reach=88),
        pickup=dict(first_observed=next(v[0] for v in t if v[5]),max_reach=64))
    (QA/'coop-rygar-reach-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read('rygar-reach-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==pair.CHILD and proof['tests']==216 and proof['edges']==8676
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (pair.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
