"""Counterfactual prefix-boundary cost only; no ROM image or output writer.

Patch only the currently mapped D6 instruction view of a captured CPU. Stop
at the identical untouched C1 service entry, before any owning/auth body.
This is not complete-callback, Main, ISR, ancestry or installation proof.
"""
from hashlib import sha256

import study_shared_d6_movement_lease_1203 as Budget
import check_shared_empty_sfx_mix_1202 as T
import check_shared_header_pair_1130 as Clone

H=lambda data:sha256(data).hexdigest()
NAMES=('SONIC','SUPER SONIC','PRINCE PERSIA','DONKEY KONG JR','BUB','EXCITEBIKE','GETSU FUMA')


class Capture(T.Trace):
    def __init__(self):super().__init__();self.seed=None
    def run(self,c,stop):
        def watch(q):
            if self.seed is None and T.point(q)==(0xD6,0xA614):self.seed=Clone.clone(q)
        T.execute(c,stop,watch);self.end=T.regs(c);c.memory.joint_last_Main=self.end


def boundary(c):
    for _ in range(10000):
        if T.point(c)==(0xC1,0xB08C):return
        c.step()
    raise AssertionError(('C1 prefix boundary not reached',T.point(c),c.sp))


def measure(raw,names=NAMES,warm=16):
    Budget.inspect(raw);program=Budget.program(True);rows=[]
    with T.context():
        for name in names:
            memory=T.Q.P.start(raw,name)
            for _ in range(warm):T.B.main_step(memory,0,T.Trace())
            trace=Capture();T.B.main_step(memory,0,trace)
            seed=trace.seed;assert seed is not None
            owner=list.__getitem__(seed.memory,0x6002)
            assert owner>=37 and owner!=41
            pair=[Clone.clone(seed),Clone.clone(seed)]
            # This is a code-view experiment, not a constructed full ROM.
            # The D6 view is not revisited after the first target map, and
            # execution stops before C1 can observe a different ancestry.
            for pc,code in program['chunks'].items():
                list.__setitem__(pair[1].memory,slice(pc,pc+len(code)),code)
            cycles=[]
            for c in pair:
                T.clear(c.memory);before=c.processorCycles;boundary(c)
                cycles.append(c.processorCycles-before)
            a,z=pair
            assert T.regs(a)[:4]==T.regs(z)[:4]
            assert a.pc==z.pc==0xB08C and a.sp+3==z.sp
            assert T.J.state(a.memory)==T.J.state(z.memory)
            assert T.peek(a.memory,0x100,0x17B)==T.peek(z.memory,0x100,0x17B)
            assert a.memory.ram_writes==z.memory.ram_writes==[]
            for c in pair:
                assert c.memory.rawtags[1]==list.__getitem__(c.memory,0x145)==0xC1
            oldIO,newIO=tuple(a.memory.joint_io_writes),tuple(z.memory.joint_io_writes)
            assert oldIO==((0x5115,0xDD),(0x5115,0xFC),(0x5115,0xCF),(0x5115,0xC1))
            assert newIO==((0x5115,0xC1),)
            rows.append(dict(name=name,raw=owner,warm=warm,input_AXYP_SP_PC=T.regs(seed),
                old_prefix_cycles=cycles[0],new_prefix_cycles=cycles[1],prefix_saved=cycles[0]-cycles[1],
                owning_entry='C1:B08C unchanged',old_entry_AXYP_SP_PC=T.regs(a),new_entry_AXYP_SP_PC=T.regs(z),
                old_mapper=oldIO,new_mapper=newIO,all_nonstack_state_SMC_and_native0100_017A_exact=True,
                stack_scope='New entry is3bytes shallower: omitted CF far frame. No literal live-stack/ancestry equality or complete callback claim.'))
    return dict(source_CPU_only=True,Mesen=False,input_SHA256=H(raw),rows=rows,
                candidate_constructed=False,ROM_copies=0,output_files=0,qualification=False,
                scope='Counterfactual prefix to the same mandatory owning/auth entry only; no 1966-cycle Main benefit claim.')
