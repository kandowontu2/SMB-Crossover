"""Reached interrupts at the new shared offsets, indexed copy and unwind."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from collections import Counter
import argparse,json,traceback
import study_prince_match_cursor_1221 as C
import qualify_prince_match_cursor_1221 as Q
import qualify_prince_byte_restore_isr_1215 as R
import music_source_pin_1221 as Input

Base,Cold,T,H=Q.Base,Q.Cold,Q.T,Q.H


class StopFault(Exception):pass


class TimedISR(R.IsrCPU):
    cycletime=list(R.IsrCPU.cycletime)
    cycletime[0xce]=6


def run(a):
    raw,installed=Input.read();parent=C.Parent.compose(raw);image=C.compose(parent)
    path=a.output/'receipt.json';outer=json.loads(path.read_text());key='matched_failure_ISR'if a.fault else'matched_ISR'
    labels=C.program()['labels'];target=tuple(outer['whole']['child']['proof']['match_fault_targets']['0']['page_end'])
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes()),cuts=[])
    outer[key]=q;reached=set();counts=Counter();minimum=255
    def save():
        q.update(reached_cuts=len(q['cuts']),actual_busy_NMIs=4*len(q['cuts']),masked_IRQ_checks=4*len(q['cuts']),
            minimum_SP=minimum,role_counts=dict(counts))
        path.write_text(json.dumps(outer,indent=2)+'\n')
    class Bus(R.Bus):
        match_fault_consumed=False
        def __getitem__(self,at):
            value=super().__getitem__(at);mon=Cold.monitor
            if(a.fault and not self.prince_isr and not self.match_fault_consumed and mon and mon.active
                and isinstance(at,int)and 0x8000<=at<0x10000
                and self.prince_point==(2,labels['InlineCompare'])
                and(mon.active['index'],self.rawtags[(at-0x8000)//8192],at&8191)==target):
                self.match_fault_consumed=True;return value^1
            return value
    class Capture(Q.YQ.TimedCPU):
        def step(self):
            nonlocal minimum
            m=self.memory;mon=Cold.monitor;point=T.point(self);role=None;state=None
            if mon and mon.active and mon.active['index']!=2 and m.rawtags[2]==2:
                phase=mon.active['index'];pc=self.pc
                if 0xc26a<=pc<0xc26a+C.program()['extra_used']:
                    role='new_helper'
                    back=m[labels['Back']+1]+256*m[labels['Back']+2]
                    left=m[labels['MatchLeft']]
                    state=(self.x==0,self.x==1,left==1,self.y==0,self.y==255,
                        (back&255)+self.x>255,self.sp,self.p&1)
                if pc==labels['Match']or labels['Long']<=pc<0xc0a9:
                    role='entry_carry';state=(self.sp,self.p&1)
                if a.fault and m.match_fault_consumed and 0xc0e2<=pc<=0xc0e5:
                    role='two_PLA_unwind';state=(self.sp,self.y)
                if role:
                    k=(role,phase,pc,state)
                    if k not in reached:
                        reached.add(k);view,row=R.probe(self,0)
                        for variant in(1,2):
                            other,details=R.probe(self,variant)
                            assert view==other and row==details,('New helper actual NMI AX/C/V',k,variant)
                        changed=SimpleNamespace(memory=m,pc=pc,a=self.a^0x5a,x=self.x^0x55,
                            y=self.y^0x55,p=self.p^0x41,sp=self.sp)
                        other,details=R.probe(changed,0)
                        assert view==other and row==details,('New helper actual NMI indexed X/Y',k)
                        minimum=min(minimum,row['minimum_SP']);counts[role]+=1
                        q['cuts'].append(dict(role=role,stream=phase,PC=pc,state=state,X=self.x,Y=self.y,**row))
                        if len(q['cuts'])%200==0:save();print('PRINCE_MATCH_ISR_CUTS',len(q['cuts']),dict(counts),flush=True)
            failed_rts=a.fault and m.match_fault_consumed and point==(2,0xc0e5)
            result=super().step()
            if failed_rts:
                assert not self.p&1 and self.y==0
                q['failed_RTS']=dict(AXYP_SP=T.regs(self),canonical_R3_R4=[m[3],m[4]])
                raise StopFault()
            return result
    save()
    try:
        with patch.object(R,'IsrCPU',TimedISR),patch.object(Base,'CPU',Capture),patch.object(Base,'Bus',Bus),\
            patch.object(Base,'Transport',C.Parent.Parent.I.Transport),patch.object(Base.Change,'inspect',C.inspect),\
            patch.object(Cold.C,'compatibility',C.Parent.Codec.Build.compatibility):
            try:model,row=Base.cold(image)
            except StopFault:
                assert a.fault;q['stopped_after_genuine_failure_RTS']=True
            else:
                assert not a.fault;q['full_cold']=row
        if a.fault:
            assert counts['two_PLA_unwind']==4 and q['stopped_after_genuine_failure_RTS']
            assert {r['PC']for r in q['cuts']}>=set(range(labels['MatchFailed'],labels['MatchFailed']+7,2))-{labels['MatchFailed']+6}
        else:assert {r['stream']for r in q['cuts']if r['role']=='new_helper'}=={0,1,3}
        q.update(passed=True,scope='Actual initialized menu/Start cold reached helper/entry and genuine two-PLA failure path. Four actual foreground AX/Y/C/V classes, live stack including PHP,33SMC,all actor/native/audioRAM,maps,CHR,PPU state exact under busy NMI/RTI. Actual I1 masks hardware IRQ; no unmasked IRQ/native cadence claim.')
        save();print('PRINCE_MATCH_ISR_PASSED',key,len(q['cuts']),dict(counts),flush=True)
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--fault',action='store_true');run(p.parse_args())
