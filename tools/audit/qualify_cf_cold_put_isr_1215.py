"""Actual four-owner cold cuts of the frozen CF440B prefix.

Real menu/Select/Start produces the registers, stack, mapper/audio state and
both write/readback passes. V-only and AX/C variants close the deliberate
per-run mode test's transient flag lifetime. Hardware IRQ remains masked by
the unchanged native cold wrapper.
"""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json
import study_cf_cold_put_loops_1215 as Change
import qualify_lives_portrait_isr_1214 as Clone
import qualify_prince_cold_bit_reader_1215 as Long

Base,T,N,W,Stream=Change.Base,Change.T,Change.N,Change.W,Change.Stream
H=Change.H


class Bus(Base.Profile.Bus64):
    cf_isr=False
    def __init__(self,*a,**kw):super().__init__(*a,**kw);self.cf_source_fault=False;self.cf_source_fault_used=False
    def private(self,at):
        if not isinstance(at,int):return False
        if 0x8000<=at<=0xffff:
            tag=self.rawtags[(at-0x8000)//8192]
            return tag==2 and at&8191<1280
        if 0x6000<=at<0x8000:return self.low_bank==2 and at&8191<1280
        return False
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.cf_isr and isinstance(at,int):
            if 0<=at<0x2000 and 0x80<=at&0x7ff<0x8a:self.cf_access.append(('ZPread',self.cf_point,at))
            if self.private(at):self.cf_access.append(('prefixRead',self.cf_point,at))
        if self.cf_source_fault and not self.cf_source_fault_used and at==0xc000 and self.rawtags[2]==1 and self.ram[2][Stream.MODE-Stream.ORIGIN]==128:
            self.cf_source_fault_used=True;return value^1
        return value
    def __setitem__(self,at,value):
        if self.cf_isr and isinstance(at,int):
            if 0<=at<0x2000 and 0x80<=at&0x7ff<0x8a:self.cf_access.append(('ZPwrite',self.cf_point,at))
            if self.private(at):self.cf_access.append(('prefixWrite',self.cf_point,at))
            if 0x2000<=at<=0x2007 or 0x4000<=at<=0x4017 or 0x5000<=at<=0x5206:self.cf_hardware.append((self.cf_cycle,at,value&255))
        return super().__setitem__(at,value)


class CPU(Base.Current.CurrentAuditCPU):
    def step(self):self.memory.cf_point=T.point(self);self.memory.cf_cycle=self.processorCycles;return super().step()


def probe(original,variant):
    assert original.p&4 and N.get(original.memory,'NmiDisable')==255,'Actual forced-blank I-masked cold context'
    m=Clone.clone(original.memory);m.cf_isr=True;m.cf_access=[];m.cf_hardware=[];m.cf_cycle=0
    c=CPU(memory=m,pc=original.pc);c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    if variant=='V':c.p^=64
    elif variant=='AXC':c.a^=0x5a;c.x^=0x10;c.p^=1
    before=T.regs(c);live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b);zp=T.peek(m,0x80,0x8a)
    code=bytes(m.ram[2][:1280]);maps=tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches)
    ppu=m.ppu_addr,m.toggle,m.buffer,m.ppuctrl
    clock=c.processorCycles;c.irq();assert T.regs(c)==before and c.processorCycles==clock
    c.nmi();minimum=c.sp
    for steps in range(200000):
        if(c.pc,c.sp)==(before[5],before[4]):break
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Current CF actual NMI bound',T.point(c)))
    m.cf_isr=False
    assert T.regs(c)==before and T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc
    assert T.peek(m,0x80,0x8a)==zp and bytes(m.ram[2][:1280])==code and not m.cf_access,('Current CF cold workspace ISR access',m.cf_access[:12])
    assert(tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches))==maps
    assert(m.ppu_addr,m.toggle,m.buffer,m.ppuctrl)==ppu
    assert not any(at in(0x2002,0x2006,0x2007,0x4014,0x5113,0x512b,0x5130)for _,at,_ in m.cf_hardware)
    assert not m.blocked
    native=T.peek(m,0,0x100)+T.peek(m,0x145,0x17b)+T.peek(m,0x101+c.sp,0x8000)
    state=(native,tuple(map(bytes,m.ram)),tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches),
        m.ppu_addr,m.toggle,m.buffer,m.ppuctrl,bytes(m.vram),tuple(m.protection),tuple(m.cf_hardware),c.processorCycles)
    return state,dict(cycles=c.processorCycles,instructions=steps,minimum_SP=minimum,
        APU_writes=sum(0x4000<=at<=0x4017 or 0x5000<=at<=0x5015 for _,at,_ in m.cf_hardware))


class FailureReached(Exception):pass


def one(image,name,failure=False):
    _,labels,meta=Change.program(T.ROM.read_bytes());reached=set();counts=Counter();minimum=255;failheads=set()
    class Capture(CPU):
        def step(self):
            nonlocal minimum
            m=self.memory
            if isinstance(m,Bus)and not m.cf_isr:
                m.cf_source_fault=failure
                if m.rawtags[1]==2:
                    slow=labels['StreamWrap']<=self.pc<=labels['GetExit']
                    put=labels['PutByte']<=self.pc<Stream.ORIGIN+meta['code_bytes']
                    if put or slow:
                        bank=m.ram[2][Stream.BANK-Stream.ORIGIN]+1;verify=bool(m.ram[2][Stream.MODE-Stream.ORIGIN]&128)
                        ret=(list.__getitem__(m,0x101+self.sp)|list.__getitem__(m,0x102+self.sp)<<8)if slow else None
                        key=(bank,verify,self.pc,ret, bool(list.__getitem__(m,0x86)&3==0)if slow else None)
                        if key not in reached:
                            reached.add(key);reference=None
                            for variant in('actual','V','AXC'):
                                state,row=probe(self,variant)
                                if reference is None:reference=state
                                else:assert state==reference,('CF transient flags/AX change actual audio/hardware',name,key,variant,[i for i,(a,b)in enumerate(zip(state,reference))if a!=b])
                                minimum=min(minimum,row['minimum_SP']);counts[variant]+=1
                            counts['stage_'+str(bank)+'_'+str(int(verify))]+=1
                        if self.pc>=labels['VerifyFailure']:
                            failheads.add(self.pc)
                            if failure and self.pc==labels['VerifyFailure']+4:raise FailureReached
            return super().step()
    caught=False
    with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',Capture),patch.object(T.Q.P.O.UI.F,'NesMPU',Capture),\
         patch.object(T.B.Profile,'normal_nmi',Base.Profile.normal_nmi),patch.object(T.Q.P.E,'Cold',Long.LongCold):
        try:m=T.Q.P.start(image,name)
        except FailureReached:
            assert failure;caught=True
    if failure:assert caught and len(failheads)==5
    else:
        assert not caught and all(counts['stage_'+str(bank)+'_'+str(mode)]for bank in(1,2,3)for mode in(0,1))
        required={labels[n]for n in('PutByte','LiteralStore','LiteralCompare','HistoryStore','HistoryCompare','PutExit','StreamWrap')}
        assert required<={key[2]for key in reached}
    return dict(passed=True,name=name,failure_unwind=failure,reached_cuts=len(reached),actual_NMI_executions=3*len(reached),
        masked_IRQ_checks=3*len(reached),minimum_SP=minimum,counts=dict(counts),failure_heads=sorted(failheads),
        reached_head_state_SHA256=H(json.dumps(sorted(reached,key=str),separators=(',',':')).encode()),
        exact='Raw AXYP/SP/PC, live stack/all33SMC; no borrowedZP80..89 or mounted1280B prefix accesses; actual PRG/CHR/PPUcursor/latch/buffer/CTRL restored; all8WRAM/native/hardware/APU/timing independent of incoming V and AX/C.',
        IRQ_scope='Actual wrapper I=1, hardware IRQ is verified masked. No unmasked IRQ execution claim.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--emit-only',action='store_true');a=ap.parse_args()
    raw=T.ROM.read_bytes();image,_,_=Change.program(raw)
    q=dict(passed=False,parent_SHA256=H(raw),prototype_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        prototype_source_SHA256=H(Path(Change.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,rows=[])
    for name in('BURNS','SMITH','IRON','BEANS'):
        q['rows'].append(one(image,name));print('CF_PUT_ISR_OWNER',name,q['rows'][-1]['reached_cuts'],q['rows'][-1]['minimum_SP'],flush=True)
    q['failure']=one(image,'BURNS',True);q['passed']=True
    if not a.emit_only:
        path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['CF_cold_put_ISR_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CF_PUT_ISR '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
