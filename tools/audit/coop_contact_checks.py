"""Exercise assembled P2 contacts and the handoff to the native shot handler."""
from py65.devices.mpu6502 import MPU
from itertools import product


def check(image,*,contact_pc=None,contact_only=False):
    cpu=MPU()
    m=cpu.memory
    native=16+8192*126
    m[0x9d83:0x9d93]=image[native+0x1d83:native+0x1d93]
    def load(bank,signature):
        base=16+8192*bank
        page=image[base:base+8192]
        m[0xa000:0xc000]=page
        return 0xa000+page.index(bytes.fromhex(signature))
    def run(entry):
        cpu.pc=entry
        cpu.stPushWord(0x7fff)
        for _ in range(512):
            if cpu.pc==0x8000:
                assert cpu.sp==255
                return
            cpu.step()
        raise AssertionError(hex(cpu.pc))
    entry=load(43,'ae ab 5d a9 00 8d ab 5d ad a8 5d'+(' f0 04 ce a8 5d 60' if contact_pc is None else ''))
    if contact_pc is not None:assert entry==contact_pc
    points={5:6,7:6,8:2,17:5,20:2,51:2}
    hazards=(10,11,12,13,18,21)
    contacts=0
    for slot in range(6):
        for actor in (*points,*hazards,4,9,19,36):
            for mode in ('above','side','defeated','below','wrap','far'):
                m[0x10:0x16]=[0]*6
                m[0x10+slot],m[0x17+slot]=1,actor
                m[0x1f+slot]=32 if mode=='defeated' else 0
                m[0xa5+slot],m[0x76+slot]=1,64
                m[0xbe+slot]=255 if mode=='wrap' else 168
                m[0x5da8],m[0x5daa]=0,2
                m[0x5d9d]=235 if mode=='far' else 64
                m[0x5d9e]={'wrap':1,'side':168,'below':201}.get(mode,157)
                m[0x5d9f]=4
                m[0x105]=m[0x10d+slot]=0
                m[0x47+slot],m[0x8f+slot],m[0x603+slot]=8,3,128
                m[0x53f+slot]=2
                m[0x75b],m[0x8e],m[0x753]=1,249,1
                run(entry)
                assert (m[0x75b],m[0x8e],m[0x53f+slot])==(1,249,2)
                if actor in points and mode=='above':
                    assert m[0x1f+slot]==32 and m[0x5d9f]==253
                    assert m[0x47+slot]==m[0x8f+slot]==m[0x603+slot]==0
                    assert m[0x10d+slot]==points[actor] and m[0x105]==4
                    assert (m[0x114+slot],m[0x11b+slot])==(64,166)
                elif mode in ('above','side') and (actor in points or actor in hazards):
                    assert m[0x5daa]==1 and m[0x5da8]==64 and not m[0x105],(actor,mode)
                else:
                    assert m[0x5daa]==2 and not m[0x5da8] and not m[0x105],(actor,mode)
                contacts+=1
    # Leave the enemy alive in the stub to prove the same thrust can't
    # trigger a second hit even on an enemy that survives the first.
    m[0x9a8f:0x9a92]=[0xe6,0x02,0x60]
    melee=0
    for slot in range(6):
        for sign in (-1,1):
            for timer in (0,1,4,7,8,12):
                for hero,gap in product((5,7,13,21,29,31,53,55,61,63),(-20,3,4,16,21,22,29,30,39,43,44)):
                    m[0x10:0x16]=[0]*6
                    m[0x10+slot],m[0x17+slot],m[0x1f+slot]=1,6,0
                    m[0xa5+slot],m[0x76+slot],m[0xbe+slot]=1,112+sign*gap,184
                    m[0x5d9d:0x5da0]=[112,192,0]
                    m[0x768],m[0x5da2]=hero,64 if sign<0 else 0
                    m[0x5dac],m[0x5dad],m[0x5da8]=timer,0,0
                    m[2],m[4],m[13]=0,77,88
                    run(entry)
                    reach=44 if hero==13 else 30
                    expected=timer>0 and 4<=gap<(reach if timer>=8 else 22)
                    assert m[2]==m[0x5dad]==expected,(hero,timer,gap,slot,sign)
                    if expected:
                        run(entry)
                        assert m[2]==1
                    assert (m[4],m[13])==(77,88)
                    melee+=1
    if contact_only:
        # The remaining cases exercise the historical projectile driver.
        return dict(contacts=contacts, melee=melee)
    entry=load(110,'a0 05 b9 10 00')
    # Count the native collision ingress, without invoking its unrelated
    # reward code. Mesen's impact route exercises that continuation.
    m[0x9a8f:0x9a92]=[0xe6,0x02,0x60]
    shots=0
    for slot in range(6):
        m[0x10:0x16]=[0]*6
        m[0x10+slot],m[0x17+slot],m[0x1f+slot]=1,6,0
        for lane in range(2):
            for horizontal in (True,False):
                for target in (0,5,127,249,255):
                    for pos in (0,1,5,13,244,247,254,255,target-12,target-11,target-7,
                                target-6,target,target+8,target+9,target+13,target+14):
                        if not 0<=pos<=255:continue
                        cpu.x=lane
                        m[2]=0
                        m[0x76+slot],m[0xbe+slot]=(target,120) if horizontal else (120,target)
                        m[0x5dae+lane],m[0x5db0+lane]=(pos,120) if horizontal else (120,pos)
                        run(entry)
                        expected=(-6<=pos-target<14) if horizontal else (-11<=pos-target<9)
                        assert m[2]==(cpu.p&1)==expected and cpu.x==lane,(slot,lane,horizontal,target,pos)
                        shots+=1
    # Run launch and two subsequent updates in an empty room. Reverse facing
    # and release B on the second update. Cross a camera page on the third.
    trajectories=0
    for hero in (1,129,135,131,133,137,139,141,143):
        for facing in (1,-1):
            for airborne in (False,True):
                for horizontal in (False,True):
                    for vertical in (-1,0,1):
                        m[:0x800]=[0]*0x800
                        m[0x200:0x300:4]=[248]*64
                        m[0x5d9c:0x5dbd]=[0]*33
                        m[0x768]=hero
                        m[0x5d9d],m[0x5d9e]=96,128
                        m[0x5d9f]=254 if airborne else 0
                        m[0x5da2]=64 if facing<0 else 0
                        m[0x5db7]=254
                        m[0xdd]=64 | ((1 if facing>0 else 2) if horizontal else 0) | {-1:8,0:0,1:4}[vertical]
                        dx,dy=4*facing,0
                        if hero==135 and vertical<0:
                            dx,dy=0,-4
                        if hero in (131,133) and vertical:
                            if horizontal:
                                dx,dy=3*facing,3*vertical
                            elif airborne or vertical<0:
                                dx,dy=0,4*vertical
                        for tick in (1,2,3):
                            m[0x71f]=(253+tick)%256
                            m[0x71d]=int(tick==3)
                            run(0xa880)
                            assert m[0x5dad] and not m[0x5dac]
                            assert (m[0x5daf],m[0x5db1])==(100+tick*dx-(tick-1),120+tick*dy)
                            m[0xdd]=0
                            m[0x5da2]^=64
                        trajectories+=1
    # Execute the native erase and tally increment. Stop before each banked
    # renderer/scoring call, which the controller test exercises in Mesen.
    m[0x9d2b:0x9d58]=image[native+0x1d2b:native+0x1d58]
    assert m[0x9d31]==m[0x9d57]==0x8d
    m[0x9d31]=m[0x9d57]=0x60
    coins=0
    # The Kirby pose reader moved the second JSR target from AC55 to
    # ACB7. The collection entry after both calls stays at AB98.
    start=16+109*8192+0xb92
    signature=image[start:start+9]
    assert signature in (bytes.fromhex('20 85 a9 20 55 ac ad 74 07'),
                         bytes.fromhex('20 85 a9 20 b7 ac ad 74 07'))
    assert load(109,signature.hex())==0xab92
    for page in (0,1):
        for scroll in (0,159,160,255):
            for tile in (1,193,194,195,196):
                for form in (0,1,2):
                    for upper in (0,1):
                        for busy in (0,6):
                            m[:0x800]=[0]*0x800
                            m[0x5d9c:0x5dbd]=[0]*33
                            m[0x768]=5
                            m[0x5d9d],m[0x5d9e],m[0x5daa]=88,128,form
                            m[0x71d],m[0x71f],m[0x774]=page,scroll,busy
                            column=(256*page+scroll+96)//16%32
                            cell=0x300+(column//16)*208+column%16+96-upper*16
                            m[cell]=tile
                            run(0xab98)
                            take=tile in (194,195) and not busy and (not upper or form>0)
                            assert m[cell]==(0 if take else tile)
                            assert m[0x74b]==m[0x104]==int(take)
                            coins+=1
    return dict(contacts=contacts,shot_bounds=shots,trajectories=trajectories,sword_bounds=melee,coin_cells=coins)


def check_native_poses(image):
    """Exercise the assembled native reader with free, partial and full OAM."""
    cpu=MPU()
    m=cpu.memory
    start=16+120*8192
    m[0xa000:0xc000]=image[start:start+8192]
    cases=0
    for pose,left,free in product(range(70),(0,1),(0,2,60)):
        hero=131 if pose<10 else 133 if pose<20 else 135 if pose<28 else (129,137,139,141,143,21)[(pose-28)//7]
        index=pose%10 if pose<28 else (pose-28)%7
        m[0x768],m[0x5da2],m[0x5d9f]=hero,left*64,0
        m[0xdd]=8 if index==7 else 9 if index==8 else 5 if index==9 else 0
        m[0x5d9d],m[0x5d9e]=96,128
        m[0x7da1]=m[0x5116]=0xbe
        m[0x200:0x300]=[77]*256
        m[0x210:0x210+4*free:4]=[248]*free
        expected=m[0x200:0x300]
        cpu.a,cpu.x,cpu.pc=hero,min(index,6),0xac37
        cpu.stPushWord(0x7fff)
        switches=[]
        for _ in range(1400):
            if cpu.pc==0x8000:
                break
            old=m[0x5116]
            cpu.step()
            if m[0x5116]!=old:
                switches.append(m[0x5116])
                at=16+(m[0x5116]&127)*8192
                m[0xc000:0xe000]=image[at:at+8192]
        bank={135:13,129:65,137:32,139:34,141:35,143:36,21:33}.get(hero,19)
        assert switches==[bank|128,0xbe] and m[0x7da1]==0xbe
        assert cpu.pc==0x8000 and cpu.sp==255 and m[0x14e]==m[0xaa4c+pose]
        assert m[0x73e7]==(129 if hero==129 else 0)
        p=0xa9c0+pose
        addr=16+bank*8192+m[p]+256*(m[p+70]&31)
        if bool(m[p+70]&64)!=bool(left):
            addr+=1+image[addr]
        for i in range(0,min(image[addr],4*free),4):
            tile,attr,y,x=image[addr+i+1:addr+i+5]
            expected[16+i:20+i]=[((104 if pose>=28 else 112)+y)&255,tile|193,(attr&192)|((attr&3) or 1),(96+x)&255]
        assert m[0x200:0x300]==expected,(pose,left,free)
        cases+=1
    return cases


def check_direct(image):
    """Compare the partner output against the original records, both facings."""
    cpu=MPU()
    m=cpu.memory
    def bank(n):
        return image[16+n*8192:16+(n+1)*8192]
    m[0xa000:0xc000]=bank(119)
    cases=0
    for hero,form in ((1,0),(1,1),(1,2),(3,0),(11,0),(17,0),(49,0),(81,0)):
        data=bank(12 if hero==1 else 97 if hero>=17 else 80)
        for pose,left,free in product(range(7),(0,1),(0,2,60)):
            if hero==1:
                i=(0,1,2,3,10,5,11)[pose]+16*bool(form)
                p=0
                for _ in range(2*i+1-left):
                    p+=1+data[p]
                page=bank(127)[239+i]
            elif hero>=17:
                i=((0,1,2,1,3,5,4) if hero==17 else (0,1,2,1,4,0,4))[pose]+7*left
                p=256+data[50+i]
                page={17:196,49:216,81:220}[hero]
                assert data[p]==16
            else:
                i=(1,4,5,6,14,16,17)[pose]+25*(hero==11)
                t=0xacc+i+120*(1-left)
                p=data[t]+256*data[t+60]-0xc000
                page=data[0xbbc+i]
            m[0x768],m[0x5daa],m[0x5da2]=hero,form,left*64
            m[0x5d9d],m[0x5d9e]=96,128
            m[0x7da1]=m[0x5116]=190
            m[0x200:0x300]=[77]*256
            m[0x210:0x210+4*free:4]=[248]*free
            expected=m[0x200:0x300]
            for i in range(0,min(data[p],4*free),4):
                tile,attr,y,x=data[p+i+1:p+i+5]
                expected[16+i:20+i]=[(104+y)&255,tile|193,(attr&192)|((attr&3) or 1),(96+x)&255]
            cpu.x,cpu.pc=pose,0xa980
            cpu.stPushWord(0x7fff)
            for _ in range(1600):
                if cpu.pc==0x8000:break
                old=m[0x5116]
                cpu.step()
                if m[0x5116]!=old:m[0xc000:0xe000]=bank(m[0x5116]&127)
            assert cpu.pc==0x8000 and cpu.sp==255 and m[0x7da1]==m[0x5116]==190
            if hero>=17:assert m[0x73ee]==1
            assert m[0x14e]==page and m[0x73e7]==(0 if hero==1 else 130 if hero==17 else 128 if hero>17 else 129)
            assert m[0x200:0x300]==expected,(hero,form,pose,left,free)
            cases+=1
    return cases


def check_pogo(image):
    """Execute movement and the real retained-frame hook, including water."""
    cpu=MPU()
    m=cpu.memory
    m[0xc000:0xe000]=image[16+78*8192:16+79*8192]
    banks={n:image[16+n*8192:16+(n+1)*8192] for n in (43,120)}
    cases=0
    for water,pad,terrain,phase in product((0,1),(0,4,64,68),('air','floor','roof'),range(4)):
        m[:0x800]=[0]*0x800
        m[0x5d9c:0x5dbd]=[194,96,144]+[0]*30
        m[15],m[0x768],m[0x706],m[0xdd],m[0x13c]=8,21,water,pad,1
        m[0x5da3]=phase
        if terrain=='floor':
            m[0x386]=1
        if terrain=='roof':
            m[0x366]=1
            m[0x5d9f]=252
        for bank in (43,120):
            m[0xa000:0xc000]=banks[bank]
            cpu.pc=0xa880
            for _ in range(1024):
                if cpu.pc==0x15a:break
                cpu.step()
            assert cpu.pc==0x15a and cpu.sp==255
            if bank==43:
                assert cpu.a==248 and m[0x5da4]==int(terrain=='floor')
                velocity=m[0x5d9f]
        bounce=not water and pad==68 and terrain=='floor'
        assert m[0x5d9f]==(250 if bounce else velocity) and m[0x5da4]==0
        assert m[0x5dac]==(12 if pad&64 else 0)
        cases+=1
    return cases


def check_disc(image,hero=137):
    """A retained OAM frame still advances the disc. Test the actual wrapper."""
    cpu=MPU()
    m=cpu.memory
    assert hero in (17,137)
    threshold=9 if hero==17 else 15
    base=16+(119 if hero==17 else 120)*8192
    m[0xa000:0xc000]=image[base:base+8192]
    cases=0
    for owner,offset,age in product((16,96,220),range(-16,17),(3,threshold-1,threshold,40)):
        m[0x768],m[0x13c]=hero,1
        m[0x5d9d],m[0x5d9e]=owner,144
        m[0x5dad],m[0x5daf],m[0x5db3]=4,owner+offset,age
        m[0x5db6]=0
        cpu.pc=0xa880
        for _ in range(80):
            if cpu.pc==0x15a:break
            cpu.step()
        assert cpu.pc==0x15a and cpu.sp==255
        assert m[0x5db1]==136 and m[0x5db6]==64
        assert m[0x5db3]==age+(age<threshold)
        assert m[0x5dad]==(4 if age<threshold or offset<0 else 0 if offset<9 else 252)
        cases+=1
    return cases
