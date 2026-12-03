"""Read-only FF unused-OAM tail cost/invariant study; no candidate API.

Samples are evidence only. Cold/foreign admission and all OAM/rotation writers
must establish the invariant before a no-store replacement can be proposed.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import study_shared_main_calls_1203 as Main
import prince_private_first_1129 as Asm

T=Main.T
DAAC='daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'
H=lambda data:sha256(data).hexdigest()
NAMES=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')
OLD=bytes.fromhex('bd020229ef9d0202e8e8e8e8ec086cd0ef60')


def span(c):
    m=c.memory;x=c.x;rotation=list.__getitem__(m,0x6c08);values=[]
    for _ in range(64):
        values.append((x,list.__getitem__(m,0x202+x)))
        x=(x+4)&255
        if x==rotation:break
    else:raise AssertionError('Typed OAM four-byte span does not close')
    return dict(X=c.x,rotation=rotation,used=list.__getitem__(m,0x6c0a),
        actual_NmiDisable=list.__getitem__(m,0x139),
        LastBlue=T.N.get(m,'SmFreezeLastBlue'),slot_count=len(values),
        bit4_set=[(x,v)for x,v in values if v&16])


def sample(raw,names=NAMES,updates=18):
    assert H(raw)==DAAC
    rows=[];name=None
    class CPU(T.AuditCPU):
        def step(self):
            if T.point(self)==(3,0xbfd6):
                assert bytes(self.memory[self.pc:self.pc+3])==bytes.fromhex('2079b6')
                assert bytes(self.memory[0xb679:0xb68b])==OLD
                rows.append(dict(name=name,**span(self)))
            return super().step()
    with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        for name in names:
            m=T.Q.P.start(raw,name)
            for _ in range(updates):T.B.main_step(m,0,T.Trace())
    summary=[]
    for name in names:
        rr=[row for row in rows if row['name']==name]
        summary.append(dict(name=name,tail_entries=len(rr),first_three=rr[:3],
            rotation_values=sorted({row['rotation']for row in rr}),
            suffix_slots=sorted({row['slot_count']for row in rr}),
            bit4_counterexamples=[row for row in rr if row['bit4_set']]))
    return dict(source_CPU_only=True,Mesen=False,input_SHA256=H(raw),rows=summary,
        scope='Actual cold/menu/Start first tails and stated idle Main updates. No foreign warm menu transition, occupied, IRQ or source-induction proof.',
        source_SHA256=H(Path(__file__).read_bytes()),output_files=0,candidate_qualified=False)


def fit_study():
    text='''ldx $6c08
dex
dex
dex
dex
lda $0202,x
ldx $6c08
cpx $6c08
rts
'''
    code,labels=Asm.Pipe.Cold.Lift.assemble(text,{},0xb679)
    assert len(code)==17 and len(OLD)==18
    return dict(qualified=False,source_only_feasibility=True,old_source_bytes=18,studied_bytes=17,
        studied_assembly=text,studied_bytes_hex=code.hex(),ROM_image_built=False,
        required_invariant='Every original suffix attribute already has bit4 clear, OAM attributes and rotation unchanged by ISR, typed span closes in four-byte steps.',
        exact_endpoint_under_invariant='A=attribute[(rotation-4)&255],X=rotation,Yunchanged; C1,Z1,N0,V/D/I/B/U unchanged; actual original JSR/RTS frame retained.',
        old_sample_cycles_including_JSR_RTS=1415,old_sample_suffix_slots=54,
        studied_cycles_including_JSR_RTS=36,unqualified_sample_potential_saving=1379,
        cold_foreign_scope='SmFreezeLastBlue80 is not a completion witness: Scene publishes it before first tail. No cold/foreign synchronization or global zero-bit invariant has been proved here.')


if __name__=='__main__':
    raw=T.ROM.read_bytes()
    assert H(raw)==DAAC
    print('FF_UNUSED_TAIL_STUDY '+json.dumps(dict(sample=sample(raw),fit=fit_study()),separators=(',',':')),flush=True)
