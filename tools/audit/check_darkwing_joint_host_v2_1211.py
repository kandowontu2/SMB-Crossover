"""Reuse frozen DW host controls with explicit temporary lower-bank guards."""
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_darkwing_joint_host_v2_1211 as C
import check_darkwing_joint_host_1211 as Frozen

T=Frozen.T


class Recorder(Frozen.Recorder):
    def __init__(self):
        super().__init__();self.lower_open=False;self.lower_calls=0
        self.lower_stores={r['pc']for r in self.dw['instructions']if r.get('op')=='STA'and r.get('operand')==0x5114}
        assert len(self.lower_stores)==4
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        if tag==0xb3 and pc in self.lower_stores:
            if c.a==0xb1:
                assert not self.lower_open and m.rawtags[0]==0xfe
                self.lower_open=True
            else:
                assert c.a==0xfe and self.lower_open and m.rawtags[0]==0xb1
                self.lower_open=False;self.lower_calls+=1
        if self.lower_open and pc>=0x8000:
            assert tag==0xb3 or tag==0xb1 and 0x8000<=pc<0x8044,('Temporary lower execution domain',tag,hex(pc))
        if tag in(0xed,0xee)and pc==self.s['JCoreReturn']and self.pending:
            assert not self.lower_open and m.rawtags[0]==0xfe,'Lower126 restored before every core return'
        super().watch(c)
    def result(self):
        q=super().result();assert not self.lower_open
        q.update(lower49_scoped_API_calls=self.lower_calls,lower126_restored_at_every_return=True)
        return q


class CPU(Frozen.CPU):recorder=None


def fresh_inverse(raw,image):
    class ROM:
        def read_bytes(self):return image
    for f in(C.program,C.plan,C.FROZEN_PROGRAM,C.FROZEN_PLAN,C.Base.FROZEN_FF_PROGRAM,C.Base.FROZEN_FF_PLAN,
             C.FF.FROZEN_PROGRAM,C.FF.FROZEN_PLAN,C.Dw.program,C.Dw.Base.program,C.Joint.program,C.Joint.plan,C.FF.Ui.program):f.cache_clear()
    with patch.object(C.Joint,'ROM',ROM()):assert C.inverse(image)==raw and C.parent()==raw
    return dict(passed=True,cold_wrapper_component_and_parent_caches=True,fake_installed_inverse_exact=True,actual_Downloads_untouched=True)


def main():
    Frozen.C=C;Frozen.Recorder=Recorder;Frozen.CPU=CPU
    prior=json.loads(C.OUT.read_bytes())if C.OUT.exists()else{}
    raw=C.parent();image=C.compose(raw);q=C.describe(raw);q['passed']=False;q['stages']={}
    q['rejected_preliminary_checks']=list(prior.get('rejected_preliminary_checks',[]))
    if prior.get('error'):q['rejected_preliminary_checks'].append(dict(receipt_SHA256=C.H(C.OUT.read_bytes()),candidate_SHA256=prior['candidate_SHA256'],error=prior['error'],disposition='Unqualified V2 source check; exact failure retained.'))
    for path in(Path(__file__),Path(Frozen.__file__)):q['bindings'][str(path.resolve())]=C.H(path.read_bytes())
    def save():C.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            q['stages']['opening'],m=Frozen.opening(image);save();print('DW_FAST_OPENING_PASS',flush=True)
            q['stages']['lifecycle']=Frozen.lifecycle(m);save();print('DW_FAST_LIFECYCLE_PASS',flush=True)
            q['stages']['menu']=Frozen.menu(image);save();print('DW_FAST_MENU_PASS',flush=True)
            q['stages']['foreign']=Frozen.foreign(raw,image);save();print('DW_FAST_FOREIGN_PASS',flush=True)
        q['stages']['fresh_inverse']=fresh_inverse(raw,image)
        q['bindings_unchanged_at_end']=all(C.H(Path(name).read_bytes())==value for name,value in q['bindings'].items())
        assert q['bindings_unchanged_at_end'];q['passed']=True;save()
        print('DW_FAST_SOURCE '+C.H(C.OUT.read_bytes()),flush=True)
    except Exception as error:
        q['error']=repr(error);save();traceback.print_exc();raise
    finally:CPU.recorder=None


if __name__=='__main__':main()
