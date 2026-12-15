"""Actual IRQ/busy-NMI cuts of the initialized lives portrait/CHR loan.

The interrupt arena is forked from each real reached main-thread head. Its
music cache and actor state come from the current menu/Start producer. No
invented music state or replacement NMI body is used.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
import qualify_lives_menu_portraits_1214 as Q
import compose_lives_chr_loan_1214 as Bridge

H=lambda b:sha256(b).hexdigest()
T=Q.I.T

def clone(m):
    # These seven lists are passive logs, not machine state. Avoid copying
    # the complete preceding menu trace into every finite cut arena.
    logs={n:getattr(m,n)for n in('writes','ram_writes','ppu_log','blocked','joint_reads','joint_io_writes','joint_oam_dma','code_data_reads')}
    try:
        for n in logs:setattr(m,n,[])
        return T.N.fork(m)
    finally:
        for n,v in logs.items():setattr(m,n,v)

def loan(m):
    return (T.peek(m,3,11),T.peek(m,0x146,0x153),T.peek(m,0x200,0x300),
        T.peek(m,0x4ae,0x503),T.peek(m,0x73e0,0x73ef),tuple(map(bytes,m.ram[1:4])))

def probe(c,kind):
    assert T.N.get(c.memory,'NmiDisable')==255,('Actual GameLoop busy publication',T.point(c))
    m=clone(c.memory);m.portrait_isr_arena=True
    cpu=T.N.NesMPU(memory=m,pc=c.pc)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
    before=T.regs(cpu);frame=T.peek(m,0x101+cpu.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    storage=loan(m);maps=tuple(m.rawtags),m.upper,tuple(m.chr_latches)
    if kind=='IRQ' and cpu.p&4:return dict(masked=True,minimum_SP=cpu.sp)
    if kind=='IRQ':cpu.irq()
    else:cpu.nmi()
    minimum=cpu.sp
    for steps in range(200000):
        if (cpu.pc,cpu.sp)==(before[5],before[4]):break
        minimum=min(minimum,cpu.sp)
        assert m[cpu.pc],('Actual portrait ISR BRK',kind,T.point(cpu))
        cpu.step()
    else:raise AssertionError(('Actual portrait ISR bound',kind,T.point(cpu)))
    assert T.regs(cpu)==before,(kind,'Raw AXYP/SP/PC',before,T.regs(cpu))
    assert T.peek(m,0x101+cpu.sp,0x200)==frame and T.peek(m,0x15a,0x17b)==smc,(kind,'Live frame/all33SMC')
    assert loan(m)==storage,(kind,'Loan/ZP/OAM/text/actor preservation',T.point(c))
    assert tuple(m.rawtags)==maps[0] and m.upper==maps[1],(kind,'Actual mapper restore')
    if kind=='NMI':
        assert tuple(m.chr_latches)==maps[2],('Busy NMI retains hardware CHR')
        assert not any(a in(0x2006,0x2007,0x4014)for a,v in m.joint_io_writes),('Busy NMI must not consume partial queue/OAM',m.joint_io_writes)
    assert not m.blocked
    return dict(masked=False,minimum_SP=minimum,steps=steps,cycles=cpu.processorCycles)

def one(raw,name,warm=False):
    reached=set();counts=Counter();minimum=255;phases=set()
    ParentRecorder=Q.RECORDER
    def watch(c):
        nonlocal minimum
        m=c.memory
        if getattr(m,'portrait_isr_arena',False):return
        tag=m.rawtags[1]
        owned=(tag==0xef and(Bridge.ORIGIN<=c.pc<Bridge.ORIGIN+len(Bridge.program()['image'])or Bridge.TAIL<=c.pc<Bridge.TAIL+len(Bridge.program()['tail'])))or(tag==0x83 and Bridge.LOCAL<=c.pc<Bridge.LOCAL_END)
        if not owned:return
        task=T.N.get(m,'ScreenRoutineTask');key=tag,c.pc,task
        if key in reached:return
        reached.add(key);phases.add(task)
        for kind in('IRQ','NMI'):
            result=probe(c,kind);counts[kind+'_masked'if result['masked']else kind]+=1
            minimum=min(minimum,result['minimum_SP'])
    def recorder(base):
        Parent=ParentRecorder(base)
        class CPU(Parent):
            def step(self):watch(self);return super().step()
        return CPU
    if warm:
        with patch.object(Q,'Bridge',Bridge):row,m=Q.fixture(raw,name,True)
        with T.context(),patch.object(T.B.Profile,'normal_nmi',Q.I.Hot.normal_nmi):
            for _ in range(256):
                T.B.main_step(m,0,Q.I.Hot.Main.Calls())
                if (T.N.get(m,'OperMode_Task'),T.N.get(m,'GameEngineSubroutine'))==(3,8):break
            else:raise AssertionError(('Actual warm stage bound',name))
            for _ in range(32):T.B.main_step(m,192,Q.I.Hot.Main.Calls())
        warm_private=tuple(map(bytes,m.ram[1:8]))
    else:
        with patch.object(Q,'Bridge',Bridge),patch.object(Q,'RECORDER',recorder):row,m=Q.fixture(raw,name,True)
    # Complete the real timer7 wait and repayment; no timer/actor override.
    with T.context(),patch.object(T.B.Profile,'normal_nmi',Q.I.Hot.normal_nmi):
        Base=T.N.NesMPU
        class CPU(Base):
            def step(self):watch(self);return super().step()
        with patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
            if warm:
                # Typed normal new-life UI arena after32 real B+A updates.
                # Only engine/UI controls are supplied; actor health, power,
                # weapon/EXP/private state and music state are left live.
                T.N.put(m,OperMode_Task=1,ScreenRoutineTask=6,DisableIntermediate=0,
                    AltEntranceControl=0,ScreenTimer=0,NmiDisable=255,DisableScreenFlag=1)
                T.N.invoke(m,'DisplayIntermediate')
                assert tuple(map(bytes,m.ram[1:8]))==warm_private,('Warm actor/music preserved by whole original UI+newpublisher',name)
            for updates in range(256):
                T.B.main_step(m,0,Q.I.Hot.Main.Calls())
                if T.N.get(m,'ScreenRoutineTask')>=8 and m[0x2f6]==0:break
            else:raise AssertionError(('Real task7 loan repayment bound',name))
    # Genuine first-entry Start currently enters task6 directly; do not
    # invent a task5 event in this producer. All15 task selectors are
    # exercised separately by the public timer ABI matrix.
    assert {6,7}<=phases,(name,'Actual lives/retirement phases',phases)
    assert counts['IRQ'] and counts['NMI'] and not counts['IRQ_masked'],(name,'Actual IRQ cuts',counts)
    return dict(passed=True,name=name,warm_active_music=warm,counts=dict(counts),reached_heads=len(reached),screen_tasks=sorted(phases),
        minimum_SP=minimum,task7_repaid_after_updates=updates+1,
        exact='Raw AXYP/SP/PC, live stack, all33SMC, ZP03..0A, OAM256, full live text queue,12CHR/modes+wide/reload, actorWRAM1..3; current busyNMI retains hardwareCHR and consumes no partial OAM/text.',
        initialized_music_WRAM4_7='Actual current cold bootstrap plus genuine selected menu/Start/audio; only music-owned progression is allowed during NMI.',
        IRQ_background_CHR_note='Existing IRQ may publish its normal HUD background mapping. Sprite/loan storage and actual PRG mapping remain exact.',
        warm_scope='When warm=true:32 real B+A stage updates, then unchanged actual DisplayIntermediate through its typed blank/UI controls; no actor/health/weapon/music field override. This is a source UI-call arena, not a simulated physical death.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--warm',action='store_true');ap.add_argument('names',nargs='*');a=ap.parse_args()
    raw=Q.I.ROM.read_bytes();image=Bridge.compose(raw,grant=True);path=a.output/'receipt.json';allq=json.loads(path.read_bytes())
    key='lives_portrait_warm_ISR_1214'if a.warm else'lives_portrait_actual_ISR_1214';q=allq.get(key,{})
    if q.get('candidate_SHA256')!=H(image):q=dict(rows={})
    q.update(ROM_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        bridge_source_SHA256=H(Path(Bridge.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    allq[key]=q
    for name in a.names or Q.NAMES:
        q['rows'][name]=one(raw,name,a.warm);path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
        print('LIVES_ACTUAL_ISR',name,json.dumps(q['rows'][name],separators=(',',':')),flush=True)
if __name__=='__main__':main()
