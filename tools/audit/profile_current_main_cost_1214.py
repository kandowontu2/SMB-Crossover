"""Attribute selected current owners without another ROM or per-case files."""
import json
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import study_cf_main_hot_lag_1214 as Cache

M=Cache.Main


class Calls(M.Calls):
    def __init__(self):
        super().__init__()
        self.resolver=Counter()

    def run(self,cpu,stop):
        original=M.T.N.NesMPU.step
        def step(c):
            if M.T.point(c)==(195,0xb22b):
                self.resolver[c.a]+=1
            return original(c)
        with patch.object(M.T.N.NesMPU,'step',step):
            super().run(cpu,stop)


def main(names):
    raw=M.T.ROM.read_bytes()
    path=Path('build/global-lag-1214/dispatch.json')
    q=json.loads(path.read_bytes())
    group=q.setdefault('current_Main_attribution',{}).setdefault(Cache.H(raw),{})
    with M.T.context(),patch.object(M.T.W,'ControllerBus',Cache.Bus64),patch.object(M.T.B.Profile,'normal_nmi',Cache.normal_nmi):
        for name in names:
            memory=M.T.Q.P.start(raw,name)
            for _ in range(4):M.T.B.main_step(memory,0,M.Calls())
            group[name]={}
            for phase,pad,warm in [('idle',0,0),('walk',1,4),('attack_jump',192,4)]:
                for _ in range(warm):M.T.B.main_step(memory,pad,M.Calls())
                trace=Calls();main_cost,nmi=M.T.B.main_step(memory,pad,trace)
                result=dict(Main=main_cost,separate_normal_NMI=nmi,minimum_SP=trace.minimum,
                    regions=[dict(bank=bank,PC=hex(pc),cycles=cycles)for(bank,pc),cycles in trace.regions.most_common(25)],
                    completed=M.summary(trace.closed,35),elided=M.summary(trace.elided,20),
                    Bw_resolver_inputs=dict(trace.resolver),
                    scope='Current actual eight-bank source boot and real named menu/Start. Atomic Main and separate normal NMI; these are not native hardware cadence measurements.')
                group[name][phase]=result
                path.write_text(json.dumps(q))
                print(name,phase,main_cost,nmi,json.dumps(result['regions'][:8]),flush=True)


if __name__=='__main__':main(sys.argv[1:])
