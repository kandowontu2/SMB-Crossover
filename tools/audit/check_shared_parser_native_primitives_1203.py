"""Finite native-parser funders; no ROM or artifact writer.

Only local endpoint semantics are proved here. Dropping the intermediate
EnemyDataOffset store still needs interrupt/read-lifetime qualification.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from py65.devices.mpu6502 import MPU
import compose_shared_parser_native_funding_1203 as C


class Bus(list):
    def __init__(self):
        super().__init__([0]*65536)
        self.writes=[]

    def __setitem__(self,at,value):
        self.writes.append((at,value))
        return super().__setitem__(at,value)


def execute(cpu,pc,stop,flags,offset):
    cpu.pc=pc;cpu.a=offset^flags;cpu.x=5;cpu.y=(offset+1)&255
    cpu.p=flags;cpu.sp=224;cpu.processorCycles=0
    list.__setitem__(cpu.memory,0x073c,offset)
    list.__setitem__(cpu.memory,0x073e,0)
    cpu.memory.writes.clear()
    for _ in range(6):
        if cpu.pc==stop:return
        cpu.step()
    raise AssertionError(('Bounded native primitive',hex(cpu.pc),hex(stop)))


def regs(cpu):
    return cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp


def qualify(raw):
    raw=bytes(raw);assert C.H(raw)==C.PARENT
    image,proposal=C.prototype(raw,True)
    pair=[MPU(memory=Bus())for _ in range(2)]
    # Exact source bounds entry: sixth-slot Y is offset+1. The first-five
    # fast path bypasses these instructions; row0E enters the common CLC.
    old=raw[C.off(2,0xa68d):C.off(2,0xa691)]
    new=image[C.off(2,0xa690):C.off(2,0xa692)]
    assert old==bytes.fromhex('ac3c0718')and new==bytes.fromhex('8818')
    for c,pc,code in zip(pair,(0xa68d,0xa690),(old,new)):
        list.__setitem__(c.memory,slice(pc,pc+len(code)),code)
    counts=Counter()
    for flags in range(256):
        for offset in range(256):
            for c,pc,stop in zip(pair,(0xa68d,0xa690),(0xa691,0xa692)):
                execute(c,pc,stop,flags,offset)
            a,b=pair
            assert regs(a)==regs(b)
            assert not a.memory.writes and not b.memory.writes
            counts[a.processorCycles-b.processorCycles]+=1
    assert counts=={2:65536}
    bounds=dict(passed=True,pairs=65536,all256_raw_P_and_offsets=True,
        precondition='Actual sixth-slot2E ingress has Y=EnemyDataOffset+1 modulo256; row0E enters CLC and slots0..4 bypass it.',
        cycles_saved=2,writes=0)

    # The final identical INC PageSel defines N/Z, so restoring Y with DEY
    # introduces no status difference. Incoming PageSel0 is the real row0F
    # guard; inactive/fabricated row states are not used as a source witness.
    old=raw[C.off(2,0xa6c8):C.off(2,0xa6d1)]
    new=image[C.off(2,0xa6c9):C.off(2,0xa6d1)]
    assert old==bytes.fromhex('ee3c07ee3c07ee3e07')
    assert new==bytes.fromhex('c88c3c0788ee3e07')
    for c,pc,code in zip(pair,(0xa6c8,0xa6c9),(old,new)):
        list.__setitem__(c.memory,slice(pc,pc+len(code)),code)
    counts=Counter()
    for flags in range(256):
        for offset in range(256):
            for c,pc in zip(pair,(0xa6c8,0xa6c9)):
                execute(c,pc,0xa6d1,flags,offset)
            a,b=pair
            assert regs(a)==regs(b)
            assert a.memory[0x073c]==b.memory[0x073c]==(offset+2)&255
            assert a.memory[0x073e]==b.memory[0x073e]==1
            assert a.memory.writes==[(0x73c,(offset+1)&255),(0x73c,(offset+2)&255),(0x73e,1)]
            assert b.memory.writes==[(0x73c,(offset+2)&255),(0x73e,1)]
            counts[a.processorCycles-b.processorCycles]+=1
    assert counts=={4:65536}
    row=dict(passed=True,pairs=65536,all256_raw_P_and_offsets=True,
        full_AXYP_Y_SP_and_final_RAM_exact=True,cycles_saved=4,
        original_JMP_ProcLoopCommand_retained=True,
        omitted_intermediate_store=dict(address=0x073c,value='oldOffset+1 modulo256',interrupt_read_lifetime_pending=True))
    return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=C.PARENT,
        partial_native_proposal_SHA256=C.H(image),bounds=bounds,row0F=row,
        code_bytes_only_native_funding_not_qualified=True,ROM_files=0,outputs=0,
        source_SHA256={str(Path(p).resolve().relative_to(C.T.ROOT)).replace('\\','/'):sha256(Path(p).read_bytes()).hexdigest()
            for p in(__file__,C.__file__)})


if __name__=='__main__':
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    print(json.dumps(qualify(raw),separators=(',',':')),flush=True)
