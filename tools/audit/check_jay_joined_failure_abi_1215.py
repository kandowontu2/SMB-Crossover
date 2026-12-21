"""Genuine public failure return compared with the frozen typed parent.

Observe actual A696 admissions, returnwords, A6AB inner carry and A6DA RTS.
No return frame, descriptor, private context or register tuple is supplied.
Append one namespace to the same owned source-interrupt receipt.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,traceback
import study_jay_mount_marker4_1215 as C
import check_jay_joined_failures_1215 as J

F,S=J.F,J.S
H=lambda b:sha256(b).hexdigest()


def exercise(component,name):
    raw=F.ROM.read_bytes();image=component.compose(raw);_,_,info=component.reference()
    original=J.cpu_type
    def cpu_type(info):
        base=original(info)
        class CPU(base):
            def step(self):
                m=self.memory
                if isinstance(m,F.Bus):
                    point=S.T.point(self)
                    if point==(193,0xa696):
                        if not hasattr(m,'abi_admissions'):m.abi_admissions=[];m.abi_public=[];m.abi_inner=[]
                        ret=m[0x101+self.sp]+256*m[0x102+self.sp]
                        m.abi_admissions.append(dict(frame=m.frame,AXYP_SP=S.T.regs(self),
                            genuine_returnword=ret,after_RTS_SP=(self.sp+2)&255))
                    if point==(193,0xa6ab)and hasattr(m,'abi_admissions'):
                        m.abi_inner.append(dict(frame=m.frame,AXYP_SP=S.T.regs(self),
                            rejection=bool(m.failure),job=m.ram[1][0x1fcb]))
                        if m.failure:assert not self.p&1,('Cold failure must return C0',name)
                    if point==(193,0xa6da)and hasattr(m,'abi_admissions'):
                        ret=m[0x101+self.sp]+256*m[0x102+self.sp]
                        entrants=[r for r in m.abi_admissions if r['AXYP_SP'][4]==self.sp and r['genuine_returnword']==ret]
                        assert entrants,('RTS without genuine public admission',name,S.T.regs(self),ret)
                        entry=entrants[-1];incoming=entry['AXYP_SP'];now=S.T.regs(self)
                        # The native public wrapper PHP/PHA/TXA/PHA saves
                        # A/X/P. Y is a public result and is compared to the
                        # original typed worker below, never presumed dead.
                        assert(now[0],now[1],now[3],now[4])==(incoming[0],incoming[1],incoming[3],incoming[4]),('Public saved AXP/SP',entry,now)
                        m.abi_public.append(dict(frame=m.frame,entry=entry,AXYP_SP=now,
                            genuine_returnword=ret,after_RTS_SP=(self.sp+2)&255,
                            rejection=bool(m.failure),job=m.ram[1][0x1fcb]))
                return super().step()
        return CPU
    with patch.object(J,'cpu_type',cpu_type),J.fixture(info):
        m=F.menu_start(image,name)
        row,m=F.run_case(m,(1,3,0xdf1f),True,info['cookie'],False)
    rejected=[r for r in m.abi_public if r['rejection']]
    inner=[r for r in m.abi_inner if r['rejection']]
    assert len(rejected)==len(inner)==1,(rejected,inner)
    return dict(candidate_SHA256=H(image),source_SHA256=H(Path(component.__file__).read_bytes()),
        result=row,admissions=m.abi_admissions,public_returns=m.abi_public,inner_returns=m.abi_inner,
        failed_public=rejected[0],failed_inner=inner[0])


def run(a):
    raw=F.ROM.read_bytes();assert H(raw)==F.PIN
    path=a.output/'receipt.json';outer=json.loads(path.read_text())
    assert outer['passed']and not outer['passive'],'Finish both interrupt executions first'
    q=outer.setdefault('public_failure_ABI',dict(passed=False,rows=[]))
    source=H(Path(__file__).read_bytes())
    if q['rows']:assert q['source_SHA256']==source
    q.update(source_SHA256=source,source_only=True,Mesen=False,ROM_files=0,
        candidate_SHA256=outer['candidate_SHA256'],fault=[1,3,0xdf1f])
    def save():path.write_text(json.dumps(outer,indent=2)+'\n')
    save()
    try:
        for name in((a.name,)if a.name else('JAY MCCRAY','STEVE HERMANN')):
            if any(r['name']==name for r in q['rows']):continue
            before=exercise(C.Parent,name);after=exercise(C,name)
            assert after['candidate_SHA256']==outer['candidate_SHA256']
            for kind in('failed_public','failed_inner'):
                assert before[kind]['AXYP_SP']==after[kind]['AXYP_SP'],('Exact original typed failure AXYP/SP',name,kind)
            for field in('genuine_returnword','after_RTS_SP'):
                assert before['failed_public'][field]==after['failed_public'][field]
            assert before['failed_public']['entry']['AXYP_SP']==after['failed_public']['entry']['AXYP_SP']
            q['rows'].append(dict(name=name,parent=before,child=after,
                exact_parent_inner_and_public_AXYP_SP=True,genuine_admission_and_RTS_proved=True))
            save();print('JOINED_FAILURE_ABI',name,after['failed_public']['AXYP_SP'],flush=True)
        q['passed']=len(q['rows'])==2
        q['scope']='Both genuine Menu/Start/Main flavors and actual late verify rejection. Inner C0 required; full public AXYP/SP, actual admission, original returnword and final caller SP match frozen quota parent. The public wrapper restores its saved incoming A/X/P; public Y is compared exactly to parent. No fabricated public/coroutine frame or native timing claim.'
        q.pop('failure',None);save()
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise
    finally:assert F.ROM.read_bytes()==raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--name',choices=('JAY MCCRAY','STEVE HERMANN'));run(p.parse_args())
