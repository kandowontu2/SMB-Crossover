"""Pit and GB Pit can aim upward independently on the second controller."""
from itertools import product
from py65.devices.mpu6502 import MPU
import coop_partner_up as prev
from coop_partner_up import read,QA,assemble,at,H


def directions(parent,image):
    """Exercise the real terrain-free spawn and tick, including X page carry."""
    count=0
    for variant,face,air,tier,pad,free in product((0,1),(0,64),(0,253),range(3),range(16),range(3)):
        for data in (parent,image):
            cpu=MPU(memory=bytearray(65536))
            m=cpu.memory
            p=at(110,0xa000)
            m[0xa000:0xc000]=data[p:p+8192]
            m[0x768],m[0x76b],m[0x5daa]=9,variant,tier
            m[0x5da2],m[0x5d9f],m[0xdd]=face,air,64|pad
            m[0x5d9d],m[0x5d9e]=100,144
            m[0x5db7]=254
            for k in range(free,2):
                m[0x5dac+k],m[0x5dae+k],m[0x5db0+k]=4,50+k,100
            for tick in range(3):
                m[0x200:0x300]=bytes((248,0,0,0))*64
                m[0x71f]=(254+tick)&255
                m[0x71d]=int(tick==2)
                cpu.pc,cpu.sp=0xa880,244
                cpu.stPushWord(0x7fff)
                for _ in range(1200):
                    if cpu.pc==0x8000:break
                    cpu.step()
                assert cpu.pc==0x8000 and cpu.sp==244,(hex(cpu.pc),cpu.sp)
                assert (m[0x768],m[0x76b],m[0x5daa])==(9,variant,tier)
                for k in range(2):
                    if k>=free:
                        assert (m[0x5dae+k],m[0x5db0+k])==(50+k+4*(tick+1)-tick,100)
                    elif k==free-1:
                        up=data is image and pad&8
                        dx,dy=(0,-4) if up else (-4 if face else 4,0)
                        assert (m[0x5dae+k],m[0x5db0+k])==(104+dx*(tick+1)-tick,136+dy*(tick+1))
                    else:
                        assert not m[0x5dac+k]
                m[0xdd]=64|(pad^15)
                m[0x5da2]^=64
        count+=1
    return count

def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    p=at(110,0xaa06)
    # Subtract the status area before checking the thirteen valid rows.
    # X+4 never carries (active shot X < F8), and the low four bits
    # of the row are clear. The page selection still uses the scroll carry.
    tile=parent[p:p+60]
    assert tile[:19]==bytes.fromhex('c9209035c9f0b03129f069e08509bdae5d6903')
    assert tile[35:38]==bytes.fromhex('186509')
    short=bytes.fromhex('38e920c9d0b02e29f08509bdae5d6904')+tile[19:35]+bytes.fromhex('0509')+tile[38:]
    assert len(short)==56
    # Hit and bump contain only local relative branches and external JSRs.
    # Move both as one unit. The P1 E-window entry at EB68 stays literal.
    start=at(110,0xab61)
    out[p:start]=short+parent[p+60:start]+bytes.fromhex('c009f040')
    assert out[start:start+7]==bytes.fromhex('c0839062b01dea')
    assert out[start+35:start+39]==bytes.fromhex('c087f019')
    for old in (0xaa42,0xaac1,0xab61):
        call=bytes([32,old&255,old>>8])
        assert parent.count(call)==1
        pos=parent.index(call)
        assert at(110,0xa880)<=pos<p
        out[pos+1:pos+3]=(old-4).to_bytes(2,'little')
    assert len(out)==len(parent)
    return bytes(out)

CHILD='186ee10c7d63b515537b41e5af346c63b36b0a1e18c41d5c9b0b0fb580d6655c'


def tile_cases(parent,image):
    count=0
    for data in (parent,image):
        cpu=MPU(memory=bytearray(65536))
        m=cpu.memory
        p=at(110,0xa000)
        m[0xa000:0xc000]=data[p:p+8192]
        for y,x,page,scroll in product(range(256),(0,11,12,127,247),(0,1),(0,1,122,252,255)):
            cpu.pc,cpu.sp,cpu.p,cpu.a=0xaa06,244,32,y
            cpu.x=page
            m[0x5dae+page],m[0x71d],m[0x71f]=x,page,scroll
            world=x+4+scroll+page*256
            index=((y&240)-32)+(world%256)//16
            pos=0x300+208*((world>>8)&1)+index
            valid=32<=y<240
            if valid:m[pos]=0x51
            cpu.stPushWord(0x7fff)
            for _ in range(48):
                if cpu.pc==0x8000:break
                cpu.step()
            assert cpu.pc==0x8000 and cpu.sp==244 and cpu.x==page
            assert bool(cpu.p&2)!=valid
            if valid:
                assert cpu.y==index and m[9]==(y&240)-32
                m[pos]=0
            count+=1
    return count//2


def build():
    return compose(prev.build())


def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('cannon-gate')['candidate_SHA256']
    count=prev.aim.spawn_checks(parent,image,new_beams={9})
    assert count>6000
    samples={name:prev.validate(name,9,CHILD) for name in ('pit','gbpit')}
    for pose in ('standing','duck'):
        row=read('rygar-arrows-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-cannon-'+pose)['trace']
    stage=read('arrows-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        private_only=True,spawn_cases=count,samples=samples,
        direction_cases=directions(parent,image),terrain_cases=tile_cases(parent,image),
        scope='P2 Pit and GB Pit with P1 Mario. Upward fire followed by horizontal fire, ground and air. Shared ring artwork. No hardware test.')
    (QA/'coop-arrows-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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
