"""Joined Jay/Steve genuine fault/retry and warm/foreign source qualification.

Uses real Menu/Start/Main/ContinueGame stacks and the actual returning NMI.
No fabricated coroutine frames, logical Pump callback, emulator or ROM output.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from contextlib import contextmanager
import argparse,importlib,inspect,json,traceback
import check_jay_cooperative_failures_1215 as F
import check_jay_cooperative_lifecycle_1215 as Life

H=lambda b:sha256(b).hexdigest()
S=F.S
SPECS=[(phase,bank,address)for phase in(0,1)for bank,address in
    ((2,0xc100),(2,0xc1ee),(2,0xc500),(3,0xdf1f))]
SPECS=[(0,2,0xc100),(1,3,0xdf1f)]+[s for s in SPECS if s not in((0,2,0xc100),(1,3,0xdf1f))]

def clone(function,changes=(),extra=None):
    source=inspect.getsource(function)
    for before,after in changes:
        assert source.count(before)==1,before
        source=source.replace(before,after)
    scope=dict(function.__globals__);scope.update(extra or {})
    exec(compile(source,__file__+'::'+function.__name__,'exec'),scope)
    return scope[function.__name__]

def cpu_type(info):
    labels=info['labels']
    def current_instruction(m,label):
        at=labels[label]-0xb800
        return bytes(m.ram[1][at+0x1800:at+0x1808])==info['header'][at:at+8]
    class CPU(S.Current.CPU):
        def step(self):
            m=self.memory
            if not isinstance(m,F.Bus):return super().step()
            tag=m.rawtags[(self.pc-0x8000)//8192]if self.pc>=0x8000 else-1
            m.access_point=(tag,self.pc)
            if tag==1:
                if self.pc==labels['Entry'] and current_instruction(m,'Entry'):m.jay_active=True
                if self.pc==labels['DecodePass'] and current_instruction(m,'DecodePass') and m.ram[1][labels['ComparePass']&8191]==0:
                    m.joined_streams=[bytearray(),bytearray()]
                if self.pc==labels['PutByte'] and current_instruction(m,'PutByte') and m.fault:
                    put=labels['PutByte']&8191;phase_at=labels['ComparePass']&8191
                    code=m.ram[1]
                    assert code[put]==0xae and code[put+1]+256*code[put+2]==labels['ComparePass']
                    assert code[put+3]==0xd0 and code[put+5:put+7]==b'\x91\x03'
                    phase=code[phase_at];assert phase in(0,1)
                    target=m[3]+256*m[4]
                    if(phase,m.rawtags[2],target)==m.fault:
                        self.a^=1;m.consumed=True;m.fault=None
                if self.pc==labels['PutByte'] and current_instruction(m,'PutByte'):
                    phase=m.ram[1][labels['ComparePass']&8191]
                    m.joined_streams[phase].append(self.a)
                if self.pc==labels['Complete'] and current_instruction(m,'Complete'):
                    m.completions+=1
                    if m.consumed and not self.p&1:
                        m.failure=dict(frame=m.frame,PC=self.pc,carry=0,job_before=m.ram[1][0x1fcb])
                    if self.p&1:
                        assert m.joined_streams==[info['decoded'],info['decoded']],'Successful current decode differs'
                        m.joined_success_SHA256=H(m.joined_streams[0])
                if self.pc==labels['Resume'] and current_instruction(m,'Resume'):
                    m.resumes+=1
                    if m.failure:
                        m.stale=dict(frame=m.frame,job=m.ram[1][0x1fcb],headers=[m.ram[b][0x1fe0]for b in(1,2,3)])
                        raise F.StopStale(m.stale)
            try:return super().step()
            finally:m.access_point=None
    return CPU

@contextmanager
def fixture(info):
    ready=clone(F.ready,[('range(650)','range(1600)')])
    run_case=clone(F.run_case,[('range(400)','range(1600)')],dict(ready=ready))
    foreign=clone(Life.foreign_ready,[('range(650)','range(1600)')])
    # B840..<B850 is now executable prefix, not an old-key census target.
    # No key-reader claim is inherited from the historical harness.
    with patch.object(F,'CPU',cpu_type(info)),patch.object(F,'ready',ready),\
        patch.object(F,'run_case',run_case),patch.object(F.Bus,'original_key',None),\
        patch.object(Life,'foreign_ready',foreign),F.context():
        yield

def lifecycle(image,info,name):
    exercise=clone(Life.exercise,[("cookie = F.Portrait.current.packet.P.carrier(image)[0x3A5:0x3B5]",
        "cookie = current_cookie")],dict(current_cookie=info['cookie']))
    row=exercise(image,name,True)
    row.pop('old_key_read_census',None)
    row['warm'].pop('old_key_reads_added',None)
    row['source_profile_fixture_only']=True
    return row

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--component',default='study_jay_bg11_current_1215');p.add_argument('--limit',type=int,default=0)
    p.add_argument('--bind-only',action='store_true')
    p.add_argument('--lifecycle',action='store_true');a=p.parse_args()
    component=importlib.import_module(a.component)
    raw=F.ROM.read_bytes();assert H(raw)==F.PIN
    image=component.compose(raw);_,_,info=component.reference()
    assert component.inverse(image,raw)==raw
    labels=info['labels'];cookie=info['cookie']
    assert bytes(info['header'][labels['Expected']-0xb800:labels['Expected']-0xb800+16])==cookie
    path=a.output/'receipt.json';q=json.loads(path.read_text())if path.exists()else dict(rows=[],lifecycle=[])
    source_sha=H(Path(__file__).read_bytes());component_sha=H(Path(component.__file__).read_bytes())
    if q.get('candidate_SHA256'):
        assert(q['candidate_SHA256'],q['component_SHA256'])==(H(image),component_sha),'Frozen candidate changed; do not reuse evidence'
        if q['rows'] or q['lifecycle']:
            assert q['source_SHA256']==source_sha,'Frozen execution harness changed; review existing evidence before resume'
    q.update(passed=False,source_only=True,Mesen=False,ROM_files=0,installable=False,native_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=source_sha,
        component=a.component,component_SHA256=component_sha,cookie=cookie.hex(),labels=labels,
        fixture_SHA256=H(Path(F.__file__).read_bytes()),lifecycle_fixture_SHA256=H(Path(Life.__file__).read_bytes()),
        failure_bound_Main_updates=1600,retry_bound_Main_updates=1600,foreign_bound_Main_updates=1600,
        logical_producer_callback=False,real_Menu_Start_Main_ContinueGame_stacks=True)
    def save():
        a.output.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(q,indent=2)+'\n')
    save();completed=0
    if a.bind_only:
        print('JOINED_FAULT_BOUND',H(image),labels['PutByte'],labels['ComparePass'],flush=True)
        return
    try:
        with fixture(info):
            for name in('JAY MCCRAY','STEVE HERMANN'):
                todo=[spec for spec in SPECS if not any(row['name']==name and row['fault']==list(spec)for row in q['rows'])]
                if todo:
                    seed=F.menu_start(image,name)
                    for spec in todo:
                        row,memory=F.run_case(seed,spec,True,cookie,True)
                        row['retry']['both_decoded_passes_exact_SHA256']=memory.joined_success_SHA256
                        q['rows'].append(dict(name=name,fault=list(spec),result=row));save();completed+=1
                        print('JOINED_FAULT',name,spec,'retry',row['retry']['frames'],flush=True)
                        if a.limit and completed>=a.limit:return
            if a.lifecycle:
                for name in('JAY MCCRAY','STEVE HERMANN'):
                    if any(row['name']==name for row in q['lifecycle']):continue
                    q['lifecycle'].append(lifecycle(image,info,name));save()
                    print('JOINED_LIFECYCLE',name,'passed',flush=True)
        q['fault_matrix_passed']=len(q['rows'])==16
        q['lifecycle_passed']=len(q['lifecycle'])==2
        q['passed']=q['fault_matrix_passed']and q['lifecycle_passed']
        q.pop('failure',None);save()
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());save();raise
    finally:assert F.ROM.read_bytes()==raw

if __name__=='__main__':main()
