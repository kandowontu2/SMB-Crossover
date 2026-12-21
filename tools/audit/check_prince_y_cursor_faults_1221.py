"""Actual Prince output faults through the cursor adapter; one receipt."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,traceback
import study_prince_y_cursor_1221 as C
import music_source_pin_1221 as Input
import qualify_prince_cold_bit_reader_faults_1215 as Old
T,N,W,Base=Old.T,Old.N,Old.W,Old.Base
H=lambda b:sha256(b).hexdigest()

class Bus(Old.Bus):
    cursor_fault=None
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.cursor_fault and isinstance(at,int)and 0x8000<=at<0x10000 and self.prince_point==(2,0xc0ca):
            tag=self.rawtags[(at-0x8000)//8192]
            if(getattr(self,'cursor_stream',None),tag,at&8191)==self.cursor_fault:
                self.cursor_fault_consumed=dict(stream=self.cursor_stream,bank=tag,offset=at&8191,scalar_R3=self[3],point=self.prince_point)
                self.cursor_fault=None;return value^1
        return value

class CPU(Old.CPU):
    cycletime=list(Old.CPU.cycletime)
    cycletime[0xce]=6
    def step(self):
        m=self.memory
        if getattr(m,'cursor_watch',False)and m.rawtags[2]==2 and self.pc==0xc000:
            m.cursor_stream=C.P.ORDER[m.cursor_entries];m.cursor_entries+=1
        if(getattr(m,'cursor_watch',False)and m.rawtags[2]==2 and self.pc==0xc0e0
            and getattr(m,'cursor_fault_consumed',None)):
            assert self.y==0,('Decoder failure Y0',self.y,m[3],m[4])
            m.cursor_adapter_result=dict(Y=self.y,R3=m[3],R4=m[4])
        result=super().step()
        if getattr(m,'cursor_fault_consumed',None):m.cursor_last_regs=(self.a,self.x,self.y,self.p,self.sp,self.pc)
        return result

def watch(m,fault=None):
    m.cursor_watch=True;m.cursor_entries=0;m.cursor_stream=None
    m.cursor_fault=fault;m.cursor_fault_consumed=None;m.cursor_adapter_result=None

def run(a):
    raw,installed=Input.read();image=C.compose(raw);old,new=C.inspect(raw),C.inspect(image)
    path=a.output/'receipt.json';outer=json.loads(path.read_text())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        installed_input_SHA256=installed,source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes()),rows=[])
    outer['output_faults']=q
    def save():path.write_text(json.dumps(outer,indent=2)+'\n')
    save()
    def equal(pair,cpus,label):
        assert all(getattr(cpus[0],v)==getattr(cpus[1],v)for v in('a','x','y','p','sp')),(label,'Public AXYP/SP')
        Base.compare(*pair,old,new)
    try:
        with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),\
             patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Base.Profile.normal_nmi):
            seeds=[];cpus=[]
            for code in(raw,image):
                m=N.fresh(dict(W.Symbols.bundle(),raw=code));Old.fields(m);watch(m)
                c,row=Old.call(m,0xae00);assert c.p&1 and m.cursor_entries==4
                seeds.append(m);cpus.append(c)
            equal(seeds,cpus,'Initial typed constructor')
            cpus=[];warm=[]
            for m in seeds:
                watch(m);c,row=Old.call(m,0xae00)
                assert c.p&1 and m.cursor_entries==0 and row['PPU_reads']==0
                cpus.append(c);warm.append(row)
            equal(seeds,cpus,'Warm constructor');q['warm']=warm;save()
            specs=[(0,3,off)for off in(0,0xff,8158)]+[(3,1,off)for off in(0,0xff,4053)]+[(1,2,off)for off in(0x800,0x8ff,0x1fdf)]
            for spec in specs:
                pair=[N.fork(m)for m in seeds];failed=[];retry=[];cpus=[]
                for m in pair:
                    Old.fields(m);Old.call(m,0xae0a);watch(m,spec)
                    try:c,row=Old.call(m,0xae00)
                    except AssertionError as error:
                        assert spec[0]==3 and 'Pair opcode'in str(error)and m.cursor_last_regs[-2:]==(188,0x1904)
                        row=dict(zip(('A','X','Y','P','SP','PC'),m.cursor_last_regs))
                        row.update(legacy_terminal=True,error=str(error))
                    else:
                        assert not c.p&1;row['legacy_terminal']=False
                    assert m.cursor_fault_consumed
                    assert all(m.ram[b][0x1fe0]==0 for b in(2,3)),(spec,'Header rejection',[m.ram[b][0x1fe0]for b in(2,3)])
                    assert m.cursor_adapter_result
                    row.update(fault=m.cursor_fault_consumed,adapter=m.cursor_adapter_result,canonical_R3_R4=[m[3],m[4]])
                    failed.append(row);auth,_=Old.call(m,0xaee2);assert not auth.p&1
                    Old.fields(m);watch(m);c,row=Old.call(m,0xae00);assert c.p&1 and m.cursor_entries==4
                    retry.append(row);cpus.append(c)
                assert all(failed[0][v]==failed[1][v]for v in('A','X','Y','P','SP','canonical_R3_R4')),(spec,failed)
                equal(pair,cpus,('Clean retry',spec))
                q['rows'].append(dict(spec=spec,parent_failure=failed[0],child_failure=failed[1],retry=retry,
                    exact_failure_AXYP_SP_and_canonical_pointer=True,headers_unpublished_and_auth_rejected=True,
                    exact_initialized_native8WRAM_PPU_maps_after_retry=True));save()
                print('PRINCE_Y_FAULT',spec,'passed',flush=True)
            q.update(passed=True,scope='Public C1AE00/AE0A/AEE2 source API. Nine one-shot output-CMP faults at first,page-end,last of3 cursor streams; original4PLA/CLC and decoder canonical pointer/Y0 retained. RAM1 private-stream failures may reach the explicitly matched existing1904/SP188 legacy terminal: not a repaired fail-closed claim. Warm no-read and fresh public re-invocation retries exact. No arbitrary malformed-stream/native timing claim.')
            save()
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
