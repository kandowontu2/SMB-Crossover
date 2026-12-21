"""Follow genuine rejection for400 Main/NMIs without retry or timer changes.

Append a separate terminal namespace; retain the frozen16-case matrix.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter,deque
from unittest.mock import patch
import argparse,json,traceback
import check_jay_joined_failures_1215 as J
import qualify_jay_mount_marker4_1215 as M
F,S=J.F,J.S
H=lambda b:sha256(b).hexdigest()

def exercise(image,info,kind):
    spec='fifth-store'if kind=='marker4-partial'else'initial'
    expected=2 if spec=='fifth-store'else 0 if kind=='installed-initial'else 4
    region=info['header'][info['labels']['Blocks']-0xb800:info['labels']['Blocks']-0xb800+88]
    extents=[]
    for at in range(0,88,4):
        lo,packed,nlo,nhi=region[at:at+4];start=((packed&31)<<8)|lo
        extents.append((packed>>5,start,start+nlo+256*nhi))
    recent=deque(maxlen=24);modes=[];code=Counter();memory=None
    updates=stage_updates=0;first_stage=None
    original_step=F.step;original_cpu=J.cpu_type
    def status(m):
        return tuple(F.N.get(m,k)for k in('OperMode','OperMode_Task','ScreenRoutineTask','GameEngineSubroutine'))
    def cpu_type(info):
        base=original_cpu(info)
        class CPU(base):
            def step(self):
                m=self.memory
                if getattr(m,'marker4_fault',None):
                    point=S.T.point(self);recent.append(point);tag,pc=point
                    if tag in(1,2,3):
                        code[point]+=1
                        if any(tag==bank and lo<=pc&8191<hi for bank,lo,hi in extents):
                            assert all(m.ram[b][0x1fe0]!=0 for b in(1,2,3)),('Unverified actor-output execution',point,status(m),F.headers(m))
                return super().step()
        return CPU
    def step(m):
        nonlocal memory,updates,stage_updates,first_stage
        memory=m;before=bool(getattr(m,'marker4_fault',None))
        was_stage=status(m)[0:2]==(1,3)and status(m)[3]==8
        original_step(m)
        if before:
            updates+=1;current=status(m)
            if not modes or modes[-1]['modes']!=list(current):
                modes.append(dict(after_rejection_updates=updates,modes=list(current),job=m.ram[1][0x1fcb]))
            if was_stage:
                stage_updates+=1
                if first_stage is None:first_stage=updates
    trial=J.clone(M.mount_fault,[
        ("expected=4 if spec=='initial'else 2",'expected=expected_job'),
        ('for _ in range(16):F.step(m)','for _ in range(400):F.step(m)'),
        ('after_16_actual_Main_NMI_updates','after_400_actual_Main_NMI_updates'),
    ],dict(expected_job=expected))
    q=dict(kind=kind,spec=spec,candidate_SHA256=H(image),passed=False,
        no_manual_retry_or_mode_timer_change=True,actor_output_extents=extents)
    try:
        with patch.object(F,'step',step),patch.object(J,'cpu_type',cpu_type):
            q['result']=trial(image,info,'JAY MCCRAY',spec,False)
        q['passed']=True
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc())
    q.update(actual_post_rejection_Main_updates=updates,mode_transitions=modes,
        first_stage_update=first_stage,stage_updates=stage_updates,
        recent_instruction_points=list(recent),actor_window_executed_heads=[[tag,pc,n]for(tag,pc),n in code.items()])
    if memory is not None:q['final']=dict(modes=status(memory),job=memory.ram[1][0x1fcb],headers=F.headers(memory),frame=memory.frame)
    return q

def run(a):
    raw=F.ROM.read_bytes();assert H(raw)==F.PIN
    image=M.C.compose(raw);_,_,info=M.C.reference()
    path=a.output/'receipt.json';outer=json.loads(path.read_text());assert outer['passed']
    q=outer.setdefault('extended_failure_terminal',dict(passed=False,rows=[]));source=H(Path(__file__).read_bytes())
    if q['rows']:assert q['source_SHA256']==source
    q.update(source_SHA256=source,source_only=True,Mesen=False,ROM_files=0,
        component_SHA256=H(Path(M.C.__file__).read_bytes()),mount_fixture_SHA256=H(Path(M.__file__).read_bytes()),
        installed_SHA256=H(raw),candidate_SHA256=H(image),post_rejection_bound=400)
    for kind in((a.kind,)if a.kind else('marker4-partial','marker4-initial','installed-initial')):
        if any(row['kind']==kind for row in q['rows']):continue
        row=exercise(raw if kind=='installed-initial'else image,info,kind);q['rows'].append(row)
        q['passed']=len(q['rows'])==3 and all(r['passed']for r in q['rows'])
        path.write_text(json.dumps(outer,indent=2)+'\n')
        print('EXTENDED_FAILURE_TERMINAL',kind,row['passed'],row['actual_post_rejection_Main_updates'],row['stage_updates'],row.get('failure',{}).get('error'),flush=True)
    assert F.ROM.read_bytes()==raw

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--kind',choices=('marker4-partial','marker4-initial','installed-initial'));run(p.parse_args())
