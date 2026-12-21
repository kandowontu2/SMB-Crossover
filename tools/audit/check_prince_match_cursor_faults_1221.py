"""Real public-call faults in matched output, including the inline unwind."""
from pathlib import Path
from unittest.mock import patch
import argparse,json,traceback
import study_prince_match_cursor_1221 as C
import music_source_pin_1221 as Input
import check_prince_y_cursor_faults_1221 as F
T,N,W,Base,H=F.T,F.N,F.W,F.Base,F.H


class Bus(F.Bus):
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if(self.cursor_fault and isinstance(at,int)and 0x8000<=at<0x10000
            and self.prince_point==(2,C.program()['labels']['InlineCompare'])):
            tag=self.rawtags[(at-0x8000)//8192]
            if(getattr(self,'cursor_stream',None),tag,at&8191)==self.cursor_fault:
                self.cursor_fault_consumed=dict(stream=self.cursor_stream,bank=tag,offset=at&8191,
                    scalar_R3=self[3],point=self.prince_point)
                self.cursor_fault=None;return value^1
        return value


class CPU(F.CPU):
    def step(self):
        m=self.memory
        if(getattr(m,'cursor_watch',False)and m.rawtags[2]==2 and self.pc==0xc0e2
            and getattr(m,'cursor_fault_consumed',None)
            and m.cursor_fault_consumed['point'][1]==C.program()['labels']['InlineCompare']):
            assert self.y==0
            m.cursor_adapter_result=dict(Y=self.y,R3=m[3],R4=m[4],X=self.x)
        return super().step()


def run(a):
    raw,installed=Input.read();parent=C.Parent.compose(raw);image=C.compose(parent)
    old,new=C.inspect(parent),C.inspect(image);path=a.output/'receipt.json';outer=json.loads(path.read_text())
    targets=outer['whole']['child']['proof']['match_fault_targets'];specs=[]
    for stream in('0','3','1'):
        for key in('first','page_end','last'):
            spec=tuple(targets[stream][key])
            if spec not in specs:specs.append(spec)
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(parent),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes()),rows=[])
    outer['matched_output_faults']=q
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
            for code in(parent,image):
                m=N.fresh(dict(W.Symbols.bundle(),raw=code));F.Old.fields(m);F.watch(m)
                c,row=F.Old.call(m,0xae00);assert c.p&1 and m.cursor_entries==4
                seeds.append(m);cpus.append(c)
            equal(seeds,cpus,'Initial typed constructor')
            for spec in specs:
                pair=[N.fork(m)for m in seeds];failed=[];retry=[];cpus=[]
                for index,m in enumerate(pair):
                    F.Old.fields(m);F.Old.call(m,0xae0a);F.watch(m,spec)
                    try:c,row=F.Old.call(m,0xae00)
                    except AssertionError as error:
                        assert spec[0]==3 and 'Pair opcode'in str(error)and m.cursor_last_regs[-2:]==(188,0x1904)
                        row=dict(zip(('A','X','Y','P','SP','PC'),m.cursor_last_regs))
                        row.update(legacy_terminal=True,error=str(error))
                    else:
                        assert not c.p&1;row['legacy_terminal']=False
                    assert m.cursor_fault_consumed and m.cursor_adapter_result
                    expected=C.program()['labels']['InlineCompare']if index else 0xc0ca
                    assert m.cursor_fault_consumed['point']==(2,expected)
                    assert all(m.ram[b][0x1fe0]==0 for b in(2,3))
                    row.update(fault=m.cursor_fault_consumed,adapter=m.cursor_adapter_result,canonical_R3_R4=[m[3],m[4]])
                    failed.append(row)
                    # Record the genuine caller result before starting any other public call.
                    if index:
                        keys=('A','X','Y','P','SP','canonical_R3_R4')
                        assert all(failed[0][k]==row[k]for k in keys),('Real matched failure ABI counterexample',spec,failed)
                    auth,_=F.Old.call(m,0xaee2);assert not auth.p&1
                    F.Old.fields(m);F.watch(m);c,row=F.Old.call(m,0xae00)
                    assert c.p&1 and m.cursor_entries==4;retry.append(row);cpus.append(c)
                equal(pair,cpus,('Clean retry',spec))
                q['rows'].append(dict(spec=spec,parent_failure=failed[0],child_failure=failed[1],retry=retry,
                    exact_failure_AXYP_SP_and_pointer=True,exact_initialized_retry=True));save()
                print('PRINCE_MATCH_FAULT',spec,'passed',flush=True)
            q.update(passed=True,scope='First/page-end/last reached matched-byte CMP per stream, genuine public C1AE00 failure and caller-restored X; same legacy RAM1 terminal retained. No fabricated frames.')
            save()
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
