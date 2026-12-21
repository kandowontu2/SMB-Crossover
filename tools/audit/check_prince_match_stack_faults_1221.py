"""Actual common-tail entry/cleanup and public fault ABI of the match revision."""
from pathlib import Path
from unittest.mock import patch
import argparse,json,traceback
import study_prince_match_stack_1221 as C
import music_source_pin_1221 as Input
import check_prince_y_cursor_faults_1221 as F
T,N,W,Base,H=F.T,F.N,F.W,F.Base,F.H


class Bus(F.Bus):
    def __init__(self,*args,**kwargs):
        self.match_retired=set();self.match_instruction=None;super().__init__(*args,**kwargs)
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if(self.match_instruction and isinstance(at,int)and at in self.match_retired):
            pc,sp=self.match_instruction
            assert at>0x100+sp,('Inactive failure stack read before rewrite',at,pc,sp)
        if(self.cursor_fault and isinstance(at,int)and 0x8000<=at<0x10000
            and self.prince_point==(2,C.program()['labels']['InlineCompare'])):
            tag=self.rawtags[(at-0x8000)//8192]
            if(getattr(self,'cursor_stream',None),tag,at&8191)==self.cursor_fault:
                self.cursor_fault_consumed=dict(stream=self.cursor_stream,bank=tag,offset=at&8191,
                    scalar_R3=self[3],point=self.prince_point)
                self.cursor_fault=None;return value^1
        return value
    def __setitem__(self,at,value):
        if isinstance(at,int):self.match_retired.discard(at)
        return super().__setitem__(at,value)


class CPU(F.CPU):
    def step(self):
        m=self.memory;pc=self.pc;labels=C.program()['labels']
        active=getattr(m,'cursor_watch',False)and m.rawtags[2]==2
        revised=active and m[0xc0e1]==0xaa
        if revised:
            if pc==labels['SaveMatchX']:
                m.match_frame=dict(X=self.x,SP=self.sp,slot=0x100+self.sp)
            if pc==labels['RestoreMatchX']+2:
                frame=m.match_frame
                assert(self.x,self.sp)==(frame['X'],frame['SP'])
                m.match_retired.add(frame['slot']);m.match_frame=None
            if pc==0xc0c8:
                m.match_put=dict(X=self.x,SP=self.sp,
                    genuine_return_word=m[0x101+self.sp]+256*m[0x102+self.sp])
            if pc==labels['MatchFailed']:
                frame=m.match_frame;assert self.sp==frame['SP']-1
                m.match_failed=dict(kind='inline',X=frame['X'],decoder_SP=frame['SP'],
                    common_SP=self.sp,put_return=None)
            if pc==0xc0d4:
                entry=m.match_put;assert self.sp==entry['SP']and self.x==entry['X']
                m.match_failed=dict(kind='ordinary',X=entry['X'],decoder_SP=entry['SP']+2,
                    common_SP=entry['SP']+1,put_return=entry['genuine_return_word'])
            if pc==0xc0da:
                entry=m.match_put;assert self.sp==entry['SP']+2
                m.match_retired.update((0x101+entry['SP'],0x102+entry['SP']))
            if pc==0xc0e0 and getattr(m,'cursor_fault_consumed',None):
                frame=m.match_failed
                assert self.sp==frame['common_SP']and m[0x101+self.sp]==frame['X']
                m.match_tail_entry=dict(**frame,top_saved_X=m[0x101+self.sp],
                    decoder_return_word=m[0x102+self.sp]+256*m[0x103+self.sp])
            if pc==0xc0e1 and getattr(m,'cursor_fault_consumed',None):
                m.match_retired.add(0x100+self.sp)
            if pc==0xc0e2 and getattr(m,'cursor_fault_consumed',None):
                assert self.x==m.match_failed['X']
            if pc==0xc0e5 and getattr(m,'cursor_fault_consumed',None):
                assert self.sp==m.match_failed['decoder_SP']+2
        if active and pc==0xc0e5 and getattr(m,'cursor_fault_consumed',None):
            m.match_before_RTS=dict(A=self.a,X=self.x,Y=self.y,P=self.p,SP=self.sp,
                remaining_genuine_return_word=m[0x101+self.sp]+256*m[0x102+self.sp])
        m.match_instruction=(pc,self.sp)
        try:return super().step()
        finally:m.match_instruction=None


def watch(m,index,spec=None):
    F.watch(m,spec);m.match_retired=set();m.match_instruction=None;m.match_frame=None
    m.match_failed=None;m.match_put=None;m.match_tail_entry=None;m.match_before_RTS=None


def run(a):
    raw,installed=Input.read();parent=C.Parent.compose(raw);image=C.compose(parent)
    old,new=C.inspect(parent),C.inspect(image);path=a.output/'receipt.json';outer=json.loads(path.read_text())
    revision=outer['stack_revision'];key=a.kind+'_output_faults'
    if a.kind=='matched':
        targets=revision['whole']['child']['proof']['match_fault_targets'];specs=[]
        for stream in('0','3','1'):
            for name in('first','page_end','last'):
                spec=tuple(targets[stream][name])
                if spec not in specs:specs.append(spec)
    else:
        specs=[(0,3,n)for n in(0,255,8158)]+[(3,1,n)for n in(0,255,4053)]+[(1,2,n)for n in(0x800,0x8ff,0x1fdf)]
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(parent),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes()),rows=[])
    revision[key]=q
    def save():path.write_text(json.dumps(outer,indent=2)+'\n')
    save()
    def equal(pair,cpus,label):
        assert all(getattr(cpus[0],v)==getattr(cpus[1],v)for v in('a','x','y','p','sp')),(label,'Public AXYP/SP')
        Base.compare(*pair,old,new)
    try:
        with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),\
            patch.object(F,'C',C),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
            patch.object(T.B.Profile,'normal_nmi',Base.Profile.normal_nmi):
            seeds=[];cpus=[]
            for index,code in enumerate((parent,image)):
                m=N.fresh(dict(W.Symbols.bundle(),raw=code));F.Old.fields(m);watch(m,index)
                c,row=F.Old.call(m,0xae00);assert c.p&1 and m.cursor_entries==4
                seeds.append(m);cpus.append(c)
            equal(seeds,cpus,'Initial typed constructor')
            for spec in specs:
                pair=[N.fork(m)for m in seeds];failed=[];retry=[];cpus=[];live=[]
                for index,m in enumerate(pair):
                    F.Old.fields(m);F.Old.call(m,0xae0a);watch(m,index,spec)
                    try:c,row=F.Old.call(m,0xae00)
                    except AssertionError as error:
                        assert spec[0]==3 and 'Pair opcode'in str(error)and m.cursor_last_regs[-2:]==(188,0x1904)
                        row=dict(zip(('A','X','Y','P','SP','PC'),m.cursor_last_regs));row.update(legacy_terminal=True,error=str(error))
                    else:assert not c.p&1;row['legacy_terminal']=False
                    assert m.cursor_fault_consumed and m.cursor_adapter_result and m.match_before_RTS
                    if index and a.kind=='matched':assert m.cursor_fault_consumed['point']==(2,C.program()['labels']['InlineCompare'])
                    assert all(m.ram[b][0x1fe0]==0 for b in(2,3))
                    row.update(fault=m.cursor_fault_consumed,adapter=m.cursor_adapter_result,canonical_R3_R4=[m[3],m[4]],
                        genuine_before_RTS=m.match_before_RTS,revised_common_entry=m.match_tail_entry)
                    live.append([m[at]for at in range(0x101+row['SP'],0x200)])
                    failed.append(row)
                    if index:
                        keys=('A','X','Y','P','SP','canonical_R3_R4','genuine_before_RTS')
                        assert all(failed[0][k]==row[k]for k in keys),('Real revised failure ABI counterexample',spec,failed)
                        assert live[0]==live[1],('Real failure live cleanup frames',spec)
                    auth,_=F.Old.call(m,0xaee2);assert not auth.p&1
                    F.Old.fields(m);watch(m,index);c,row=F.Old.call(m,0xae00)
                    assert c.p&1 and m.cursor_entries==4;retry.append(row);cpus.append(c)
                equal(pair,cpus,('Clean retry',spec))
                q['rows'].append(dict(spec=spec,parent_failure=failed[0],child_failure=failed[1],retry=retry,
                    exact_failure_AXYP_SP_pointer_live_stack_and_RTS_frame=True,
                    inactive_retired_stack_never_read_before_rewrite=True,exact_initialized_retry=True));save()
                print('PRINCE_MATCH_STACK_FAULT',a.kind,spec,'passed',flush=True)
            q.update(passed=True,scope='Actual C1AE00 failure, both common-tail admission classes and genuine decoder/outer return frames. Same legacy RAM1 terminal and exact X retained; retired saved-X/discarded-Put stack slots not read before rewrite. Fresh public retry exact.')
            save()
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--kind',choices=('matched','ordinary'),default='matched');run(p.parse_args())
