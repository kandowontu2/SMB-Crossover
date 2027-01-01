"""Share the ship selector across motion and contact on the private pair."""
from unittest.mock import patch
import coop_ship_terrain as prev
from coop_ship_terrain import fire,link,H,QA,CHR,PAGES,at,packet,assemble,read
from coop_expansion import call

PARENT=prev.CHILD
CHILD='03d22b7f1e141ae564814b1e1e4b90a44298c686f6a6aa54fd4ffef6cd394fcb'

SELECT="""
ldy $5da8
bne @star
ldy $0768
cpy #$23
jmp $b4e7
star:
sec
rts
; Both callers enter with C set by CMP/CPY #23.
match:
sbc #$1d
cmp #$02
bcc @ret
sbc #$17
cmp #$02
ret:
rts
"""

GATE="""
bne @no
pha
lda $076b
jsr $a480
pla
bcs @no
ldy $5da6
bpl @no
""" + call(0xcb,0xb7bd,False) + """
sta $5da8
sec
ror a
rts
no:
clc
rts
"""

SPEND="""
ldy $7da1
jsr @ram
lda $dfea
beq @vic
lda $dea8
beq @restoreC
dec $dea8
jmp @protected
vic:
lda $dddd
beq @restoreC
dec $dddd
protected:
lda #$07
restoreC:
sty $7da1
sty $5116
rts
"""

def worker():
    # Keep the five-byte A15F operand sequence recognized by the clone checker.
    def compact(src,start):
        for pc in (0xa15f,0xa000,0xa18e,0xa1fe,0xa598,0xa790):
            old=call(13,pc,False)
            assert src.count(old)==1,hex(pc)
            low=f'lda #${pc&255:02x}\n'
            high=f'ldy #${pc>>8:02x}\n'
            new=low+high+'jsr @actor'
            if pc==0xa15f:
                new=low+'sta $016c\n'+high+'jsr @high'
            src=src.replace(old,'\n'+new+'\n')
        src=src.replace('and #$c0\nbeq @unchanged\ncmp #$c0\nbeq @unchanged',
                        'asl a\neor $dd\nbpl @unchanged')
        # Exactly one high bit was set, so swapping them cannot give zero.
        src=src.replace('eor #$c0\njmp @inputs','eor #$c0\nbne @inputs')
        src+="""
actor:
sta $016c
high:
sty $016d
lda #$0d
jmp $015a
"""
        part=assemble(src,start)
        assert start+len(part)<=0xb7bd,hex(start+len(part))
        return assemble(src+'\n.org b7bd\n'+SPEND,start)
    with patch.object(prev,'assemble',compact):
        return prev.worker()


def compose(parent):
    assert H(parent)==PARENT
    out=bytearray(parent)
    ram=packet(parent)
    def put(pc,end,code):
        assert len(code)==end-pc,(hex(pc),len(code),end-pc)
        pos=CHR+1024*PAGES[(pc-0xa000)//1024]+pc%1024
        out[pos:pos+len(code)]=code
    put(0xa471,0xa48b,assemble(SELECT,0xa471))
    dispatch=assemble("""
ldx $076b
txa
tay
jsr $a480
bcc @ship
jmp $a7ad
ship:
""",0xb476)
    old=ram[0x148b:0x14ef]
    assert old.count(bytes.fromhex('b9e8b4'))==0
    assert old.count(bytes.fromhex('d9e8b4'))==1
    put(0xb476,0xb4e7,dispatch+old.replace(bytes.fromhex('d9e8b4'),bytes.fromhex('d9e0b4')))
    put(0xb4e7,0xb50f,assemble(GATE,0xb4e7))
    work=worker()
    assert len(work)<=567,len(work)
    start=at(75,fire.START)
    out[start:start+len(work)]=work
    return bytes(out)


def fixture(image,idx):
    if idx==0:
        return prev.fixture(image)
    data=bytearray(image)
    start=at(75,fire.START)
    pos=image.index(bytes.fromhex('a9148de2dd'),start,start+567)
    data[pos:pos+5]=bytes.fromhex('a90f8da8de')
    return bytes(data)


def encounter(image,idx,armed):
    from coop_mini_walk import observe
    from coop_ship_fraction import SHIPS
    key=f'shipguard-{idx}-{armed}'
    def track(t,h):
        a=t.index(' emu.setInput({right=(n>=50')
        b=t.index('},1,1)',a)+len('},1,1)')
        t=t[:a]+"""
 local x=r(0x5d9d)
 local y=r(0x5d9e)
 local px=r(0x75)+r(0x5c)*256
 if n<186 then
  emu.setInput({},0,0)
  emu.setInput({right=n>=70 and n<76,up=n>=31 and n<89,down=n>=116 and y<192,a=n>=40 and n<155 and n%10<4,b=n>=36 and n<39},1,1)
 else
  emu.setInput({right=px<199},0,0)
  emu.setInput({right=x<194,up=y>186},1,1)
 end
 qm.motion=qm.motion or {}
 local function ship(off) return emu.read(13*8192+off,emu.memType.nesWorkRam) end
 if n%30==0 or r(0x5da8)>0 or n>388 then
  table.insert(qm.motion,{n,px,x,y,r(0x5daa),r(0x5da8),ship(0x1ddd),r(0x5ddd),r(0x10),r(0x17),r(0x1f),ship(0x1ea8),r(0x5ea8),ship(0x1fea)})
 end
""" + t[b:]
        if idx==0:
            live='emu.read(13*8192+0x1d83,emu.memType.nesWorkRam)~=0'
            t=t.replace('r(0x5dad)~=0 and r(0x5dac)~=0',live).replace('r(0x6dac)~=0 and r(0x6dad)~=0',live)
        return t.replace('#qm.stage_Main_costs>=186','#qm.stage_Main_costs>=413').replace(
            'if r(0x13c)==0 then\n   local count=0','if r(0x13c)==0 and r(0x5d9e)<224 then\n   local count=0')
    observe(fixture(image,idx) if armed else image,SHIPS[idx],key,mirror=False,transform=track)
    rows=read(key)['checks']['motion']
    print(rows[-19:-14],flush=True)


def pairs(image):
    import coop_mini_walk as mini
    import coop_ship_fraction as flight
    native=mini.observe
    get=flight.read
    def separate(rom,name,key,**kw):
        return native(rom,name,key.replace('shipmotion-terrain','shipmotion-guard'),**kw)
    def retrieve(key):
        return get(key.replace('shipmotion-terrain','shipmotion-guard'))
    with patch.object(mini,'observe',separate),patch.object(flight,'read',retrieve):
        prev.pairs(image)


def cpu_checks(image):
    from py65.devices.mpu6502 import MPU
    cpu=MPU()
    m=cpu.memory
    banks={12:packet(image)}
    for b in (43,75,77):
        banks[b+128]=image[at(b,0xa000):at(b,0xa000)+8192]
    def run(pc,bank,x=2,a=13):
        cpu.pc, cpu.a, cpu.x, cpu.sp=pc,a,x,0xfd
        cpu.p=32
        m[0x1fe:0x200]=[0xfe,0x7f]
        m[0xa000:0xa000+len(banks[bank])]=banks[bank]
        stack=[]
        for _ in range(150):
            if cpu.pc in (0x7fff,0x9af5,0xab15,0xb48b-8,0xa7ad):break
            if cpu.pc==0x15a:
                stack.append(bank)
                bank=cpu.a
                m[0xa000:0xa000+len(banks[bank])]=banks[bank]
                cpu.stPushWord(0x7ffd)
                cpu.pc=m[0x16c]+256*m[0x16d]
                cpu.a=m[0x16a]
            elif cpu.pc==0x7ffe:
                bank=stack.pop()
                m[0xa000:0xa000+len(banks[bank])]=banks[bank]
                cpu.FlagsNZ(cpu.a)
                cpu.pc=cpu.stPopWord()+1
            else:
                cpu.step()
        else:raise AssertionError(hex(cpu.pc))
        assert not stack and m[0x5116]==m[0x7da1]==206
        return cpu.pc
    ids=(53,29,52,30)
    m[0x5116]=m[0x7da1]=206
    m[0x5da6]=165
    m[0x768]=35
    m[0x5da8]=0
    for pick in range(256):
        m[0x76b]=pick
        assert run(0xb400,12,a=35)==(0xb483 if pick in ids else 0xa7ad),pick
        if pick not in ids:
            assert run(0xab10,171)==0xab15 and cpu.a==13
    count=0
    for idx,pick in enumerate(ids):
        m[0x76b]=pick
        m[0xdfea]=idx
        primary,other=(0x5ea8,0x5ddd) if idx else (0x5ddd,0x5ea8)
        for charges in range(16):
            for enemy in range(22):
                m[0x19]=enemy
                m[0x5d0d]=m[0x5da8]=0
                m[primary]=charges
                expected=run(0xb8d3 if idx else 0xa5a0,205)
                left=m[primary]
                m[primary]=61
                m[other]=62
                m[primary+32768]=charges
                m[other+32768]=63
                actual=run(0xab10,171)
                assert cpu.x==2 and (actual==0x9af5)==(expected==0x9af5)
                assert m[0x5da8]==max(0,m[0x5d0d]-1) and m[primary+32768]==left
                assert (m[primary],m[other],m[other+32768])==(61,62,63)
                assert (actual==0xab15)==(charges==0)
                count+=1
    return count


def build():
    result=compose(prev.build())
    assert H(result)==CHILD
    return result


def qualify(parent):
    from coop_edn8_pair import PIN
    from coop_ship_fraction import SHIPS
    image=compose(parent)
    assert H(image)==CHILD
    proof=dict(candidate_SHA256=CHILD,parent_SHA256=PARENT,private_only=True,mapper_SHA256=PIN,
               contact=cpu_checks(image),aliases=link.alias_checks(image),scratch=fire.scratch_tests(image),
               terrain=prev.decisions(image,0xb4b0),ships={},
               scope='First Goomba body contact. CPU comparison models bank calls, excludes Big Bell. Mesen uses stock and armed test images. Parodius fixtures seed PnAux directly. Vic fixture seeds a meter selection. No natural shield acquisition or projectile claim.')
    for idx,name in enumerate(SHIPS):
        pair=read('shipmotion-guard'+str(idx))
        assert pair['candidate_SHA256']==CHILD and pair['name']==name
        motion=pair['checks']['motion']
        assert len(motion)==78 and any(r[-1] or r[-2] for r in motion)
        assert all(r[1]==r[2] and r[5]-r[3]==16 and r[6]-r[4]==40 for r in motion)
        if idx:
            assert all(r[10:12]==r[12:14] for r in motion)
        def trace(armed):
            item=read(f'shipguard-{idx}-{armed}')
            expected=H(fixture(image,idx)) if armed else CHILD
            assert item['candidate_SHA256']==expected and item['name']==name
            rows={r[0]:r for r in item['checks']['motion']}
            assert all(r[7]==r[12]==0 and r[13]==idx for r in rows.values())
            return rows
        a,b=trace(1),trace(0)
        slot=11 if idx else 6
        charges=15 if idx else 5
        n=next(n for n,r in a.items() if r[5])
        assert a[n-1][1:6]==b[n-1][1:6] and a[n-1][slot]==charges
        assert b[n][3:6]==[224,0,64] and b[n+1][3]==255 and not b[n][10]
        assert all(a[n+k][slot]==charges-1 and a[n+k][10]&32 and a[n+k][5]==7-k for k in range(8))
        proof['ships'][name]=dict(update=n,charges_after=a[n][slot],motion_pairs=len(motion),
                                  armed_fixture_SHA256=H(fixture(image,idx)))
    return image,proof


def install():
    from coop_expanded_gate import TARGET
    from pathlib import Path
    import json
    import coop_ship_fraction as fraction
    import coop_ship_clone as clone
    parent=TARGET.read_bytes()
    image,report=qualify(parent)
    report['loader']=clone.mount(fraction.build(),image)[2]
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==report['mapper_SHA256']
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert TARGET.read_bytes()==parent
    TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    (QA/'coop-shipguard-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(H(image),report['ships'])
