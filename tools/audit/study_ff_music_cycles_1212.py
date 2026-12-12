"""Bounded current-image FF instruction costs; one aggregate, no emulator/ROM."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_ff_class_music_1211 as C
import check_ff_joint_host_addon_v2_1211 as V

F, T = V.Frozen, V.Frozen.T
ROOT = C.ROOT
OUT = ROOT/'build/ff-music-cycles-1212/receipt.json'


class Costs:
    def __init__(self, program):
        self.phase = 'cold'
        self.banks = Counter()
        self.hot = Counter()
        self.calls = Counter()
        self.inclusive = Counter()
        self.stack = []
        s = program['core']['symbols']
        self.entries = {(C.CORE_TAG,s[n]):n for n in
                        ('FfPB000','FfNativeInit','FfRead10','FfRead18')}
        self.entries.update({(tag,program['symbols']['JFfCallBridge']):'FF_bridge'
                             for tag in (0xed,0xee)})
    def before(self, cpu):
        m = cpu.memory
        point = T.point(cpu)
        for i in range(len(self.stack)-1,-1,-1):
            goal, begin, name, phase = self.stack[i]
            if (cpu.pc,cpu.sp) == goal:
                self.inclusive[phase,name] += cpu.processorCycles-begin
                del self.stack[i]
        name = self.entries.get(point)
        if name:
            self.calls[self.phase,name] += 1
            ret = m[0x100+((cpu.sp+1)&255)] | m[0x100+((cpu.sp+2)&255)]<<8
            self.stack.append((((ret+1)&65535,(cpu.sp+2)&255),cpu.processorCycles,name,self.phase))
        return point
    def after(self, point, cycles):
        self.banks[self.phase,point[0]] += cycles
        self.hot[self.phase,point[0],point[1]&0xffc0] += cycles
    def summary(self, phase, count):
        costs = {tag:value for (p,tag),value in self.banks.items() if p==phase}
        return dict(updates=count,total_instruction_cycles=sum(costs.values()),
            bank_mean={str(k):v/count for k,v in sorted(costs.items(),key=lambda x:-x[1])[:8]},
            inclusive={name:dict(calls=n,mean_cycles_per_update=self.inclusive[p,name]/count)
                       for (p,name),n in self.calls.items() if p==phase},
            hot64=[dict(tag=tag,PC=hex(pc),mean_cycles_per_update=value/count)
                   for (p,tag,pc),value in self.hot.most_common() if p==phase][:8])


class CPU(F.CPU):
    recorder = None
    profile = None
    def step(self):
        q = type(self).profile
        point = q.before(self) if q else None
        before = self.processorCycles
        value = super().step()
        if q:q.after(point,self.processorCycles-before)
        return value


def run():
    raw = C.Joint.ROM.read_bytes()
    actual = C.H(raw)
    # Bind exact installed image, with FF core/score matching the mounted source.
    assert actual.startswith('a5679b5b'),actual
    p = C.program()
    for label,blob in p['core']['images'].items():
        if label!='FF_CORE':continue # Class selector retargets dispatch Init.
        pc = next(i['pc'] for i in p['core']['instructions'] if i['segment']==label)
        assert raw[C.off(C.CORE_BANK,pc):C.off(C.CORE_BANK,pc)+len(blob)]==blob
    score=C.Core.original()[1][:C.Core.SCORE_STOP-0x8000]
    assert raw[C.off(C.SCORE_BANK,0xa000):C.off(C.SCORE_BANK,0xa000)+len(score)] == score
    report = dict(passed=False,source_only=True,Mesen=False,ROM_files=0,captures=0,
                  current_SHA256=actual,results=[],bindings={})
    paths = (Path(__file__),Path(C.__file__),Path(V.__file__),Path(F.__file__))
    report['bindings'] = {str(f.resolve()):C.H(f.read_bytes()) for f in paths}
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(report,separators=(',',':'))+'\n')
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),\
             patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            for name in C.NAMES:
                CPU.profile = None
                m = T.Q.P.start(raw,name)
                q = Costs(p)
                CPU.profile = q
                row = dict(name=name,phases=[])
                for phase,pad in (('idle',0),('walking',1)):
                    costs = []
                    before = T.N.get(m,'Player_X_Position')+256*T.N.get(m,'Player_PageLoc')
                    for _ in range(8):
                        q.phase=phase
                        costs.append(T.B.main_step(m,pad))
                    after = T.N.get(m,'Player_X_Position')+256*T.N.get(m,'Player_PageLoc')
                    item = q.summary(phase,8)
                    item.update(Main_mean=sum(a for a,b in costs)/8,NMI_mean=sum(b for a,b in costs)/8,
                                x_before=before,x_after=after,
                                enemy_flags=[T.N.get(m,'Enemy_Flag',i) for i in range(6)])
                    row['phases'].append(item)
                CPU.profile=None
                report['results'].append(row)
                save()
                print('FF_CYCLES',name,json.dumps(row,separators=(',',':')),flush=True)
        assert C.Joint.ROM.read_bytes()==raw
        report.update(passed=True,scope='Logical normal NMI and complete Main instruction costs, genuine cold roster selection; eight idle then eight walking updates per class. DMA stalls and physical IRQ/cadence excluded. Inclusive scopes overlap. No native lag-reduction claim.')
    except BaseException as e:
        report['failure']=repr(e)
        raise
    finally:
        CPU.profile=None
        save()
    return report


if __name__=='__main__':run()
