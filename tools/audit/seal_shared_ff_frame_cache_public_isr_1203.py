"""Seal completed public-prefix vectors with a fresh exact retired-cell query.

No CPU cases are repeated. The immutable world/kernel ISR proof and runtime
composer are not edited or rebound to a different execution algorithm.
"""
import ctypes
import json
import os
from pathlib import Path

import check_shared_ff_frame_cache_public_isr_1203 as Q

H,ROOT,OUT=Q.H,Q.ROOT,Q.OUT
PUBLIC_SHA='85098f0222678246fdcb1c07ed5ea84b8e9334fdb509fabe905d778a954db299'


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    assert H(Path(Q.__file__).read_bytes())==PUBLIC_SHA
    original=OUT.read_bytes();data=json.loads(original)
    assert data['source_SHA256']==PUBLIC_SHA and data['all12_prefixes_complete']
    assert set(map(int,data['stages']))==set(Q.C.COLD)
    assert all(r['passed']and r['qualification_complete']and r['tested_cuts']==r['available_cuts']==48 for r in data['stages'].values())
    assert sum(sum(r['vectors'].values())for r in data['stages'].values())==1728
    cells=sorted(set(v for r in data['stages'].values()for v in r['retired_cells']))
    raw=Q.C.Begin.ROM.read_bytes();image,_=Q.C.construction(raw)
    future=Q.Stack.qualify(raw,image,cells)
    for p,digest in data['bindings'].items():assert H(Path(p).read_bytes())==digest
    assert OUT.read_bytes()==original
    data['future_stack']=future;data['passed']=data['qualification_complete']=True
    data['total_public_heads']=12;data['total_changed_cuts']=576;data['total_vectors']=1728
    data['worker_or_current_Main_or_next_Main_executions']=0
    data['scope_complete']='Only positive prefixes of all12sourceAPI stubs on actual initialized FF busyWorld caller. StopAC0D beforeworker; literalhandoff+hardware and future-first-read proof. This is not a worker/gameplay/cold/Mode0/previous25 matrix.'
    data['source_transient_phase_contract']='Beforeinjection only source-observed R0/R1 borrow/restore and Arg/Target publication ordering can differ. Their exact two publication sequences and per-cut values are retained. Each ownRTI literally preserves R0/R1/all33SMC/livecaller/livepartialselfreturnword; finalprefix equality masks onlydeclared07EE.'
    data['bindings'].update({str((ROOT/p).resolve()if not Path(p).is_absolute()else Path(p).resolve()):h for p,h in future['bindings'].items()})
    here=Path(__file__).resolve();data['bindings'][here.as_posix()]=H(here.read_bytes())
    data['sealer_SHA256']=H(here.read_bytes());data['input_unsealed_receipt_SHA256']=H(original)
    data['source_CPU_only']=True;data['Mesen']=False;data['ROM_files']=0
    Q.save(data)
    print('PUBLIC_PACK_ISR_SEALED '+json.dumps(dict(passed=True,heads=12,cuts=576,vectors=1728,
        covered_retired_cells=cells,SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,
        public_checker_SHA256=PUBLIC_SHA,sealer_SHA256=data['sealer_SHA256'],bindings=len(data['bindings'])),separators=(',',':')),flush=True)


if __name__=='__main__':main()
