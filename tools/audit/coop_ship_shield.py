"""Use the partner Vic's live shield charges for enemy contact."""
import coop_ship_fire as prev
from coop_ship_fire import QA, H, at, assemble, read
from coop_expansion import PAGES, CHR
from coop_ship_fraction import packet



def compare(image):
    """Compare the contact decision to P1's live A77 handler, stopping at defeat."""
    from py65.devices.mpu6502 import MPU
    cpu=MPU()
    m=cpu.memory
    ram=packet(image)
    def page(b):
        return image[at(b,0xa000):at(b,0xa000)+8192]
    partner=page(43)
    lead=page(77)
    def hit(p2,charges,enemy):
        cpu.pc=0xab10 if p2 else 0xa5a0
        cpu.a=13
        cpu.sp=0xfd
        cpu.x=2
        m[0xa000:0xc000]=partner if p2 else lead
        m[0x5da8]=0
        m[0x5d0d]=0
        m[0x5ddd]=charges if not p2 else 71
        m[0xdddd]=charges if p2 else 72
        m[0x19]=enemy
        m[0x768]=35
        m[0x76b]=53
        m[0x7da1]=m[0x5116]=206
        m[0x1fe:0x200]=[0xfe,0x7f]
        for _ in range(100):
            if cpu.pc in (0x7fff,0x9af5,0xab15):break
            if cpu.pc==0x15a:
                assert cpu.a==12
                m[0xa000:0xa000+len(ram)]=ram
                cpu.stPushWord(0x7ffd)
                cpu.pc=m[0x16c]+256*m[0x16d]
                cpu.a=m[0x16a]
            elif cpu.pc==0x7ffe:
                m[0xa000:0xc000]=partner
                cpu.FlagsNZ(cpu.a)
                cpu.pc=cpu.stPopWord()+1
            else:
                cpu.step()
        else:raise AssertionError(hex(cpu.pc))
        assert m[0x7da1]==m[0x5116]==206 and cpu.x==2
        if p2:
            assert m[0x5ddd]==71
            return m[0xdddd],m[0x5da8],cpu.pc==0x9af5
        assert m[0xdddd]==72
        return m[0x5ddd],max(0,m[0x5d0d]-1),cpu.pc==0x9af5
    for charge in range(9):
        for enemy in range(22):
            a=hit(False,charge,enemy)
            b=hit(True,charge,enemy)
            assert a==b,(charge,enemy,a,b)
    return 198
PARENT=prev.CHILD
CHILD='ac6eca6b6691fc3d03e68fddcd3a02f033f8848578f78153a9167d181c610e3c'

# Both calls return through the original FarCall. On star contact A is
# the nonnegative overlap. Only a shield hit sets bit 7 and carry together.
ENTRY="""
lda #$4c
bne @call
contact:
sta $016a
lda #$71
call:
sta $016c
lda #$a4
sta $016d
lda #$0c
jmp $015a
hit:
bpl @kill
lda $17,x
cmp #$15
bcs $acc6
cmp #$0c
beq $acc6
kill:
jmp $9af5
"""
CHECK="""
ldy $5da8
bne @star
ldy $0768
cpy #$23
bne @no
ldy $076b
cpy #$35
bne @no
jmp $b4ee
no:
clc
rts
star:
sec
rts
"""
# CPY #35 supplied C=1. ROR turns 7 into a shield hit and 0 into
# an unprotected side hit. Seven subsequent updates skip contact.
SPEND="""
ldy $7da1
lda #$0d
sta $7da1
sta $5116
lda $dddd
beq @back
dec $dddd
lda #$07
sta $5da8
back:
sty $7da1
sty $5116
ror a
rts
"""

def compose(parent):
    assert H(parent)==PARENT
    image=bytearray(parent)
    ram=packet(parent)
    assert bytes.fromhex('204ca4') not in ram
    def write(bank,pc,end,b):
        assert len(b)<=end-pc,(hex(pc),len(b),end-pc)
        off=at(bank,pc) if bank else CHR+1024*PAGES[(pc-0xa000)//1024]+pc%1024
        image[off:off+end-pc]=b.ljust(end-pc,b'\xea')
    sword=parent[at(43,0xacdd):at(43,0xad02)]
    write(None,0xa44c,0xa48b,sword+assemble(CHECK,0xa471))
    write(43,0xacdd,0xad02,assemble(ENTRY,0xacdd))
    write(43,0xab10,0xab15,bytes.fromhex('20e1acb042'))
    write(43,0xab57,0xab5a,bytes.fromhex('4cf3ac'))
    # Vic's native weapon engine overwrites the legacy trigger in PREP.
    # Keep the Parodius repeat interval. The mount returns either 0 or A5.
    pre=ram[0x148b:0x1494]+assemble("""
lda $dd
and #$c0
bpl @reset
dec $5da3
bpl @wait
ldx #$3f
bit $5da0
bmi @reset
dex
reset:
stx $5da3
.hex 2c
wait:
and #$40
sta $5db6
""",0xb494)
    gate=pre+ram[0x14b6:0x14c5]+assemble("""
lda $5da6
bpl @done
lda $7ffb
lsr a
bcs @done
lda $5da8
bne @done
lda #$07
sta $05
lda $5d9e
adc #$08
jsr $c7fb
beq @done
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
""",0xb4bf)
    write(None,0xb48b,0xb4ee,gate)
    write(None,0xb4ee,0xb50f,assemble(SPEND,0xb4ee))
    return bytes(image)


def observe(image,gear):
    import coop_mini_walk as mini
    from coop_ship_fraction import SHIPS
    candidate=bytearray(image)
    if gear:
        start=at(75,prev.START)
        work=prev.worker(6)
        candidate[start:start+len(work)]=work
    def track(t,h):
        if not gear:
            t=t.replace('if r(0x13c)==0 then\n   local count=0',
                        'if r(0x13c)==0 and update<396 then\n   local count=0')
        a=t.index(' emu.setInput({right=(n>=50')
        b=t.index('},1,1)',a)+len('},1,1)')
        return (t[:a]+"""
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
 if n%10==0 or r(0x5da8)>0 then
  table.insert(qm.motion,{n,px,x,y,r(0x5daa),r(0x5da8),ship(0x1ddd),r(0x5ddd),r(0x10),r(0x17),r(0x1f),r(0x76),r(0xbe),r(0x768),r(0x76b)})
 end
""" + t[b:]).replace('#qm.stage_Main_costs>=186','#qm.stage_Main_costs>=413').replace(
            'r(0x5dad)~=0 and r(0x5dac)~=0',
            'emu.read(13*8192+0x1d83,emu.memType.nesWorkRam)~=0 or emu.read(13*8192+0x1d86,emu.memType.nesWorkRam)~=0').replace(
            'if r(0x6dac)~=0 and r(0x6dad)~=0 then',
            'if emu.read(13*8192+0x1d83,emu.memType.nesWorkRam)~=0 then')
    key='vic-contact'+str(gear)
    mini.observe(bytes(candidate),SHIPS[0],key,mirror=False,transform=track)
    rows=read(key)['checks']['motion']
    print(rows[::max(1,len(rows)//8)],flush=True)


def regression(parent,image):
    from py65.devices.mpu6502 import MPU
    cpu=MPU()
    m=cpu.memory
    ram=packet(image)
    old=parent[at(43,0xa000):at(43,0xa000)+8192]
    new=image[at(43,0xa000):at(43,0xa000)+8192]
    assert ram[0x44c:0x471]==old[0xcdd:0xd02]
    def trial(page,entry,mode,timer,button,overlap):
        m[0xa000:0xc000]=page
        m[0x768],m[0x76b]=mode
        m[0x5da8]=timer
        m[0x5dac]=timer
        m[0x5dad]=99
        m[0x5db6]=button&64
        m[0xdd]=button>>1
        m[0x19]=12
        m[9]=2
        cpu.pc=entry
        cpu.x=2
        cpu.a=overlap
        cpu.sp=0xfd
        m[0x1fe:0x200]=[0xfe,0x7f]
        for _ in range(80):
            if cpu.pc in (0x7fff,0xab15,0x9af5):
                return cpu.pc,cpu.a if cpu.pc==0xab15 else 0,m[0x5dac],m[0x5dad],m[0x5db6]
            if cpu.pc==0x15a:
                assert cpu.a==12
                m[0xa000:0xa000+len(ram)]=ram
                cpu.stPushWord(0x7ffd)
                cpu.pc=m[0x16c]+256*m[0x16d]
                cpu.a=m[0x16a]
            elif cpu.pc==0x7ffe:
                m[0xa000:0xc000]=page
                cpu.FlagsNZ(cpu.a)
                cpu.pc=cpu.stPopWord()+1
            else:cpu.step()
        raise AssertionError(hex(cpu.pc))
    n=0
    for t in range(256):
        for b in (0,64,128,192):
            args=(0xacdd,(5,0),t,b,0)
            assert trial(old,*args)==trial(new,*args)
            n+=1
    for mode in ((0,53),(5,1),(35,29),(35,30),(35,52),(35,54)):
        for t in (0,241,255):
            for overlap in range(46):
                args=(0xab10,mode,t,0,overlap)
                assert trial(old,*args)==trial(new,*args)
                n+=1
    return n


def build():
    image=compose(prev.build())
    assert H(image)==CHILD
    return image


def install():
    import json
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    parent=TARGET.read_bytes()
    image=compose(parent)
    assert H(image)==CHILD
    fixture=bytearray(image)
    work=prev.worker(6)
    off=at(75,prev.START)
    fixture[off:off+len(work)]=work
    def trace(gear,candidate):
        result=read('vic-contact'+str(gear))
        assert result['candidate_SHA256']==H(candidate)
        rows=result['checks']['motion']
        assert all(r[7]==0 for r in rows)
        return {r[0]:r for r in rows}
    protected=trace(6,fixture)
    stock=trace(0,image)
    assert protected[390][1:6]==stock[390][1:6]
    assert protected[390][6]==5 and protected[390][8:11]==[1,6,0]
    assert [protected[n][5] for n in range(396,403)]==list(range(7,0,-1))
    assert protected[396][10]&32 and protected[410][6]==4 and protected[410][2]<255
    assert stock[396][5]==64 and stock[397][2:4]==[255,255] and stock[397][10]==0
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=PARENT,
        fixture_SHA256=H(fixture),mapper_SHA256=PIN,paired_contact_cases=compare(image),
        sword_and_contact_regressions=regression(parent,image),
        scope='Mesen Mario + Vic, first Goomba at update 396. Fixture selects shield, B buys five charges, hit leaves four. Stock unshielded P2 dies. CPU compares enemy decisions with P1 and models FarCall.',
        remaining=['Terrain and projectile damage','Meter and drops','Other ships','Full level and hardware'])
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert TARGET.read_bytes()==parent
    TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    (QA/'coop-vic-shield-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
