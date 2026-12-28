"""Independent second-controller lift checks on the assembled cartridge."""
from py65.devices.mpu6502 import MPU
from coop_menu_matrix import PARTNERS


def check(image):
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    for bank,addr in ((43,0xa000),(78,0xc000)):
        at=16+8192*bank
        m[addr:addr+8192]=image[at:at+8192]
    def tick(pad=0):
        m[0xdd]=pad
        cpu.pc,cpu.sp=0xa880,255
        actor=bytes(m[0x10:0x25]+m[0x5d:0x63]+m[0x76:0x7c]+m[0xbe:0xc4])
        for _ in range(1800):
            if cpu.pc==0x15a:break
            cpu.step()
        assert cpu.pc==0x15a and not m[0x5dab]
        assert actor==m[0x10:0x25]+m[0x5d:0x63]+m[0x76:0x7c]+m[0xbe:0xc4]
        return m[0x5d9e]
    count=0
    for partner in sorted(set(PARTNERS.values())):
        for form in range(3):
            for i,kind in enumerate((0x25,0x26,0x27,0x28,0x29,0x2a)):
                m[:0x800]=bytes(2048)
                m[15],m[0x768],m[0x71f]=8,partner,224
                m[0x10+i],m[0x17+i],m[0xa5+i],m[0x646+i]=1,kind,1,6
                m[0x5d+i],m[0x76+i],m[0xbe+i]=0,252,130
                m[0x5d9c:0x5dbd]=bytes([194,48,110,5])+bytes(29)
                m[0x5daa],m[0x5da1]=form,224
                assert tick()==114,(partner,form,kind,m[0x5d9e])
                for dy in (-1,-1,0,1,1):
                    m[0xbe+i]+=dy
                    assert tick()==m[0xbe+i]-16
                tick(128)
                assert tick(128)<114
                m[0x5d9e],m[0x5d9f]=116,253
                assert tick(128)<116 and m[0x5d9f]>=128
                m[0x5d9e],m[0x5d9f],m[0x5d9d]=114,4,77
                assert tick()>114
                m[0x5d+i],m[0x5d9e],m[0x5d9f],m[0x5d9d]=1,114,4,48
                assert tick()>114
                m[0x5d+i]=0
                for width,box,state in ((16,5,0x60),(32,5,0),(48,6,0)):
                    m[0x646+i],m[0x1f+i]=box,state
                    for delta in (-13,-12,width-2,width-1):
                        m[0x5d9d],m[0x5d9e],m[0x5d9f]=28+delta,114,4
                        assert (tick()==114)==(-12<=delta<=width-2),(kind,width,delta)
                count+=1
    assert check_carry(tick,m)==(516,774)
    return count


def check_carry(tick,m):
    pairs=rides=0
    for partner in sorted(set(PARTNERS.values())):
        def setup(kind):
            m[:0x800]=bytes(2048)
            m[15],m[0x768]=8,partner
            m[0x10],m[0x17],m[0xa5],m[0x646]=1,kind,1,6
            m[0x76],m[0xbe]=80,144
            m[0x5d9c:0x5dbd]=bytes([194,88,128])+bytes(30)
        for kind in (43,44):
            for world in (0,1,4):
                for alt in (False,True):
                    setup(kind)
                    m[0x755],m[0x764],m[0xbe],m[0x1f]=0x62,world,48,109
                    top=(109 if world else 176) if alt else 48
                    m[0x5d9e],m[0x5d9f]=top-17,3
                    assert tick()==top-16,(partner,kind,world,alt)
                    m[0x5d9d],m[0x5d9f]=104,3
                    assert tick()>top-16
                    pairs+=1
        for direction in (-1,1):
            for speed in (0,5,14):
                for fraction in (0,224):
                    setup(40)
                    m[0x47],m[0x8f]=speed,2 if direction>0 else 0
                    total=fraction+16*speed*direction
                    m[0x5d0]=total&255
                    assert tick()==128 and m[0x5d9d]==88+total//256
                    rides+=1
            for blocked in (False,True):
                setup(40)
                m[0x1f],m[0x73ae],m[0x73b7]=64,1,0
                m[0x7396],m[0x739f]=(255+2*direction)&255,255
                m[0x5d9d]=82 if direction>0 else 78
                before=m[0x5d9d]
                if blocked:m[0x360+(6 if direction>0 else 4)]=0x51
                assert tick()==128
                assert m[0x5d9d]==before+(0 if blocked else direction*2),(direction,blocked,m[0x5d9d])
                rides+=1
        for paused in (0,1):
            setup(42)
            m[0x47],m[0x74a]=16,paused
            assert tick()==128 and m[0x5d9d]==89-paused
            rides+=1
    return pairs,rides


KINDS={'carry':40,'pairlift':43,'rightlift':42,'droplift':41}


def fixture(image,mode):
    """Only in the test image, clear 1-1 terrain objects and spawn one native lift."""
    assert mode in KINDS
    original=bytes.fromhex('1ec2006b068b8663b7')
    assert image.count(original)==1
    room=bytes.fromhex('50210781472457006301')
    assert image.count(room)==1
    image=image.replace(room,room[:2]+bytes([253])+room[3:])
    return image.replace(original,bytes([0x39,0x80|KINDS[mode],255])+original[3:])


def route(text,mode):
    text=text.replace("for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
                      "assert(r(0x754)==5,'Expected 1-1')")
    text=text.replace('#qm.stage_Main_costs>=186','#qm.stage_Main_costs>=570').replace('#audio.frames<=192','#audio.frames<=620')
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    return text[:a]+"""
 local cam=r(0x71d)*256+r(0x71f)
 emu.setInput({right=r(0x75)+256*r(0x5c)<215},0,0)
 emu.setInput({right=n<STOP,a=n>=250 and n<290},1,1)
 for i=0,5 do
  if r(16+i)==1 and r(23+i)>=40 and r(23+i)<=44 and qm.sample~=n then
   qm.sample=n
   qm.lift=qm.lift or {}
   table.insert(qm.lift,{n,cam+r(0x5d9d),r(0x5d9e),r(0x76+i)+256*r(0x5d+i),r(0xbe+i),r(0x5d+i),r(0xa5+i),r(0x75),r(0x17+i)})
  end
 end
""".replace("STOP","170" if mode!="pairlift" else "176")+text[b:]


def verify(result,mode):
    assert result['passed'] and set(result['rows'])=={'MARIO','LUIGI'}
    for name,row in result['rows'].items():
        samples=row['receipt']['qm'].get('lift',[])
        assert len(samples)>220
        assert all(p[8]==KINDS[mode] for p in samples)
        if mode in ('rightlift','droplift'):
            # P1 stops before the platform. Only P2 jumps, starting at 250.
            assert all(p[7]<260 for p in samples)
            initial=[p for p in samples if 100<=p[0]<250]
            assert len(initial)>80 and all(p[3:5]==[304,144] for p in initial)
            riding=[p for p in samples if p[0]>250 and p[2]+16==p[4] and p[4]<208]
            assert len(riding)>=20,(name,mode,len(riding))
            if mode=='rightlift':
                assert riding[0][3]==304 and riding[0][4]==144
                assert all(p[1]-p[3]==riding[0][1]-304 for p in riding[:20])
                assert riding[19][3]-304>=18
            else:
                assert riding[0][4]==144 and riding[-1][4]>195
                assert all(p[3]==304 for p in riding)
                assert any(p[2]==192 and p[4]>208 for p in samples if p[0]>300)
        elif mode=='carry':
            riding=[p for p in samples if p[0]>=300]
            assert all(p[2]+16==p[4] for p in riding)
            assert len(riding)>100
            assert min(p[3] for p in riding)<min(riding[0][3],riding[-1][3])-20
            assert max(p[1] for p in riding)-min(p[1] for p in riding)>20
            assert len({p[1]-p[3] for p in riding})==1
        else:
            for delta in (0,128):
                riding=[p for p in samples if p[2]+16==(p[4]+delta)&255]
                assert len(riding)>25 and max(p[2] for p in riding)-min(p[2] for p in riding)>20
