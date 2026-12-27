"""Controller-two turtle poses from the existing roster bank."""
from coop_mario_kernel import assemble
from coop_native_pose import READER

TURTLES=('leo','raph','mike_turtle','don')
IDS=(53,55,61,63)

def route(text,row,mode):
    from coop_ff import route as base
    return (base(text,row,'fighter').replace('{4,4,1,1,1,1}','{4,4,1}')
            .replace('==21 and r(0x6002)==22','==18 and r(0x6002)==19')
            .replace('r(0x5fef)==0',f'r(0x5fe6)=={TURTLES.index(mode)}')
            .replace("if n==50 then assert(pellets==2,'missing Buster graphics') end",
                     "assert(pellets==0,'Unexpected turtle projectile')"))

def renderer():
    code=assemble("""
ldx $5fe6
lda @ids,x
rts
ids:
.hex 35373d3f
.org ac16
ldx $0768
bpl @turtle
jmp $a89b
turtle:
lda $013c
beq @render
rts
walk:
.hex 08090a09
render:
lda $7da1
pha
cpx #$20
bcs @shell
jmp $aa8f
shell:
lda #$01
sta $06
lda #$d8
sta $7da1
sta $5116
lda $5dac
beq @normal
txa
and #$0a
lsr a
cmp #$04
bcc @ok
sbc #$02
ok:
tax
lda $cf5e,x
tay
bit $5da2
bvs @armedLeft
lda $ce36,x
sta $09
lda $ce3a,x
bne @ready
armedLeft:
lda $ceca,x
sta $09
lda $cece,x
bne @ready
normal:
ldy #$10
lda $5d9f
bne @direction
ldy #$09
lda $dd
and #$03
beq @direction
lda $5da3
lsr a
lsr a
and #$03
tax
ldy @walk,x
direction:
bit $5da2
bvs @left
lda $c000,y
sta $09
lda $c063,y
bne @ready
left:
lda $c5ba,y
sta $09
lda $c61d,y
ready:
sta $0a
lda $cdd0,y
sta $014e
lda #$82
sta $73e7
lda #$01
sta $73ee
inc $0146
ldy #$00
lda ($09),y
sta $05"""+READER.split('sta $05',1)[1].replace('sbc #$18','sbc #$10').replace('ora #$01','ora $06'),0xac0b)
    assert len(code)<=255,len(code)
    return code

def publication_address():
    """Return the shared native-list publication tail in the mounted worker."""
    code=renderer()
    marker=bytes.fromhex('8d4e01 a982 8de773 a901 8dee73 ee4601')
    assert code.count(marker)==1
    return 0xac0b+code.index(marker)

def mount(image):
    code=renderer()
    start=16+125*8192+0xc0b
    ref=start+16384
    assert image[start:start+len(code)]==image[ref:ref+len(code)]
    image[start:start+len(code)]=code
    return (125,0xc0b,len(code))

def check_opening(result,mode,receipt):
    i=TURTLES.index(mode)
    assert result['passed'] and set(result['rows'])=={'MARIO','LUIGI'}
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        poses=q['poses']
        assert len(poses)==121
        assert all(p[8:]==[0 if name=='MARIO' else 8,IDS[i]] for p in poses.values())
        assert poses['30'][2]==5 and poses['90'][2]==6 and poses['90'][7]<poses['30'][7]
        assert any(p[3] and p[2]==(9,6,8,11)[i] for p in poses.values())
        assert all(int(k) in (604,608,618,620) and v==255 for k,v in q['classPages'].items())

def check(image):
    """Exercise the assembled dispatch, pose records, clipping and OAM pressure."""
    from itertools import product
    from py65.devices.mpu6502 import MPU
    cpu=MPU()
    m=cpu.memory
    for bank,addr in ((125,0xa000),(88,0xc000)):
        start=16+bank*8192
        m[addr:addr+8192]=image[start:start+8192]
    count=0
    for i,pose,left,x,free in product(range(4),range(6),(0,1),(0,120,252),(0,3,48)):
        m[0x200:0x300]=[42]*256
        slots=[0x210+4*j for j in range(60) if j%5][:free]
        for slot in slots:m[slot]=248
        m[0x768]=IDS[i]
        m[0x5d9d],m[0x5d9e],m[0x5da2]=x,192,left*64
        m[0x7da1]=m[0x5116]=0x93
        m[0x146]=0
        m[0xdd]=(0,1,1,1,1,64)[pose]
        m[0x5d9f]=252 if pose==4 else 0
        m[0x5da3]=(pose-1)*4&255
        m[0x5dac]=12 if pose==5 else 0
        cpu.pc=0xa880
        for _ in range(3000):
            if cpu.pc==0x15a:break
            cpu.step()
        assert cpu.pc==0x15a and cpu.sp==255 and m[0x5116]==m[0x7da1]==0x93
        frame=(9,8,9,10,16,(35,11,35,35)[i])[pose]
        if pose==5:
            lo,hi=(0xceca,0xcece) if left else (0xce36,0xce3a)
            idx=i
        else:
            lo,hi=(0xc5ba,0xc61d) if left else (0xc000,0xc063)
            idx=frame
        p=m[lo+idx]+256*m[hi+idx]
        assert (m[0x73e7],m[0x14e],m[0x73ee],m[0x146])==(130,m[0xcdd0+frame],1,1)
        assert 0xc000<=p<0xe000 and 0<m[p]<=44 and m[p]%4==0
        expected=m[512:768]
        for slot,j in zip(slots,range(p+1,p+1+m[p],4)):
            tile,attr,dy,dx=m[j:j+4]
            assert tile<64
            sx=x+((dx+128)%256-128)
            expected[slot-512:slot-508]=[(176+dy)%256 if 0<=sx<256 else 248,tile|193,attr|1,sx if 0<=sx<256 else 248]
        assert m[512:768]==expected,(i,pose,left,x,free,m[p:p+30],m[528:564],expected[16:52])
        count+=1
    return count
