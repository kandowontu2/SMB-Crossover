"""Genuine menu/Start clear callers and reached interrupts; one receipt."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from collections import Counter
import argparse,json,traceback
import study_shared_lives_clear_pairs_1221 as C
import music_source_pin_1221 as Pin
import audit_lives_portraits_1214 as L
import qualify_lives_portrait_isr_1214 as ISR

T,H=L.T,C.H


def view(m,sp):
    return H(T.peek(m,0,0x100)+T.peek(m,0x145,0x17b)+T.peek(m,0x101+sp,0x8000)),\
        tuple(H(bytes(bank))for bank in m.ram),tuple(m.rawtags),m.upper,tuple(m.chr_latches),\
        H(bytes(m.vram)),m.ppuctrl,m.ppu_addr,m.toggle,m.buffer,tuple(m.joint_io_writes)


def interrupt(original,kind):
    captured=[];clone=ISR.clone
    def keep(model):
        copied=clone(model);captured.append(copied);return copied
    with patch.object(ISR,'clone',keep):result=ISR.probe(original,kind)
    assert len(captured)==1;after=captured[0];before=original.memory
    for low,high in((0x6005,0x6006),(0x6007,0x6051),(0x6871,0x68d4)):
        assert T.peek(before,low,high)==T.peek(after,low,high),('IRQ/NMI touched partial clear',kind,low)
    if result['masked']:
        cpu=T.N.NesMPU(memory=after,pc=original.pc)
        cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=original.a,original.x,original.y,original.p,original.sp
        regs=T.regs(cpu);cycles=cpu.processorCycles;cpu.irq()
        assert T.regs(cpu)==regs and cpu.processorCycles==cycles
        result['hardware_mask_checked']=True
    return result,view(after,original.sp)


def observe(raw,name,probe=False):
    calls=[];cuts=[];reached=set();counts=Counter();recorder=L.recorder
    def wrap(base):
        Parent=recorder(base)
        class CPU(Parent):
            def step(self):
                m=self.memory;pending=getattr(m,'clear_call',None)
                if pending and(self.pc,self.sp)==pending['return']:
                    pending.update(exit_AXYP_SP=T.regs(self),cycles=self.processorCycles-pending['start_cycles'],
                        final_R3_R4=[m[3],m[4]],live_stack_SHA256=H(T.peek(m,0x101+self.sp,0x200)))
                    pending.pop('return');pending.pop('start_cycles');calls.append(pending);m.clear_call=None
                if m.rawtags[1]==0x8a and self.pc==0xa240:
                    assert not getattr(m,'clear_call',None)
                    ret=(m[0x101+self.sp]+256*m[0x102+self.sp]+1)&65535
                    m.clear_call=dict(entry_AXYP_SP=T.regs(self),entry_R3_R4=[m[3],m[4]],
                        low_bank=m.low_bank,mode=m[0x771],task=m[0x773],screen=m[0x73f],
                        NmiDisable=T.N.get(m,'NmiDisable'),start_cycles=self.processorCycles,
                        **{'return':(ret,self.sp+2)})
                    assert m.low_bank==0,'Actual shared clear targets native RAM0'
                if probe and m.rawtags[1]==0x8a and 0xa240<=self.pc<0xa264:
                    key=(self.pc,self.y in(0,0xb6,0x9d,0xfe,0xff),self.y==0xff,self.sp,m[0x771])
                    if key not in reached:
                        reached.add(key)
                        assert T.N.get(m,'NmiDisable')==255,('Actual clear nonbusy interrupt context',T.regs(self))
                        row=dict(PC=self.pc,Y=self.y,X=self.x,SP=self.sp)
                        for kind in('IRQ','NMI'):
                            result,persistent=interrupt(self,kind)
                            changed=SimpleNamespace(memory=m,pc=self.pc,a=self.a^0x5a,x=self.x^0x55,
                                y=self.y^0x55,p=self.p^0x41,sp=self.sp)
                            other,other_state=interrupt(changed,kind)
                            assert result==other and persistent==other_state,('Actual clear ISR AX/Y/C/V dependence',kind,key)
                            counts[kind+'_masked'if result['masked']else kind]+=2
                            row[kind]=result
                        cuts.append(row)
                return super().step()
        return CPU
    with patch.object(L,'recorder',wrap):result=L.observe(raw,name)
    assert calls,('No genuine shared clear',name)
    return dict(calls=calls,pixels=result['pixels'],after_first_normal_NMI=result['after_first_normal_NMI'],
        actual_lives=result['actual_lives'],cuts=cuts,interrupt_counts=dict(counts))


def run(a):
    raw,installed=Pin.read();image=C.compose(raw);path=a.output/'receipt.json';outer=json.loads(path.read_text())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes()),rows={})
    outer['callers_and_ISR']=q
    def save():path.write_text(json.dumps(outer,indent=2)+'\n')
    save()
    try:
        for name in('MEGA MAN','SAMUS ARAN','LINK'):
            before=observe(raw,name);after=observe(image,name,True)
            assert len(before['calls'])==len(after['calls'])
            savings=[]
            for left,right in zip(before['calls'],after['calls']):
                savings.append(left['cycles']-right['cycles'])
                assert savings[-1]==453
                assert {k:v for k,v in left.items()if k!='cycles'}=={k:v for k,v in right.items()if k!='cycles'},('Actual clear caller',name,left,right)
            assert before['pixels']==after['pixels']and before['after_first_normal_NMI']==after['after_first_normal_NMI']
            assert before['actual_lives']==after['actual_lives']
            q['rows'][name]=dict(passed=True,calls=after['calls'],actual_call_CPU_savings=savings,
                cuts=after['cuts'],interrupt_counts=after['interrupt_counts'],portrait_full_OAM_CHR_palette_exact=True)
            save();print('SHARED_CLEAR_CALLER',name,len(savings),after['interrupt_counts'],flush=True)
        q.update(passed=True,scope='Three genuine initialized menu/Select/Start callers, actual saved return words and first normal lives NMI. Reached new heads use actual busy NMI and actual/masked IRQ according to I, two AX/Y/C/V classes, partial native target preservation and complete persistent-state equality between classes. No dummy-bus-read or native frame claim.')
        save()
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());save();raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
