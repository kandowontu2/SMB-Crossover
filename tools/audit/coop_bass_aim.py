"""Seven direction P2 Bass shooting in the existing two-lane handler."""
import coop_bass_pair as rapid
from coop_bass_pair import g,walk,assemble,at,read,H,product
from coop_pair_shots import SHOTS

# A is the nonzero Up/Down mask, Y still identifies the partner.
# The active lane and facing bit are unchanged from spawn.
AIM="""
cpy #$83
bcc @flat
bcs @aiming
.org ab84
aiming:
cpy #$87
beq @beam
bcc @soldier
cpy #$8b
bne @flat
cmp #$08
bcc @diagonal
soldier:
lda $dd
and #$03
bne @diagonal
lda $5d9f
bne @vertical
beam:
lda $dd
and #$08
beq @flat
vertical:
lda #$80
sta $5dac,x
ldy #$04
bne @sign
diagonal:
lda #$03
bit $5da2
bvc @right
lda #$fd
right:
sta $5dac,x
ldy #$03
sign:
lda $dd
and #$08
beq @save
tya
eor #$ff
tay
iny
save:
tya
rts
flat:
lda #$00
rts
"""

def compose(parent):
    assert H(parent)==rapid.CHILD
    out=bytearray(parent)
    # C=1 from CPY #14 for Mario the Tank, LSR for guests, CMP #2 for fire
    # forms. The two-slot search and BIT facing both preserve it.
    head=SHOTS[:SHOTS.index('tick:')]
    head=head.replace('lda $0768','ldy $0768\ntya').replace('ldy $0768\ncpy','cpy')
    head=head.replace('lda $5dad\nbeq @free\ndex\nlda $5dac\nbne @run','search:\nlda $5dac,x\nbeq @free\ndex\nbpl @search\nbmi @run')
    head=head.replace('clc\nadc #$04','adc #$03')
    head=head.replace('lda #$00\nsta $5db4,x\njsr @aim','lda $dd\nand #$0c\nbeq @store\njsr $ab61\nstore:\nsta $5db4,x')
    head=head.replace('jsr @tick','jsr $a90a').replace('jsr @bump','jsr $aac1')
    old=assemble(SHOTS,0xa880)
    start=assemble(head,0xa880)
    aim=assemble(AIM,0xab61)
    assert len(start)==138 and len(aim)==len(old)-737,(len(start),len(aim),len(old))
    for offset,chunk in [(0,start),(737,aim[:7]),(772,aim[35:])]:
        p=at(110,0xa880+offset)
        assert out[p:p+len(chunk)]==old[offset:offset+len(chunk)]
        out[p:p+len(chunk)]=chunk
    return bytes(out)

CHILD='3a8a8906a8ee60117b8f25e235fbe1461b1ec75aef3027d01f65645483b16765'

def build():
    return compose(rapid.build())

def aim_replay(image):
    pair=g.reach.pair
    select=pair.route
    def play(text):
        menu=select(text).replace('s==7 then','s==9 then').replace('==7 and r(0x6002)==7','==9 and r(0x6002)==9')
        menu=menu.replace('s>=8 and 8 or 1','s==0 and 4 or 1').replace('up=p==8','up=p==8,down=p==4')
        start=menu.index(' emu.setInput({b=n>=35')
        end=menu.index('end),emu.eventType.inputPolled)',start)
        return menu[:start]+"""
 emu.setInput({},0,0)
 local k=math.floor((n-28)/24)
 local f=(n-28)%24
 local dir=({2,10,6,5,1,8,9})[k+1] or 0
 local p=f<5 and dir or 0
 emu.setInput({b=f==3 and dir>0,right=p&1~=0,left=p&2~=0,up=p&8~=0,down=p&4~=0},1,1)
 if f>=3 and f<=6 and dir>0 and qm.last~=n then
  qm.last=n
  qm.test=qm.test or {}
  local slot=k==5 and 0 or 1
  table.insert(qm.test,{n,r(0x768),dir,r(0xdd),r(0x5dac+slot),r(0x5db4+slot),r(0x5dae+slot),r(0x5db0+slot),r(0x5da2)})
 end
 """+menu[end:]
    with rapid.patch.object(pair,'route',play):
        pair.native(lambda:image,'MARIO','seven-directions')
    print(read('rygar-seven-directions')['trace'][1::4])

def native(image):
    assert H(image)==CHILD
    aim_replay(image)
    rapid.base.rygar(image,'seven')
    for hero in ('bass','bill','lance'):
        rapid.base.native(image,hero=='lance',bass=hero=='bass',prefix='seven')
    w=walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='seven')
    w.wall.partners(builder=lambda:image,digest=CHILD,receipt='coop-seven-opening.json')

def spawn_checks(parent,image,*,new_beams=None):
    from coop_full_selector import PARTNERS
    from py65.devices.mpu6502 import MPU
    pair=[]
    p=at(110,0xa880)
    for data in (parent,image):
        memory=bytearray(65536)
        memory[0xa000:0xc000]=data[p-0x880:p-0x880+8192]
        pair.append(MPU(memory=memory))
    count=0
    for hero,face,tier,pad,free in product(sorted(set(PARTNERS.values())|{35}), (0,64),range(3),
                                          (0,64,65,68,69,72,74,76),range(3)):
        states=[]
        for cpu in pair:
            m=cpu.memory
            m[0x5d9c:0x5dbd]=bytes(33)
            m[0x768],m[0x5daa],m[0xdd],m[0x5da2]=hero,tier,pad,face
            m[0x5d9d],m[0x5d9e],m[0x5d9f]=240,180,tier
            m[0x5dac:0x5dae]=[4 if free==0 else 0,4 if free<2 else 0]
            m[0x105]=0
            cpu.pc,cpu.sp,cpu.p=0xa880,244,32
            for _ in range(100):
                if cpu.pc in (0xa90a,0xa903):break
                cpu.step()
            assert cpu.pc in (0xa90a,0xa903)
            states.append((bytes(m[0x5d9c:0x5dbd]),m[0x105],cpu.sp,cpu.pc))
        if new_beams is not None and hero in new_beams and pad&8 and free:
            slot=free-1
            b=bytearray(states[0][0])
            b[16+slot],b[24+slot]=128,252
            states[0]=(bytes(b),*states[0][1:])
        elif new_beams is None and hero==139 and pad and free:
            slot=free-1
            vx,vy=(4,0)
            if pad&8:vx,vy=(3,-3) if pad&3 else (128,-4)
            elif pad&4:vx,vy=3,3
            if face:vx=-vx
            b=bytearray(states[0][0])
            b[16+slot],b[24+slot]=vx&255,vy&255
            states[0]=(bytes(b),*states[0][1:])
        assert states[0]==states[1],(hero,face,tier,pad,free,states)
        count+=1
    return count

def directions():
    row=read('rygar-seven-directions')
    assert row['passed'] and row['candidate_SHA256']==CHILD
    trace=row['trace']
    assert len(trace)==28
    for k,(pad,dx,dy) in enumerate(((2,-4,0),(10,-3,-3),(6,-3,3),(5,3,3),(1,4,0),(8,0,-4),(9,3,-3))):
        first,second=trace[4*k+1:4*k+3]
        assert first[1:6]==[139,pad,64+pad,(dx or 128)&255,dy&255]
        assert second[6]-first[6]==dx and second[7]-first[7]==dy
    return 7

def transitions(image):
    # Retire each shot immediately so the capacity limit cannot mask a
    # stale timer or button edge when gaining or losing a power level.
    pos=at(110,0xa000)
    count=0
    for hero,start,end in product((131,133,139),range(3),range(3)):
        if start==end:continue
        m=g.FlightBus(image)
        m[0x768],m[0x75b]=hero,2
        held=[]
        for frame in range(18):
            m[0xdd]=0 if frame==16 else 64
            m[0x5daa]=start if frame<4 else end
            m[0x5d9c:0x5da0]=[194,112,160,0]
            m[0x5dac]=m[0x5dad]=0
            g.tick(m)
            m[0xa000:0xc000]=image[pos:pos+8192]
            g.tick(m,0xa880)
            if m[0x5dad]:held.append(frame)
            assert m[0x75b]==2
            if frame==16:assert m[0x5db8]==0
        expected=[0,5,9,14,17] if hero==139 else ([0,10,17] if end==1 else [0,17])
        assert held==expected,(hero,start,end,held)
        count+=1
    return count

def qualify():
    parent=rapid.build()
    assert H(parent)==read('rapid-gate')['candidate_SHA256']
    image=compose(parent)
    aim=dict(directions=directions(),spawn_checks=spawn_checks(parent,image),tier_changes=transitions(image))
    rapid.base.verify(parent,image,walk.f.raw_input(),CHILD,'seven',True,aim=aim)

def install():
    assert read('seven-gate')['directions']==7
    rapid.base.install_checked(build,'seven',rapid.CHILD,CHILD,81)
