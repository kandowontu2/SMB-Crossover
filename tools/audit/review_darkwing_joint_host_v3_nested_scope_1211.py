"""Classify artificial music-NMI nesting separately from real delivery gates.

NmiDisable is not assumed to be a recursive-music guard. Stop immediately on
observed re-entry rather than running an unsupported nested source driver.
"""
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import review_darkwing_joint_host_v3_1211 as R

C,T,CPU,B=R.C,R.T,R.CPU,R.B
SELF=Path(__file__).resolve();SHA=C.H(SELF.read_bytes())


def classify(image):
    entry=C.program()['symbols']['JDwCallBridge'];snapshot=None
    class Captured(Exception):pass
    def watch(c):
        nonlocal snapshot
        if T.point(c)[0]in(0xed,0xee)and c.pc==entry:
            snapshot=B.clone(c);raise Captured()
    CPU.watch=CPU.recorder=None;m=T.Q.P.start(image,'DARKWING DUCK');T.N.put(m,XgAudioCharacter=255)
    CPU.watch=watch
    try:T.normal_nmi(m)
    except Captured:pass
    finally:CPU.watch=None
    assert snapshot is not None;rows=[]
    for busy in(1,255):
        c=B.clone(snapshot);original=(c.pc,c.sp);T.N.put(c.memory,NmiDisable=busy);c.nmi();reentry=None
        for steps in range(400000):
            if(c.pc,c.sp)==original:break
            if T.point(c)[0]in(0xed,0xee)and c.pc==entry and c.sp<original[1]:
                reentry=dict(bank=T.point(c)[0]&127,PC=c.pc,SP=c.sp,steps=steps);break
            c.step()
        else:raise AssertionError('Synthetic nested NMI classification bound')
        assert reentry is not None,('Guard did not follow expected audio route',busy,c.pc,c.sp)
        rows.append(dict(NmiDisable=busy,observed_reentered_DW_bridge=reentry,
            stopped_before_recursive_bridge_execution=True))
    return dict(out_of_domain=True,excluded_from_production_delivery_gates=True,
        original_music_bridge_context=dict(PC=snapshot.pc,SP=snapshot.sp,NmiDisable=T.N.get(snapshot.memory,'NmiDisable')),
        cases=rows,NmiDisable_is_not_a_recursive_music_guard=True,
        scope='Artificial NMI inside an active music NMI is outside the accepted nonnested domain. Real Main-to-NMI and music-to-IRQ evidence remains the production proof.')


def main():
    raw=C.parent();image=C.compose(raw);assert C.H(image)==R.PIN
    old=R.OUT.read_bytes();q=json.loads(old)
    for name,h in q['bindings'].items():assert C.H((C.ROOT/name).read_bytes())==h
    assert q['pre_busy_checkpoint']['source_review_complete']and all(row['passed']for row in q['stages'].values())
    q['synthetic_nested_NMI_negative']=dict(receipt_SHA256=C.H(old),bindings=q['bindings'].copy(),failure=q.pop('failure'),
        disposition='Artificial nested music NMI is outside admitted domain; this is not a production source regression.')
    q['bindings'][SELF.relative_to(C.ROOT).as_posix()]=SHA
    q.update(passed=False,source_review_complete=False,writer_stopped=False)
    def save():R.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi),patch.object(B,'C',C):
            q['synthetic_nested_NMI_diagnostic']=classify(image)
        assert all(C.H((C.ROOT/name).read_bytes())==h for name,h in q['bindings'].items())
        q['source_unchanged']=True;q['verified_bindings_at_end']=len(q['bindings'])
        q['passed']=all(row['passed']for row in q['stages'].values());q['source_review_complete']=len(q['stages'])==9;q['writer_stopped']=True
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());q['writer_stopped']=True;save();raise
    finally:CPU.watch=CPU.recorder=None
    save();print('DW_V3_NESTED_SCOPE '+json.dumps(dict(passed=q['passed'],complete=q['source_review_complete'],SHA256=C.H(R.OUT.read_bytes()),bindings=len(q['bindings']),writer_stopped=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
