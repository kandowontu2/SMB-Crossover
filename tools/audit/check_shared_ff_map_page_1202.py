"""Independent buffered-PPU/flag review of the private FF MapPage change.

This preserves the tested12,288-case source probe. The PPU fixture models the
status-reset address latch and buffered2007 discard. Ordered I/O values and
instruction-start cycle anchors are compared; complete cold/ISR behavior is
owned by the four-lane checker. The raw control scan is an entry-lead census,
not a claimed whole-envelope indirect/public/RDA ingress proof.
"""
from hashlib import sha256
from pathlib import Path
import json
import sys

from py65.devices.mpu6502 import MPU
import compose_shared_ff_four_lane_auth_1202 as F

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()


class BufferedPPU(list):
    def __init__(self,code,buffer,status):
        super().__init__([0]*65536)
        self[0xA000:0xC000]=code
        self.buffer,self.status=buffer,status
        self.latch,self.v=1,0x2345
        self.io=[]
        self.cpu=None

    def event(self,kind,address,value):
        self.io.append((kind,address,value,self.cpu.processorCycles))

    def __getitem__(self,address):
        if address==0x2002:
            self.event('r',address,self.status)
            self.latch=0
            return self.status
        if address==0x2007:
            value=self.buffer
            self.buffer=(self.v*37+19)&255
            self.v=(self.v+1)&0x3FFF
            self.event('r',address,value)
            return value
        return list.__getitem__(self,address)

    def __setitem__(self,address,value):
        if isinstance(address,int)and address in(0x5130,0x512B,0x2006):
            self.event('w',address,value)
            if address==0x2006:
                if self.latch==0:
                    self.v=(self.v&255)|((value&63)<<8)
                    self.latch=1
                else:
                    self.v=(self.v&0x3F00)|value
                    self.latch=0
        list.__setitem__(self,address,value)


def execute(code,program,flags,r1,buffer,status):
    m=BufferedPPU(code,buffer,status)
    m[4]=r1
    c=MPU(memory=m)
    m.cpu=c
    c.pc=program['symbols']['FwMapPage']
    c.sp,c.a,c.x,c.y,c.p=214,0x93,0x71,0xB2,flags
    c.stPushWord(0x5AFF)
    for _ in range(40):
        if c.pc==0x5B00:break
        opcode=m[c.pc]
        assert c.disassemble[opcode][0]!='???' and opcode not in(2,18,34,50,66,82,98,114,146,178,210,242)
        c.step()
    else:raise AssertionError(('MapPage bound',hex(c.pc)))
    before=c.p
    # Both genuine callers have this exact immediate instruction, proved below.
    m[0x5B00:0x5B02]=[0xA2,4]
    c.step()
    return ((c.a,c.x,c.y,c.p,c.sp,m.v,m.buffer,m.latch,tuple(m.io)),
            c.processorCycles,before)


def entry_leads(raw):
    prg=raw[16:1048592]
    groups=[]
    for targets in((F.OLD_LOAD,F.OLD_MAP),(F.OLD_LOAD+0x2000,F.OLD_MAP+0x2000)):
        found=[]
        for bank in range(128):
            data=prg[bank*8192:(bank+1)*8192]
            for i in range(8190):
                target=int.from_bytes(data[i+1:i+3],'little')
                if data[i]in(0x20,0x4C,0x6C)and target in targets:
                    found.append((bank,0xA000+i,data[i],target))
        groups.append(found)
    assert groups==[[(62,0xAA1B,0x20,0xAA6E),(62,0xAADE,0x20,0xAB83),
        (62,0xAAF7,0x20,0xAB83),(78,0xAA59,0x4C,0xAA6E),
        (84,0xAB48,0x4C,0xAB83),(84,0xAB4F,0x4C,0xAB83),
        (84,0xAB7E,0x4C,0xAB83)],[]]
    return dict(raw_absolute_control_leads=groups[0],raw_C_alias_control_leads=[],
        classification='BE calls are sole scene Load and two private Map callers. Other leads are unchanged same-bank JMPs in physical78/84, not BE ownership.',
        remaining_scope='The owning checker must separately close relocated interior/relative/table/indirect/data-reader domains.')


def qualify(raw,candidate=None):
    raw=bytes(raw)
    assert H(raw)==F.PARENT
    image=F.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    assert F.inverse(image)==raw
    p=F.program()
    callers={}
    for name in('old_load','new_load'):
        q=p[name]
        instructions=q['instructions']
        calls=[i for i in instructions if i['op']=='JSR'and i['operand']==q['symbols']['FwMapPage']]
        assert len(calls)==2
        for i in calls:
            following=next(z for z in instructions if z['pc']==i['pc']+3)
            assert(following['op'],following['mode'],following['operand'])==('LDX','imm',4)
        callers[name]=dict(calls=[i['pc']for i in calls],continuations=[i['pc']+3 for i in calls])
    codes=[code[F.off(0xA000):F.off(0xA000)+8192]for code in(raw,image)]
    rows=changed_NZ=0
    for flags in range(256):
        for r1 in(0xC0,0xC4,0xDC):
            for buffer in(0,1,0x80,0xFF):
                for status in(0,0x40,0x80,0xC0):
                    old,new=[execute(code,p[name],flags,r1,buffer,status)
                        for code,name in zip(codes,('old_load','new_load'))]
                    assert old[0]==new[0],(flags,r1,buffer,status,old,new)
                    assert old[1]-new[1]==2
                    assert(old[2]^new[2])&~0x82==0
                    changed_NZ+=old[2]!=new[2]
                    rows+=1
    assert(rows,changed_NZ)==(12288,9216)
    paths=(__file__,F.__file__,str(F.SOURCE),F.Pair.__file__,
           sys.modules[F.assemble.__module__].__file__,sys.modules[MPU.__module__].__file__)
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        MapPage_pairs=rows,return_NZ_different_cases=changed_NZ,real_callers=callers,
        AXYP_SP_after_LDX4_exact=True,ordered_PPU_mapper_IO_values_and_instruction_cycle_anchors_exact=True,
        read_buffer_address_latch_exact=True,MapPage_cycles_saved=2,
        transient_flag_contract='OnlyNZ differs atMap RTS; both private callers immediatelyLDX4. Cold callers are afterSEI and negativeNmiDisable guard. No full-public-ABI claim atRTS.',
        cold_branch_review='Shared first-four rejection target reaches original reject leaf; both new unconditionalBNEs follow ORA1/STA and cannot seeZ1.',
        entry_review=entry_leads(raw),source_CPU_only=True,Mesen=False,files_written=0,ROM_copies=0,
        bindings={Path(path).resolve().as_posix():H(Path(path).read_bytes())for path in paths},
        scope='Independent privateMapPage PPU/flag proof and direct-entry census; not complete cold-loader/ISR or whole-envelope ingress qualification.')


if __name__=='__main__':
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    print('FF_MAP_PAGE '+json.dumps(qualify(raw),separators=(',',':')),flush=True)
