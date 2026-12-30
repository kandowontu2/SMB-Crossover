"""Independent SMB2 and Doki Doki Panic partner jump charge."""
from unittest.mock import patch
from itertools import product
import coop_partner_stride as prev
from coop_partner_stride import CHR,H,QA,read,ring,bodies
from coop_partner_ring import at
import coop_rygar_ground as ground

MOUNT="""
.segment "BODY"
 lda #0
 sta $06
 sta $03
Pass:
 ldx #0
 lda #$c0
 sta $04
Page:
 txa
 eor #6
 beq High
 lda #3
High:
 sta $5130
 lda PageLow,x
 sta $5127
 sta $512b
 bit $2002
 lda #$1c
 sta $2006
 ldy #0
 sty $2006
 lda $2007
Byte:
 lda $2007
 bit $06
 bmi Compare
 sta ($03),y
Compare:
 cmp ($03),y
 bne Invalid
 iny
 beq Roll
 cpy #$f0
 bne Byte
 lda $04
 eor #$df
 bne Byte
 bit $06
 bmi Verified
 dec $06
 bmi Pass
Roll:
 inc $04
 lda $04
 and #3
 bne Byte
 inx
 bne Page
Verified:
 rts
Invalid:
 lda #3
 rts
PageLow:
 .byte 222,225,247,248,249,250,212,166
"""


def loader():
    import coop_ram_mount as m
    return m.assemble(MOUNT,{'BODY':(0xaa9a,256)})['images']['BODY']

# Odd guest IDs don't use the Mario horizontal fraction. A committed
# charge survives standing still and is consumed only on a fresh A edge.
# Use the existing common pixel sweep, collision and hover counters.
CODE="""
cmp #$89
bne @other
jmp $a870
other:
cmp #$d1
bcs @family
jmp $a833
family:
jsr $c4b9
lda $0706
ora $5d9f
bne @clear
jsr $c7dc
beq @clear
lda $dd
and #$03
bne @clear
lda $5db8
cmp #$3c
bcs @armed
lda $dd
and #$04
beq @clear
inc $5db8
lda $5db8
cmp #$3c
bcc @edge
armed:
bit $dd
bpl @done
bit $5da0
bmi @done
ldx $0768
ldy #$ff
lda #$f7
cpx #$d3
beq @higher
cpx #$df
beq @higher
cpx #$db
beq @hover
cpx #$d7
bne @launch
hover:
ldy #$3c
bne @launch
higher:
lda #$f6
launch:
sta $5d9f
sty $5db9
clear:
lda #$00
sta $5db8
done:
clc
rts
edge:
bit $dd
bpl @done
bit $5da0
bpl @clear
bmi @done
"""


def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    p=at(125,0xaa9a)
    assert parent[p+96:p+104]==bytes.fromhex('dee1f7f8f9fad4a6')
    body=loader()
    assert len(body)==104
    out[p:p+104]=body
    pos=ring.BASE+768
    code=bodies.assemble(CODE,0xbf00)
    assert len(code)<=240 and parent[pos:pos+240]==b'\xff'*224+bytes(16)
    out[pos:pos+len(code)]=code
    p=CHR+1018*1024+8
    rygar=CHR+1015*1024+0x70
    assert parent[rygar:rygar+8]==bytes.fromhex('20b9c4a9018dbc5d')
    assert parent[p:p+3]==bytes.fromhex('4c33a8')
    out[p:p+3]=bytes.fromhex('4c00bf')
    # Start one slot beyond the search and predecrement for every piece.
    # The last allocated piece is never probed again. On exhaustion, the
    # remaining two calls step from $0c to $08 and $04 without wrapping.
    packet=CHR+1015*1024
    p=parent.index(bytes.fromhex('a2fca50338e904a0822027aa'),packet,packet+1024)
    out[p+1]=0
    p=packet+0x229
    assert parent[p:p+17]==bytes.fromhex('e010900dbd0002c9f0b007cacacacad0ef')
    out[p:p+17]=bytes.fromhex('cacacacae0109009bd0002c9f090f1b001')
    # The disc already drew its OAM before the shared shot collision pass.
    # Don't search for a fourth empty slot only to reject it after the scan.
    p=at(110,0xa99d)
    old=bytes.fromhex('a0fcb90002c9f0b00988888888c010b0f160ad6807c989f0e1')
    assert parent[p:p+len(old)]==old
    # Reload the hero after scanning (A is the free sprite's Y). Recover
    # three bytes by testing the enemy state with one type-specific mask.
    hit=at(110,0xaa3e)
    bump=at(110,0xaabd)
    src=ring.prev.prev.aim.SHOTS.split('\nhit:\n',1)[1].split('bump:\n',1)[0]
    assert bodies.assemble(src,0xaa3e)==parent[hit:bump]
    # Goombas accept states 0 and 1. Everyone else rejects bit 5.
    src=src[:src.index('cmp #$06')]+"""cmp #$06
beq @goomba
state:
lda #$20
bne @mask
goomba:
lda #$fe
mask:
and $001f,y
"""+src[src.index('bne @skip\nlda $00a5,y'):]
    new=bodies.assemble(src,0xaa41)
    assert len(new)==bump-hit-3
    out[hit+3:bump]=new
    out[p:hit+3]=bytes.fromhex('ad6807c989f0f3')+old[:18]+old[18:21]+parent[p+len(old):hit]
    for call in (bytes.fromhex('2006aa'),bytes.fromhex('203eaa')):
        offset=at(110,0xa90a)
        end=at(110,0xa99d)
        assert parent[offset:end].count(call)==(2 if call[1]==6 else 1)
        out[offset:end]=out[offset:end].replace(call,bytes([32,call[1]+3,170]))
    return bytes(out)


class Bus(ground.FlightBus):
    def map(self,index,tag):
        super().map(index,tag)
        if tag==12:
            for start,page,size in ((0xb800,212,1024),(0xbc00,934,1008)):
                p=CHR+page*1024
                list.__setitem__(self,slice(start,start+size),self.image[p:p+size])


def mount(image):
    import coop_expanded_checks as e
    real=e.mounted_bus
    def bus(*args):
        m=real(*args)
        for page,size in ((212,1024),(934,1008)):
            start=CHR+page*1024
            m.pages[page]=image[start:start+1024]
            m.payload+=m.pages[page][:size]
        if len(m.ram)==16:
            m.ram[12][6144:8176]=bytes(v^90 for v in m.payload[6144:])
        return m
    with patch.object(e,'mounted_bus',bus):
        result=e.check_mount(image)
        for k in (6144,7167,7168,7424,7935,7936,8159,8175):
            e.mount_case(image,16,0,True,dict(ignore_write=(12,k)))
            e.mount_case(image,16,0,True,dict(ppu_read=k+2+k//1024))
            e.mount_case(image,16,0,True,dict(ppu_read=k+2+k//1024+8184))
            result['fault_refusals']+=3
    return result


def actor(image,hero=209):
    m=Bus(image)
    m[0x768],m[0xf],m[0x75b]=hero,8,1
    m[0x3b0:0x3c0]=[0x54]*16
    m[0x5d9c:0x5da0]=[194,96,192,0]
    m[0x5daa]=2
    m[0x5c6c]=27
    return m


def step(m,pad):
    tier=m[0x5daa]
    m[0xdd]=pad
    m[0x200:0x300]=[248]*256
    carry,cost=ground.tick(m)
    assert not carry and m[0x5c6c]==27 and m[0x75b]==1 and m[0x5daa]==tier
    return m[0x5db8],m[0x5d9f],m[0x5db9]

import coop_smb2 as family
import coop_rygar_pair as pair


def play(image,idx,charged=True,*,double=False):
    def route(text):
        text=original(text)
        a=text.index(' for i=1,12 do')
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 if r(0x7309)==0 then for j=1,3 do edge(4) end end
 assert(r(0x7309)==24 and r(0x6002)==25,'slot '..r(0x7309))
 for j=1,8 do
  if r(0x5fe3)==INDEX then break end
  edge(32)
 end
 assert(r(0x5fe3)==INDEX)
""".replace('INDEX',str(idx))+text[b:]
        text=text.replace('right=p==1,up=p==8','right=p==1,up=p==8,down=p==4')
        a=text.index(' emu.setInput({b=n>=35')
        b=text.index('end),emu.eventType.inputPolled)',a)
        return text[:a]+"""
 emu.setInput({a=n>=98 and n<117,down=n>=50 and n<LEAD},0,0)
 emu.setInput({down=n>=32 and n<STOP,a=n>=98 and n<118},1,1)
 if n>=30 and n<=185 and qm.last~=n then
  qm.last=n
  qm.test=qm.test or {}
  table.insert(qm.test,{n,r(0x768),r(0x5db8),r(0x5d9e),r(0x5d9f),r(0x5db9),r(0xbd),r(0x5c6c),r(0xdd)})
 end
 """.replace('STOP','92' if charged else '91').replace('LEAD','87' if double else '0')+text[b:]
    original=pair.route
    tag='superjump-'+family.MODES[idx]+('-double' if double else '')+('' if charged else '-short')
    with patch.object(pair,'route',route):
        pair.native(lambda:image,family.NAMES[idx] if double else 'MARIO',tag)
    t=read('rygar-'+tag)['trace']
    print(tag,t[61:64],t[69],min(k[3] for k in t),t[-1],flush=True)

CHILD='8a87b9cf607a786f50b1fcf9254168ef3ed54b76c28578dedf96fa7781dbcc33'


def build():
    return compose(prev.build())


def simulations(parent,image):
    with patch.object(ground,'FlightBus',Bus):
        unchanged,cost=ground.movement(parent,image)
        stances=ground.stances(image)
    count=0
    for idx,kind,tier in product(range(8),('dry','lift','early','held','move','water','air','gap'),range(3)):
        m=actor(image,209+2*idx)
        m[0x5daa]=tier
        if kind=='lift':
            m[0x5d9e]=157
            m[0x11],m[0x18],m[0xa6],m[0x77],m[0xbf]=1,0x26,1,88,173
        for n in range(1,61):
            pad=4+(128 if kind=='held' else 0)
            if n==60 and kind=='early':pad=0
            m[0x5da0]=pad
            state=step(m,pad)
            assert state==(n if pad else 0,0,0),(kind,n,state)
        if kind=='water':m[0x706]=1
        if kind=='air':m[0x5d9f]=1
        if kind=='gap':m[0x3b0:0x3c0]=[0]*16
        if kind=='move':pad=1
        else:pad=128
        m[0x5da0]=128 if kind=='held' else 0
        state=step(m,pad)
        expected=(0,246 if idx in (1,7) else 247,60 if idx in (3,5) else 255)
        if kind=='held':expected=(60,0,0)
        elif kind not in ('dry','lift'):expected=(0,int(kind=='air'),0)
        assert state==expected,(idx,kind,state,expected)
        count+=1
    return dict(motion=unchanged,max_extra_movement_cycles=cost,stances=stances,charge_cases=count)

def verify(idx,double=False):
    traces=[]
    for suffix in ('-short',''):
        row=read('rygar-superjump-'+family.MODES[idx]+('-double' if double else '')+suffix)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        trace={v[0]:v for v in row['trace']}
        if double:
            assert idx==0 and len(trace)>=150
            assert [trace[n][7] for n in (50,51,87,88)]==[0,1,37,0]
        else:
            assert len(trace)==156
        for n,v in trace.items():
            assert v[1]==209+2*idx
            if n<=91:
                assert v[2]==max(0,n-32)
            elif n<=98:
                assert v[2]==(0 if suffix else 60)
            else:
                assert v[2]==0
        assert trace[99][8]==128 and trace[185][3:6]==[192,0,0]
        traces.append(trace)
    short,full=traces
    assert short.keys()==full.keys()
    assert all(short[n][6:8]==full[n][6:8] for n in short)
    assert min(v[6] for v in full.values())<full[30][6]
    apex=[min(v[3] for v in t.values()) for t in traces]
    assert apex[0]>apex[1]
    assert full[99][4:6]==[246 if idx in (1,7) else 247,60 if idx in (3,5) else 255]
    return dict(short_rise_px=192-apex[0],charged_rise_px=192-apex[1],lead_samples_matched=len(full))


def controls(image):
    aim=ring.prev.prev.aim
    aim.rapid.base.rygar(image,'superjump')
    w=aim.walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='superjump')


def jumps(image):
    assert H(image)==CHILD
    for idx in range(8):
        for charged in (True,False):
            play(image,idx,charged)
        verify(idx)
    for charged in (True,False):
        play(image,0,charged,double=True)
    verify(0,True)

def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('stride-gate')['candidate_SHA256']
    cases={name:verify(idx) for idx,name in enumerate(family.NAMES)}
    for pose_name in ('standing','duck'):
        row=read('rygar-superjump-'+pose_name)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-stride-'+pose_name)['trace']
        assert row['rows']['LEONARDO']['receipt']['native_lag_NMI']<=7
    stage=read('superjump-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    disc=ground.reach
    checks=dict(sprites=draw_checks(parent,image),disc_slots=slots(parent,image),
                disc_hits=disc.test(image,contact_pc=ground.walk.f.star.addr('contact'),body_height=1),
                disc_edges=disc.edges(image),enemy_states=enemy_states(parent,image))
    assert checks['disc_hits']==216 and checks['disc_edges']==8676
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,shots=checks,
        private_only=True,simulation=simulations(parent,image),openings=cases,
        double_smb2_mario=verify(0,True),
        bootstrap=mount(image),worker_bytes=len(bodies.assemble(CODE,0xbf00)),
        scope='P2 SMB2 and Doki Doki Panic charged jumps. Threshold, normal jump, neutral hold, height, landing and simultaneous P1 Mario jump. Integer partner physics. No hardware test.')
    (QA/'coop-superjump-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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



def slots(parent,image):
    from py65.devices.mpu6502 import MPU
    cpus=[]
    for data in (parent,image):
        m=bytearray(65536)
        p=CHR+1015*1024
        m[0xa800:0xac00]=data[p:p+1024]
        cpus.append(MPU(memory=m))
    count=0
    for side,reach,free in product((0,64),(24,40,64,88),range(256)):
        results=[]
        for cpu in cpus:
            m=cpu.memory
            m[0x200:0x300]=bytes([17,18,19,20])*64
            for k,slot in enumerate((16,20,24,64,100,244,248,252)):
                if free&(1<<k):m[0x200+slot]=248
            m[0x5d9d],m[0x5d9e]=120,192
            m[0x5db2],m[0x5db3],m[0x5dad]=128|side,reach+4,128
            cpu.pc,cpu.sp,cpu.p=0xa91f,255,32
            cpu.stPushWord(0x7fff)
            for _ in range(1100):
                if cpu.pc==0x8000:break
                cpu.step()
            assert cpu.pc==0x8000 and cpu.sp==255
            assert m[0x200:0x210]==bytes([17,18,19,20])*4
            assert m[0x200:0x300:4].count(248)==max(0,free.bit_count()-3)
            results.append(m[0x200:0x300])
        assert results[0]==results[1]
        count+=1
    return count


def enemy_states(parent,image):
    from py65.devices.mpu6502 import MPU
    cpus=[]
    for data in (parent,image):
        m=bytearray(65536)
        p=at(110,0xa000)
        m[0xa000:0xc000]=data[p:p+8192]
        m[0x15]=m[0xaa]=1
        cpus.append(MPU(memory=m))
    for enemy,state in product((0,6,20,21,45,255),range(256)):
        for cpu,start in zip(cpus,(0xaa3e,0xaa41)):
            cpu.memory[0x1c],cpu.memory[0x24]=enemy,state
            cpu.pc,cpu.sp,cpu.p,cpu.x=start,255,32,0
            cpu.stPushWord(0x7fff)
            for _ in range(100):
                if cpu.pc in (0x9a8f,0x8000):break
                cpu.step()
            impact=(enemy<21 or enemy==45) and (state<2 if enemy==6 else not state&32)
            assert cpu.pc==(0x9a8f if impact else 0x8000),(enemy,state,cpu.pc)
    return 6*256


def draw_checks(parent,image):
    from py65.devices.mpu6502 import MPU
    from coop_menu_matrix import PARTNERS
    cpus=[]
    for data in (parent,image):
        m=bytearray(65536)
        p=at(110,0xa000)
        m[0xa000:0xc000]=data[p:p+8192]
        cpus.append(MPU(memory=m))
    count=0
    for hero,x,lead,phase,free in product(sorted(set(PARTNERS.values())|{35}),(0,1),
                                         (0,40),range(8),(0,16,120,252)):
        states=[]
        for cpu in cpus:
            m=cpu.memory
            m[0x146:0x14f]=bytes(range(9))
            m[0x73e6]=3
            m[0x768],m[0x6002],m[0xe]=hero,lead,phase
            m[0x5dae+x],m[0x5db0+x]=76,180
            m[0x200:0x300]=bytes([36,8,1,16])*64
            if free:m[0x200+free]=248
            cpu.pc,cpu.sp,cpu.p,cpu.x=0xa998,244,32,x
            cpu.stPushWord(0x7fff)
            for _ in range(720):
                if cpu.pc==0x8000:break
                cpu.step()
            assert cpu.pc==0x8000 and cpu.x==x and cpu.sp==244
            if free and hero!=137:
                assert m[0x200+free]==180 and m[0x203+free]==76
                assert m[0x201+free]==(88 if hero&1 else (60 if lead==40 else 189)|(phase&2))
            states.append((bytes(m[0x200:0x300]),bytes(m[0x146:0x14f]),m[0x73e6]))
        assert states[0]==states[1],(hero,x,lead,phase,free)
        count+=1
    return count
