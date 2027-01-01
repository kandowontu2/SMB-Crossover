"""Small in-memory CPU vectors for coop_lives_pair; no ROM/emulator output."""
from py65.devices.mpu6502 import MPU
from coop_pose_checks import Bus as BaseBus
from coop_expansion import CHR,PAGES
from coop_multibody import registry
from coop_full_selector import PARTNERS
import coop_lives_pair as C

class Bus(BaseBus):
    def __init__(self,image):
        self.packet=bytearray(b''.join(image[CHR+p*1024:CHR+(p+1)*1024]
            for p in (*PAGES,212,934)))
        super().__init__(image,111,206)

    def map(self,index,tag):
        if tag!=12:return super().map(index,tag)
        assert index==1
        list.__setitem__(self,slice(0xa000,0xc000),self.packet)
        self.maps[index]=tag
        list.__setitem__(self,0x5114+index,tag)

    def __setitem__(self,address,value):
        if isinstance(address,int) and 0xa000<=address<0xc000 and self.maps[1]==12:
            self.packet[address-0xa000]=value
            return list.__setitem__(self,address,value)
        return super().__setitem__(address,value)

def vector(image,name,*,cooperative=True,task=6,count=2,seed=0,portrait=False):
    m=Bus(image);cpu=m.cpu=MPU(memory=m,pc=C.PROXY)
    names=registry(True)
    m[0x768]=PARTNERS.get(name,35)
    m[0x76b]=names.index(name) if name in names else int(name=='GB PIT')
    m[0x767]=194 if cooperative else 0
    m[0x73f],m[0x766],m[0x75f]=task,count,(count+11)&255
    m[0xdd],m[0x13c],m[0x774]=0xc5,3,0
    m[0x6002],m[0x730a]=0,0
    m[0x200:0x300]=bytes((248,0,0,0))*64
    m[0x200:0x220]=bytes((104,0,0,96))*8
    m[3:13]=bytes(0x61+i+seed for i in range(10))
    m[0x5d9c:0x5dbd]=bytes(33) if not seed else bytes((i*17+seed)&255 for i in range(33))
    before=bytes(m[0x5d9c:0x5dbd]);pads=(m[0xdd],m[0x13c],m[0x774])
    initial_oam=bytes(m[0x200:0x300])
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=0,39,53,0x61,0xdf
    cpu.stPushWord(0x5aff);native=0;low=cpu.sp
    for steps in range(24000):
        if cpu.pc==0x5b00:break
        if cpu.pc==0xa2d8 and m.maps[1]==194:
            # The existing ready publisher is separately qualified. Model
            # only its typed continuation here; all co-op render/FarCalls
            # and all P2 readers execute their real current instructions.
            m[0x73f]+=1;m[0x775]=int(m[0x73f]==7)
            cpu.a=0;cpu.p=(cpu.p&~0x82)|0x12
            cpu.pc=(cpu.stPopWord()+1)&65535;native+=1
        else:
            assert m[cpu.pc],('BRK',name,hex(cpu.pc),m.maps)
            cpu.step()
        low=min(low,cpu.sp)
    else:raise AssertionError(('source bound',name,hex(cpu.pc),m.maps))
    assert cpu.sp==0xdf and native==1 and m.maps==[254,239,206,255]
    assert bytes(m[0x5d9c:0x5dbd])==before,(name,'P2 context')
    assert (m[0xdd],m[0x13c],m[0x774])==pads,(name,'controls')
    assert (cpu.a,cpu.x,cpu.y)==(0,39,53),(name,'AXY',cpu.a,cpu.x,cpu.y)
    assert cpu.p==0x73,(name,'flags',cpu.p)
    active=cooperative and task==6
    if active:
        centered=m[0x4b4]==0xc5
        assert bytes(m[0x200:0x220])==(bytes((104,0,0,24))*8 if centered else initial_oam[:32])
        assert any(m[p]<240 for p in range(0x220,0x300,4)),('No P2 body',name)
        value=(count+1)&255
        assert m[0x4d3]==(value if value<10 else value-10)
        assert m[0x4d2]==(0x24 if value<10 else 0x9f)
        assert bytes(m[0x4cd:0x4d2])==bytes.fromhex('21d9042924')
        assert m[0x4d4]==0 and m[0x4ae]==37
    else:
        assert bytes(m[0x200:0x300])==initial_oam
        assert not m[0x4ae]
    oam=[(m[p+3],m[p]) for p in range(0x220,0x300,4) if m[p]<240]
    if active and centered:
        assert all(x>=160 or y>=87 or y<64 for x,y in oam), name
        assert all(x<=192 or y>=119 or y<96 for x,y in oam), name
    if portrait:
        # Raw CHR shadows only. The hardware publisher can translate them.
        return [(m[p+3],m[p],m[0x147+s]+256*(m[0x73e0+s]&3),t&62,m[p+2])
                for p in range(0x220,0x300,4) if m[p]<240
                for t in (m[p+1],) for s in ((t>>6)+4*(t&1),)]
    return dict(steps=steps,stack_bytes=0xdf-low,pieces=len(oam),oam=oam)

def check_twins():
    """Compare the rendered bands and mapped tiles, not the page shadows."""
    from coop_expanded_gate import read
    import coop_mini_height as mini
    import coop_giant_native_sweep as giant
    for key,digest in [('rygar-twinpage',mini.CHILD),('identity-new-twin',giant.CHILD)]:
        rec=read(key)
        assert rec['candidate_SHA256']==digest
        card=(rec['trace'] if 'trace' in rec else rec['checks']['motion'])[0]
        assert card['chr']['20768']==card['chr']['20775']==14
        assert all(row[3:5]==row[21:23] for row in card['bands'][5:8])
        assert sum(sum(row[3:5]) for row in card['bands'][5:8])>0

def check(image):
    names=sorted((*PARTNERS,*registry(True)))
    assert len(set(names))==len(names)==102
    rows={}
    for name in names:
        rows[name]=vector(image,name)
        vector(image,name,seed=1)
    counts=[vector(image,'MARIO',count=n) for n in range(256)]
    inactive=0
    for cooperative in (False,True):
        for task in range(16):
            if cooperative and task==6:continue
            vector(image,'MARIO',cooperative=cooperative,task=task);inactive+=1
    return dict(partners=len(rows),uninitialized_and_stale_context_cases=204,
        independent_count_values=len(counts),inactive_cases=inactive,
        max_steps=max(r['steps'] for r in rows.values()),
        max_stack_bytes=max(r['stack_bytes'] for r in rows.values()),
        min_P2_pieces=min(r['pieces'] for r in rows.values()),
        scope='Real current P2 readers and genuine native FarCall. Prior ready publisher is a typed continuation stub. Source-only; no NMI, PPU visibility, gameplay or hardware qualification.')
