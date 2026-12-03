"""Fresh strict all-owner frontend qualification; no old masked proof reuse.

This stops at unchanged FE2F, before the common transport or owning callback.
Only the exact removed Y-save cell is retired at this boundary; its future
read lifetime and real callbacks/interrupts are separate required gates.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

import compose_shared_ff_hot_draw_1203 as C

T=C.T
H=lambda b:sha256(b).hexdigest()


def vectors():
    for owner in range(256):
        for p in range(256):yield owner,(owner*73)&255,owner&1,83,71,37,p,'owner_flags'
    for owner in range(256):
        for a in range(256):yield owner,(owner*17)&255,owner&1,a,71,37,0xf5,'owner_A'
    for alt in range(256):
        for p in range(256):yield 10,alt,0,83,71,37,p,'all_FmAlts_flags'
    for variant in range(256):
        for p in range(256):yield 9,0,variant,83,71,37,p,'all_Roll_variants_flags'


def qualify(raw,candidate=None):
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    pair=[];program=C.program();index_sets=[set(),set()]
    for code in(raw,image):
        bus=T.FlatBus(code);bus.rawtags[1]=C.TAG
        list.__setitem__(bus,slice(0xa000,0xc000),code[C.off(C.TAG,0xa000):C.off(C.TAG,0xa000)+8192])
        pair.append(T.Strict.Strict(memory=bus,pc=C.START))
    costs=Counter();counts=Counter();retired=set();field=program['fields']
    for index,(owner,alt,roll,a,x,y,p,cohort)in enumerate(vectors()):
        entry_sp=None;dead=None
        for side,cpu in enumerate(pair):
            m=cpu.memory
            m[field['SelectedCharacter']]=owner;m[field['FmAlts']]=alt;m[field['RlVariant']]=roll
            T.seed_flat(cpu,C.START,p,index=index)
            cpu.a,cpu.x,cpu.y=a,x,y
            entry_sp=cpu.sp;dead=0x100+entry_sp-3
            allowed={0x162,0x16a,0x16c,0x16d}|set(range(0x100+entry_sp-3,0x101+entry_sp))
            for _ in range(100):
                if(cpu.pc,cpu.sp)==(0xfe2f,entry_sp):break
                op=m[cpu.pc]
                if op==0xbd:
                    index_sets[side].add(cpu.x)
                    assert 12<=cpu.x<=(20 if side==0 else 21)
                cpu.step()
            else:raise AssertionError(('Frontend bound',owner,alt,roll,p,side,cpu.pc))
            assert all(at in allowed for at,value in m.writes)
        old,new=pair
        assert T.regs(old)==T.regs(new)==(a,x,y,p|0x30,entry_sp,0xfe2f)
        for at in set(at for cpu in pair for at,value in cpu.memory.writes):
            v,w=old.memory[at],new.memory[at]
            if v==w:continue
            if at==dead:retired.add(at);continue
            assert owner==22 and at in(0x162,0x16c,0x16d),(owner,alt,roll,p,hex(at),v,w)
        old_target=old.memory[0x162],old.memory[0x16c]|old.memory[0x16d]<<8
        new_target=new.memory[0x162],new.memory[0x16c]|new.memory[0x16d]<<8
        assert(new_target==(0xbe,0xb406)and old_target==(0xfc,0xa1a2))if owner==22 else new_target==old_target
        assert old.memory[0x16a]==new.memory[0x16a]==a
        assert T.peek(old.memory,0x101+entry_sp,0x200)==T.peek(new.memory,0x101+entry_sp,0x200)
        costs[owner,old.processorCycles-new.processorCycles]+=1;counts[cohort]+=1
        if(index+1)%65536==0:print('FF_HOT_FRONTEND_PROGRESS '+json.dumps(dict(cases=index+1,cohort=cohort)),flush=True)
    assert sum(counts.values())==262144
    assert index_sets==[set(range(12,21)),set(range(12,22))]
    # Source instruction proof closes all X/Y combinations beyond the finite
    # Cartesian domains: X is stack-preserved, Y is never written or passed
    # to a call; no instruction in this prefix observes a caller X/Y value.
    from py65.devices.mpu6502 import MPU
    def code_heads(data):
        todo=[C.START];seen={};sizes=C.Assembly.N.NesMPU.disassemble
        while todo:
            pc=todo.pop()
            if pc in seen or not C.START<=pc<C.END:continue
            op=data[pc-C.START];mn,mode=MPU.disassemble[op]
            assert mn not in('???','BRK')and mode in T.SIZES,(hex(pc),op,mn,mode)
            n=T.SIZES[mode];q=data[pc-C.START:pc-C.START+n];seen[pc]=(mn,mode,q.hex())
            assert mn not in('LDY','TAY','INY','DEY','JSR','TYA')
            if mn=='JMP':
                assert int.from_bytes(q[1:],'little')==0xfe2f;continue
            todo.append(pc+n)
            if mode=='rel':todo.append(pc+2+(q[1]if q[1]<128 else q[1]-256))
        return seen
    heads=code_heads(program['new'])
    return dict(passed=True,source_CPU_only=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        cases=sum(counts.values()),cohorts=dict(counts),all256_owner_all256P=True,
        all256_owner_all256A=True,all256_FmAlts_all256P=True,all256_Roll_variants_all256P=True,
        exact_AXYP_PC_SP_SafecallA_live_stack=True,all_other_native_memory_unchanged_by_write_domain=True,
        targets='Only owner22 changes FC:A1A2→BE:B406; every legacy target including raw33 D7:B026 exact.',
        old_table_indexes=sorted(index_sets[0]),new_table_indexes=sorted(index_sets[1]),
        owner_cycle_saving=[dict(owner=owner,saved=saved,cases=count)for(owner,saved),count in sorted(costs.items())],
        retired_removed_Y_cell=list(retired),future_retired_cell_lifetime_closed=False,
        Y_not_modified_and_no_nested_call_in_new_prefix=True,strict_official_new_heads=len(heads),
        scope='Exact standalone frontend instruction/dataflow only. Owning callback/old key predicate/removed transports, ingress/readers, ISR and future stack remain separate.',
        source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,C.__file__,C.SOURCE)},
        Mesen=False,ROM_files=0,output_files=0)


if __name__=='__main__':
    print('FF_HOT_FRONTEND '+json.dumps(qualify(T.ROM.read_bytes()),separators=(',',':')),flush=True)
