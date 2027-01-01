"""Match P1 ship crashes and exempt room triggers from solid terrain."""
from unittest.mock import patch
import coop_ship_shield as prev
import coop_ship_link as link
import coop_ship_fire as fire
from coop_ship_shield import QA, H, read, packet, CHR, PAGES, at, assemble


PARENT=prev.CHILD
CHILD='d51e4deeda8521f3f6bbb42bf18f362de73592fed77c68ac7914c22c18a0234e'


def worker():
    # Move the failure marker and vertical reset into the native ship prelude.
    # X is FF at the exit of the scratch push loop.
    def extend(src,start):
        assert start==0xb5ad
        old='bpl @save\nldx #$00'
        assert src.count(old)==1
        return assemble(src.replace(old,'''bpl @save
stx $5dab
inx
stx $5d9f
''').replace('cpx #$08\nbne @restore\nsec', '''cpx #$08
bne @restore
lda #$07
sta $05
sec'''),start)
    with patch.object(link,'assemble',extend):
        return fire.worker()


def compose(parent):
    assert H(parent)==PARENT
    ram=packet(parent)
    image=bytearray(parent)
    work=worker()
    start=at(75,0xb5ad)
    assert len(work)<=567
    image[start:start+len(work)]=work
    # P1 A77:A179..A1BA treats the pole, axe and side entrances
    # separately. Its solid path jumps to KillPlayer even with a shield.
    # The shared survivor routine handles transitions when P1 is out.
    code=bytes.fromhex('a200')+ram[0x1494:0x14bf]+assemble("""
lda $5da6
bpl @done
lda $7ffb
lsr a
bcs @done
lda $5d9e
adc #$08
jsr $c7fb
beq @done
ldy #$06
trigger:
cmp $b4e8,y
beq @done
dey
bpl @trigger
tay
lda $ef36,y
lsr a
bcc @done
lda #$ff
sta $5daa
sta $5dab
done:
sec
rts
.hex 2425c56c1f1c6b
""",0xb4b8)
    assert len(code)==0xb4ef-0xb48b,len(code)
    pos=CHR+1024*PAGES[5]+0x8b
    image[pos:pos+len(code)+32]=code+assemble(prev.SPEND,0xb4ef)
    jump=CHR+1024*PAGES[1]+0x84
    assert image[jump:jump+3]==bytes.fromhex('4ceeb4')
    image[jump+1]=0xef
    return bytes(image)


def fixture(image):
    # Only a test image starts with the meter cursor set. Keep the full
    # Vic weapon initialization. Replace the Parodius DC00/DE1C stores
    # with the Vic meter seed at mount.
    out=bytearray(image)
    p=out.index(bytes.fromhex('8d00dc8d1cde'),at(75,0xb5ad),at(75,0xb7e4))
    out[p:p+6]=bytes.fromhex('a9068dda ddea')
    return bytes(out)


def observe(image,armed):
    from coop_mini_walk import observe as native
    from coop_ship_fraction import SHIPS
    def track(t,h):
        a=t.index(' emu.setInput({right=(n>=50')
        b=t.index('},1,1)',a)+len('},1,1)')
        t=t[:a]+"""
 local cam=r(0x71d)*256+r(0x71f)
 local x=cam+r(0x5d9d)
 local px=r(0x75)+r(0x5c)*256
 local y=r(0x5d9e)
 if n<186 then
  emu.setInput({},0,0)
  emu.setInput({right=n>=70 and n<76,up=n>=31 and n<89,down=n>=116 and y<192,a=n>=40 and n<155 and n%10<4,b=n>=36 and n<39},1,1)
 else
  emu.setInput({right=px<351},0,0)
  emu.setInput({right=x<492,up=y>180,a=n<420 and n%10<4},1,1)
 end
 local function ship(off) return emu.read(13*8192+off,emu.memType.nesWorkRam) end
 qm.motion=qm.motion or {}
 if n%30==0 or x>=434 or r(0x5da8)>0 then
  table.insert(qm.motion,{n,px,cam,x,y,r(0x5da8),ship(0x1ddd),r(0x5ddd),r(0x10),r(0x17),r(0x1f),r(0x76),r(0xbe),r(0x75b)})
 end
""" + t[b:]
        return t.replace('#qm.stage_Main_costs>=186','#qm.stage_Main_costs>=660').replace(
            'if r(0x13c)==0 then\n   local count=0','if r(0x13c)==0 and r(0x5d9e)<224 then\n   local count=0').replace(
            'r(0x5dad)~=0 and r(0x5dac)~=0',
            'emu.read(13*8192+0x1d83,emu.memType.nesWorkRam)~=0 or emu.read(13*8192+0x1d86,emu.memType.nesWorkRam)~=0').replace(
            'if r(0x6dac)~=0 and r(0x6dad)~=0 then',
            'if emu.read(13*8192+0x1d83,emu.memType.nesWorkRam)~=0 then')
    key='vic-pipe'+str(armed)
    native(fixture(image) if armed else image,SHIPS[0],key,mirror=False,transform=track)
    rows=read(key)['checks']['motion']
    print(rows[::max(1,len(rows)//10)],rows[-1],flush=True)


def decisions(image,entry=0xb4b8):
    """Run the P1 solid/trigger branches and P2 terrain probe with real metatiles."""
    from py65.devices.mpu6502 import MPU
    p=MPU()
    q=MPU()
    for cpu in (p,q):
        for b,addr in [(127,0xe000),(78,0xc000),(77,0xa000)]:
            pos=at(b,addr)
            cpu.memory[addr:addr+8192]=image[pos:pos+8192]
    ram=packet(image)
    m=q.memory
    m[0xa000:0xa000+len(ram)]=ram
    m[0x5da6]=165
    m[0x5d9d]=0
    m[0x5d9e]=24
    m[5]=7
    m[0xdddd]=4
    m[0x5ddd]=2
    cases=0
    for cheat in (0,1):
        p.memory[0x7ffb]=m[0x7ffb]=cheat
        for tile in range(256):
            p.pc=0xa179
            p.a=tile
            p.sp=0xfd
            p.memory[0x1fe:0x200]=[0xfe,0x7f]
            for _ in range(60):
                if p.pc in (0x7fff,0x97d6,0x9e47,0x9d43,0x9d2b,0x9cee):break
                p.step()
            else:raise AssertionError((tile,hex(p.pc)))
            fatal=p.pc==0x97d6
            m[0x300]=tile
            for timer in (0,1,7,241):
                m[0x5da8]=timer
                m[0x5daa]=m[0x5dab]=0
                q.pc=entry
                q.sp=0xfd
                m[0x1fe:0x200]=[0xfe,0x7f]
                for _ in range(130):
                    if q.pc==0x7fff:break
                    q.step()
                else:raise AssertionError((tile,hex(q.pc)))
                assert m[0x5daa]==m[0x5dab]==255* fatal,(tile,timer,cheat,m[0x5daa],fatal)
                assert m[0x5da8]==timer and m[0xdddd]==4 and m[0x5ddd]==2
                cases+=1
    return cases


def build():
    image=compose(prev.build())
    assert H(image)==CHILD
    return image


def qualify(parent):
    image=compose(parent)
    assert H(image)==CHILD
    from coop_edn8_pair import PIN
    # Restore the original A43 contact and sword entries in memory for the
    # legacy regression comparison. Neither the running ROM nor A12 changes.
    old=bytearray(parent)
    old[at(43,0xacdd):at(43,0xad02)]=packet(parent)[0x44c:0x471]
    old[at(43,0xab10):at(43,0xab15)]=bytes.fromhex('aca85dd042')
    old[at(43,0xab57):at(43,0xab5a)]=bytes.fromhex('4cf59a')
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=PARENT,
               mapper_SHA256=PIN,terrain_decisions=decisions(image),
               contact=prev.compare(image),regression=prev.regression(old,image),
               aliases=link.alias_checks(image),scratch=fire.scratch_tests(image),
               scope='P1 A179 vs P2 terrain with Down released, cheat on/off, all metatiles, timers 0/1/7/241. No transition claim. Mesen Mario plus Vic flies into the first pipe. Armed fixture seeds a meter selection.',
               runs={})
    for gear in (0,1):
        report=read('vic-pipe'+str(gear))
        assert report['candidate_SHA256']==H(fixture(image) if gear else image)
        rows={r[0]:r for r in report['checks']['motion']}
        assert rows[555][3:8]==[439,180,0,5*gear,0]
        assert rows[556][3:8]==[440,224,0,5*gear,0]
        assert rows[557][4:6]==[255,88]
        assert all(r[7]==0 and r[13]==0 for r in rows.values())
        proof['runs'][str(gear)]=dict(hash=report['candidate_SHA256'],collision=556,charges=5*gear)
    proof['paired_motion']={}
    for idx in range(4):
        record=read('shipmotion-terrain'+str(idx))
        assert record['candidate_SHA256']==CHILD
        motion=record['checks']['motion']
        assert len(motion)==78 and any(r[-1] or r[-2] for r in motion)
        assert all(r[1]==r[2] and r[5]-r[3]==16 and r[6]-r[4]==40 for r in motion)
        if idx:
            assert all(r[10:12]==r[12:14] for r in motion)
        proof['paired_motion'][record['name']]=len(motion)
    return image,proof


def install():
    from pathlib import Path
    from coop_expanded_gate import TARGET
    import json
    parent=TARGET.read_bytes()
    image,report=qualify(parent)
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==report['mapper_SHA256']
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert TARGET.read_bytes()==parent
    TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    (QA/'coop-vic-terrain-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


def pairs(image):
    import coop_mini_walk as mini
    import coop_ship_fraction as flight
    native=mini.observe
    get=flight.read
    def separate(rom,name,key,**kw):
        return native(rom,name,key.replace('shipmotion-link','shipmotion-terrain'),**kw)
    def retrieve(key):
        return get(key.replace('shipmotion-link','shipmotion-terrain'))
    with patch.object(mini,'observe',separate),patch.object(flight,'read',retrieve):
        for index in (1,2,3):
            link.matching(image,index)
        fire.observe(image)
