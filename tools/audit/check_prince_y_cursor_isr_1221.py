"""Reached real busy-NMI cuts of Prince's cursor and failure unwind."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from types import SimpleNamespace
from collections import Counter
import argparse,json,traceback
import music_source_pin_1221 as Input
import study_prince_y_cursor_1221 as C
import qualify_prince_y_cursor_1221 as Q
import qualify_prince_byte_restore_isr_1215 as R
Base,Cold,T=Q.Base,Q.Cold,Q.T
H=lambda b:sha256(b).hexdigest()

class StopFault(Exception):pass

class TimedISR(R.IsrCPU):
    cycletime=list(R.IsrCPU.cycletime)
    cycletime[0xce]=6

def run(a):
    raw,installed=Input.read();image=C.compose(raw);path=a.output/'receipt.json'
    outer=json.loads(path.read_text());key='failure_ISR'if a.fault else'ISR'
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,candidate_SHA256=H(image),
        installed_input_SHA256=installed,source_SHA256=H(Path(__file__).read_bytes()),
        composer_SHA256=H(Path(C.__file__).read_bytes()),cuts=[])
    outer[key]=q;reached=set();counts=Counter();minimum=255;setup_calls=0
    def save():
        q.update(reached_cuts=len(q['cuts']),actual_busy_NMIs=4*len(q['cuts']),masked_IRQ_checks=4*len(q['cuts']),
            minimum_SP=minimum,role_counts=dict(counts),Setup_calls=setup_calls)
        path.write_text(json.dumps(outer,indent=2)+'\n')
    class Bus(R.Bus):
        cursor_fault_consumed=False
        def __getitem__(self,at):
            value=super().__getitem__(at);mon=Cold.monitor
            if(a.fault and not self.prince_isr and not self.cursor_fault_consumed and mon and mon.active
                and mon.active['index']==0 and isinstance(at,int)and 0x8000<=at<0xc000
                and self.prince_point==(2,0xc0ca)and self.rawtags[1]==3 and at&8191==255):
                self.cursor_fault_consumed=True;return value^1
            return value
    class Capture(Q.TimedCPU):
        def step(self):
            nonlocal minimum,setup_calls
            m=self.memory;mon=Cold.monitor;point=T.point(self);role=None
            phase=None;state=None
            if mon and m.rawtags[2]==2:
                if mon.active:
                    phase=mon.active['index']
                    if phase!=2 and self.pc==C.program()['labels']['Setup']:setup_calls+=1
                    if 0xc000<=self.pc<0xc0fe:role='cursor'if phase!=2 else'restored'
                    if 0xc26a<=self.pc<0xc2ba:
                        assert phase!=2,'Retired temporary helper executed during final state'
                        role='helper'
                    state=(self.y in(0,255),self.y==0,self.y==255,m.ram[2][0xe6]==0,self.sp)
                elif len(mon.completed)<4 and 0xc100<=self.pc<0xc215:
                    phase=m.ram[2][R.Mount.CONFIG_INDEX&8191];role='worker'
                    state=(m.ram[2][R.Mount.DATA_OP&8191],self.sp)
                if a.fault and m.cursor_fault_consumed and(0xc0d4<=self.pc<0xc0db or 0xc0e0<=self.pc<0xc0e6):
                    role='fault_adapter_or_unwind';phase=mon.active['index'];state=(self.y,self.sp)
            if role:
                k=(role,phase,self.pc,state)
                if k not in reached:
                    reached.add(k)
                    view,row=R.probe(self,0)
                    for variant in(1,2):
                        other,details=R.probe(self,variant)
                        assert view==other and row==details,('Actual NMI AX/C/V independence',k,variant)
                    changed=SimpleNamespace(memory=m,pc=self.pc,a=self.a^0x5a,x=self.x^0x10,
                        y=self.y^0x55,p=self.p^0x41,sp=self.sp)
                    other,details=R.probe(changed,0)
                    assert view==other and row==details,('Actual NMI Y-cursor independence',k)
                    minimum=min(minimum,row['minimum_SP']);counts[role]+=1
                    q['cuts'].append(dict(role=role,stream=phase,PC=self.pc,state=state,foreground_Y=self.y,**row))
                    if len(q['cuts'])%200==0:save();print('PRINCE_Y_ISR_CUTS',len(q['cuts']),dict(counts),flush=True)
            failed_rts=a.fault and m.cursor_fault_consumed and point==(2,0xc0e5)
            result=super().step()
            if failed_rts:
                assert not self.p&1 and self.y==0
                q['failed_RTS']=dict(AXYP_SP=T.regs(self),canonical_R3_R4=[m[3],m[4]])
                raise StopFault()
            return result
    save()
    try:
        with patch.object(R,'IsrCPU',TimedISR),patch.object(Base,'CPU',Capture),patch.object(Base,'Bus',Bus),\
            patch.object(Base,'Transport',C.Parent.I.Transport),patch.object(Base.Change,'inspect',C.inspect),\
            patch.object(Cold.C,'compatibility',C.Parent.parent.parent.codec.Build.compatibility):
            try:model,row=Base.cold(image)
            except StopFault:
                assert a.fault;q['stopped_after_genuine_failure_RTS']=True
            else:
                assert not a.fault;q['full_cold']=row
        if a.fault:assert counts['fault_adapter_or_unwind']>=9 and q.get('stopped_after_genuine_failure_RTS')
        else:
            assert all(counts[k]>10 for k in('cursor','helper','restored','worker'))
            assert {r['stream']for r in q['cuts']if r['role']=='helper'}=={0,1,3}
        q.update(passed=True,scope='Real initialized menu/Start cold context. Four foreground AX/Y/C/V classes per reached instruction/state class; actual busy NMI/RTI exact live registers,stack,33SMC,ZP03/04,all actor/music/native output,maps,CHR,PPU cursor/buffer. Actual I1 hardware IRQ masked. Failure mode stops only after genuine4PLA/CLC/RTS, no fabricated return frame. No native cadence/unmaskedIRQ claim.')
        save();print('PRINCE_Y_ISR_PASSED',key,len(q['cuts']),dict(counts),flush=True)
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--fault',action='store_true');run(p.parse_args())
