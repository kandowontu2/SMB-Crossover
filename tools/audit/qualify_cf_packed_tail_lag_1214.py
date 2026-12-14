"""Typed opaque-callback lemma and actual new-tail IRQ/busy-NMI cuts.

The private producer guarantees entryA=SafecallA and NZ from that A. A typed
balanced callback may return arbitrary AXYP and use its own stack frame; it
does not inspect its caller's saved return/transport cells. General/public
CfCallA remains unchanged and still initializes ArgA/ArgP before each read.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse
import json

import compose_cf_packed_tail_lag_1214 as C
import check_kirby_joint_irq_1211 as IRQ

T, N, Profile, Old = C.T, C.N, C.Profile, C.Old
H = lambda data: sha256(data).hexdigest()


class Flat(list):
    def __init__(self, payload):
        super().__init__([0]*65536)
        self[0xC000:0xE000] = payload[8192:16384]
        self[0xA100] = 0x60
        self[0x16E:0x17B] = bytes.fromhex('8d7901688d45018d1551a90060')
    def seed(self, c, a, status, post=False, new=False):
        self[0x17B:0x200] = bytes((i*37+23)&255 for i in range(0x85))
        self[0xC2EC:0xC2EF] = bytes((0,0xA1,3))
        self[0xC2EF:0xC2F1] = bytes.fromhex('9357')
        self[0x145] = self[0x5115] = 3 if post else 0xD7
        self[0x16A] = a
        c.sp,c.a,c.x,c.y,c.p = 224,a,a^0xA7,(a*37+status)&255,status
        c.stPushWord(0x5AFF)
        c.stPush(0xE6)
        if not(post and new):
            c.stPushWord(0x16D)
        if post and not new:
            c.stPush(0xD7)
        c.pc = (0x16E if new else 0xCA2B) if post else 0xDF91


def execute(c, stop, bound=200):
    for _ in range(bound):
        if c.pc == stop:
            return
        assert c.memory[c.pc] and c.disassemble[c.memory[c.pc]][0] != '???'
        c.step()
    raise AssertionError(('Typed transport bound',hex(c.pc),c.sp))


def callback_lemma(parent, candidate):
    a = C.decode(parent[C.AT:C.AT+C.ARCHIVE_BYTES])
    b = C.decode(candidate[C.AT:C.AT+C.ARCHIVE_BYTES])
    assert a[8192+0xA0B:8192+0xA46] == b[8192+0xA0B:8192+0xA46], 'Generic/public bridge literal'
    memory = [Flat(p)for p in(a,b)]
    cpus = [N.NesMPU(memory=m)for m in memory]
    entry_cases = 0
    for value in range(256):
        for mask in range(16):
            status = 0x30 | (value&128) | (2 if value==0 else 0)
            for i,bit in enumerate((1,4,8,64)):
                if mask>>i&1:status |= bit
            for m,c in zip(memory,cpus):
                m.seed(c,value,status)
                execute(c,0xA100)
            old,new = cpus
            assert (old.a,old.x,old.y,old.p) == (new.a,new.x,new.y,new.p)
            assert old.sp+3 == new.sp == 219
            assert memory[0][0x145] == memory[0][0x5115] == memory[1][0x145] == memory[1][0x5115] == 3
            assert memory[0][0x1DC:0x200] == memory[1][0x1DC:0x200]
            entry_cases += 1
    return_cases = 0
    for value in range(256):
        for mask in range(64):
            status = 0x30
            for i,bit in enumerate((1,2,4,8,64,128)):
                if mask>>i&1:status |= bit
            for new,(m,c)in enumerate(zip(memory,cpus)):
                m.seed(c,value,status,post=True,new=bool(new))
                execute(c,0x5B00)
            assert T.regs(cpus[0]) == T.regs(cpus[1]), ('Opaque callback output',value,status)
            assert cpus[0].sp == cpus[1].sp == 224
            assert memory[0][0x1E1:0x200] == memory[1][0x1E1:0x200]
            assert memory[0][0x145] == memory[0][0x5115] == memory[1][0x145] == memory[1][0x5115] == 0xE6
            return_cases += 1
    assert entry_cases == 4096 and return_cases == 16384
    return dict(passed=True,entry_cases=entry_cases,return_cases=return_cases,
                all256_entry_and_return_A=True,all16_admissible_entry_CVDI=True,
                all64_physical_callback_output_P=True,raw_valid_B_U_output_exact=True,
                callback_entry_AXYP_and_upper_live_frame_exact=True,
                final_AXYP_SP_PC_saved_A_map_and_upper_live_frame_exact=True,
                generic_public_CfCallA_59bytes_literal=True,callback_entry_stack_bytes_removed=3,
                ArgA_ArgP='Generic bridge writes both before first read and after each callback before post-return read; nested reuse retains this dominance.',
                typed_callback_contract='Balanced callback with AXYP input/output; owns only its own stack frame and declared CF state. No reads of caller return/transport stack cells or uninitialized ArgA/ArgP. Genuine Main producer entryA/NZ/SFC016E and fresh-reader guards are checked separately.')


def clone(c):
    d = IRQ.clone(c)
    d.__class__ = Old.CPU
    return d


def small_run(c, stop, bound=200000):
    minimum = c.sp
    for _ in range(bound):
        if (c.pc,c.sp) == stop:
            return minimum
        minimum = min(minimum,c.sp)
        assert c.memory[c.pc],('Tail vector BRK',T.point(c))
        c.step()
    raise AssertionError(('Tail vector bound',T.point(c),c.sp,stop))


def vector(c, kind, pending=0):
    d = clone(c)
    m = d.memory
    before = T.regs(d)
    live = T.peek(m,0x101+d.sp,0x200)
    smc = T.peek(m,0x15A,0x17B)
    zp = T.peek(m,0,0x100)
    actors = tuple(map(bytes,m.ram[1:4]))
    maps = tuple(m.rawtags)
    lows = m.low_bank
    m.cf_guard = True
    if kind == 'IRQ':
        list.__setitem__(m,0x5204,pending)
        if d.p&4:
            clock = d.processorCycles
            d.irq()
            assert T.regs(d)==before and d.processorCycles==clock
            return dict(masked=True,cycles=0,minimum_SP=d.sp)
        d.irq()
    else:
        assert N.get(m,'NmiDisable')&128
        d.nmi()
    minimum = small_run(d,(before[5],before[4]))
    assert T.regs(d)==before and T.peek(m,0x101+d.sp,0x200)==live
    assert T.peek(m,0x15A,0x17B)==smc, ('Actual33SMC',kind,T.point(c))
    assert T.peek(m,0,0x100)==zp, ('Borrowed/nativeZP',kind,T.point(c),
                                [(hex(i),a,b)for i,(a,b)in enumerate(zip(zp,T.peek(m,0,0x100)))if a!=b])
    assert tuple(map(bytes,m.ram[1:4]))==actors and m.low_bank==lows
    # NMI restores the truthful A shadow. At the single new publication cut
    # beforeSTA5115, its completed audio route may finish that pending map.
    transition = T.point(c)==(2,0xDFF5)
    expected_maps = list(maps)
    if kind=='NMI'and transition:
        expected_maps[1]=3
    assert tuple(m.rawtags)==tuple(expected_maps),('Tail vector A/C maps',kind,T.point(c),maps,m.rawtags)
    assert not m.blocked
    return dict(masked=False,cycles=d.processorCycles-c.processorCycles,minimum_SP=minimum,
                raw_AXYP_SP_PC_live_frame_SMC_ZP_actor_exact=True,
                transitional_A_shadow_completed=kind=='NMI'and transition)


class ProbeCPU(Old.CPU):
    watch = None
    def step(self):
        if self.watch:
            type(self).watch(self)
        return super().step()


def cuts(parent,candidate,save,report):
    # The current IRQ body is unchanged by this candidate and has no actor,
    # SMC, mapperA/C or borrowed-native-ZP access.
    fixed=parent[16+126*8192:16+126*8192+68]
    assert H(fixed)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    assert candidate[16+126*8192:16+126*8192+68]==fixed
    required={0xDF91,0xDFF0,0xDFF2,0xDFF5,0xDFF8,0xDFFB}
    with T.context(),patch.object(T.W,'ControllerBus',Old.Guard),patch.object(N,'NesMPU',ProbeCPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',ProbeCPU),patch.object(T.B.Profile,'normal_nmi',Profile.normal_nmi):
        for name in('BURNS','SMITH','IRON','BEANS'):
            m=T.Q.P.start(candidate,name)
            for _ in range(4):
                T.B.main_step(m,192,Old.Trace(True))
            m.cf_guard=True
            seen=set();rows=[]
            def observe(c):
                tag,pc=T.point(c)
                if tag!=2 or pc not in required or pc in seen:
                    return
                seen.add(pc)
                irq=[vector(c,'IRQ',pending)for pending in(0,128)]
                nmi=vector(c,'NMI')
                rows.append(dict(PC=pc,entry_SP=c.sp,entry_P=c.p,IRQ=irq,busy_NMI=nmi))
            ProbeCPU.watch=staticmethod(observe)
            try:
                T.B.main_step(m,192,Old.Trace(True))
            finally:
                ProbeCPU.watch=None
            assert seen==required,(name,seen)
            report['rows'].append(dict(name=name,cuts=rows,all_new_entry_and_tail_heads=True,
                                       minimum_interrupted_SP=min(r['busy_NMI']['minimum_SP']for r in rows)))
            save()
            print('CF_PACKED_TAIL_INTERRUPTS',name,len(rows),report['rows'][-1]['minimum_interrupted_SP'],flush=True)


def run(output):
    parent=T.ROM.read_bytes()
    assert H(parent)==C.PARENT
    candidate=C.compose(parent,str(output))
    path=output/'receipt.json';aggregate=json.loads(path.read_bytes())
    trial=aggregate['CF_packed_tail_trial']
    assert trial['passed']and len(trial['families'])==4 and trial['candidate_SHA256']==H(candidate)
    report=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(parent),
                candidate_SHA256=H(candidate),callback_lemma=callback_lemma(parent,candidate),rows=[])
    aggregate['CF_packed_tail_qualification']=report
    def save():path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    save();print('CF_PACKED_TAIL_CALLBACK_LEMMA_PASS',flush=True)
    cuts(parent,candidate,save,report)
    report['passed']=True
    report['scope']='All6 new private-entry/tail instruction cuts in actual four-classMain with current eight-bank music; real IRQ0/128 or faithful mask evidence, busyNMI raw/live/SMC/ZP/actor state exact, truthfulA-shadow transition explicit. Generic bridge and typed opaque callback lemma cover arbitrary balanced callback outputs;80actual Main/normalNMI pairs are separate. No arbitrary corrupt cache/role or caller-stack-inspecting callback admission.'
    report['bindings']={Path(p).name:H(Path(p).read_bytes())for p in(__file__,C.__file__,Old.__file__,Profile.__file__,IRQ.__file__)}
    save();print('CF_PACKED_TAIL_QUALIFICATION_COMPLETE',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output.resolve())
