"""Genuine current-world CheckSFXFlag inputs; no image mutation or ROM output."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import ctypes
import json
import os
import sys

import study_shared_frame_cache_costs_1203 as Base

T=Base.T
ROOT=Base.ROOT
PARENT=Base.C.CANDIDATE
OUT=ROOT/'build/metroid-mask-selector-source-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()
ACTIVE=None
SEEDS=[]


class ProbeCPU(T.AuditCPU):
    def step(self):
        if ACTIVE is not None and T.point(self)==(0xe1,0xd4bd):
            m=self.memory;s=self.sp
            stop=((m[0x101+s]|m[0x102+s]<<8)+1)&65535,s+2
            assert s<=0xfc
            row=dict(entry=list(T.regs(self)),return_PC=stop[0],return_SP=stop[1],
                descriptor=list(T.peek(m,0xd200+self.x,0xd205+self.x)),
                state_address=m[0xd4be]|m[0xd4bf]<<8,
                state_before=list(T.peek(m,0xe0,0xe6)),cycles_begin=self.processorCycles)
            ACTIVE.append(row)
            if not SEEDS:SEEDS.append((deepcopy(m),T.regs(self),stop))
            self.selector_pending=(row,stop)
        pending=getattr(self,'selector_pending',None)
        if pending is not None and (self.pc,self.sp)==pending[1]:
            row,_=pending;m=self.memory;at=row['state_address']
            row.update(end=list(T.regs(self)),cycles=self.processorCycles-row.pop('cycles_begin'),
                pointer_after=list(T.peek(m,0xe0,0xe6)),saved_mask=m[at],channel=m[at+15])
            self.selector_pending=None
        return super().step()


def capture(raw,name='ROGUE DAWN',warm=16):
    global ACTIVE
    assert H(raw)==PARENT
    rows=[]
    with T.context(),patch.object(T.N,'NesMPU',ProbeCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',ProbeCPU):
        m=T.Q.P.start(raw,name)
        for _ in range(warm):T.B.main_step(m,0,T.Trace())
        for phase,pad in(('idle',0),('Right',1)):
            ACTIVE=[]
            T.B.main_step(m,pad,T.Trace())
            assert ACTIVE and all('end'in r for r in ACTIVE)
            rows.append(dict(phase=phase,calls=ACTIVE))
            ACTIVE=None
    return dict(passed=True,name=name,warm_idle_updates=warm,rows=rows,
        masks=dict(Counter(r['entry'][0]for row in rows for r in row['calls'])),
        X_values=dict(Counter(r['entry'][1]for row in rows for r in row['calls'])),
        source_only=True,artificial_requests=False)


def bindings():
    paths={Path(__file__).resolve(),Path(Base.__file__).resolve()}
    paths.update(Path(m.__file__).resolve()for m in tuple(sys.modules.values())
        if getattr(m,'__file__',None)and Path(m.__file__).suffix=='.py'
        and(Path(m.__file__).resolve().is_relative_to(ROOT)or'py65'in Path(m.__file__).parts))
    return {str(p.relative_to(ROOT))if p.is_relative_to(ROOT)else str(p):H(p.read_bytes())for p in paths}


def main():
    raw=Base.C.Begin.ROM.read_bytes();assert H(raw)==PARENT
    result=dict(passed=False,parent_SHA256=PARENT,source_CPU_only=True,Mesen=False,
        ROM_files=0,output_files=1,stages={'actual_inputs':capture(raw)},bindings=bindings())
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    row=result['stages']['actual_inputs']
    print(json.dumps(dict(passed=True,stage='actual_inputs',masks=row['masks'],X=row['X_values'],
        cycles=[[r['cycles']for r in p['calls']]for p in row['rows']],receipt_SHA256=H(OUT.read_bytes()))),flush=True)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    main()
