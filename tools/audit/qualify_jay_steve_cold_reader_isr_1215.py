"""Genuine two-pass Jay/Steve cold reader and PPU-wrap interrupt cuts."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json
import compose_jay_steve_cold_bit_reader_1215 as Change
import study_jay_steve_cold_bit_reader_1215 as Study
import qualify_lives_portrait_isr_1214 as Clone

T,N=Study.T,Study.N


class Bus(Study.Bus):
    jay_isr=False
    def private(self,at):
        if isinstance(at,int)and 0x8000<=at<=0xffff:
            tag=self.rawtags[(at-0x8000)//8192]
            return tag==1 and 0x1800<=at&8191<0x1c00
        return False
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.jay_isr and self.private(at):self.jay_private.append(('read',self.jay_point,at,value))
        return value
    def __setitem__(self,at,value):
        if self.jay_isr and isinstance(at,int):
            if self.private(at):self.jay_private.append(('write',self.jay_point,at,value&255))
            if 0x2000<=at<=0x2007 or 0x4000<=at<=0x4017 or 0x5000<=at<=0x5206:
                self.jay_hardware.append((self.jay_cycle,at,value&255))
        return super().__setitem__(at,value)


class IsrCPU(Study.CPU):
    def step(self):self.memory.jay_cycle=self.processorCycles;return super().step()


def probe(original,variant):
    assert original.p&4 and N.get(original.memory,'NmiDisable')==255
    m=Clone.clone(original.memory);m.jay_isr=True;m.jay_private=[];m.jay_hardware=[];m.jay_cycle=0
    c=IsrCPU(memory=m,pc=original.pc);c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    if variant:c.a^=0x5a;c.x^=0x10;c.p^=1
    before=T.regs(c);frame=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    native=T.peek(m,3,11);kernel=bytes(m.ram[1][0x1800:0x1c00]);maps=tuple(m.rawtags),m.upper,tuple(m.chr_latches)
    irq_cycles=c.processorCycles;c.irq();assert T.regs(c)==before and c.processorCycles==irq_cycles
    c.nmi();minimum=c.sp
    for steps in range(200000):
        if(c.pc,c.sp)==(before[5],before[4]):break
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Actual Jay/Steve busy NMI bound',T.point(c)))
    m.jay_isr=False
    assert T.regs(c)==before and T.peek(m,0x101+c.sp,0x200)==frame and T.peek(m,0x15a,0x17b)==smc
    assert T.peek(m,3,11)==native and bytes(m.ram[1][0x1800:0x1c00])==kernel
    assert not m.jay_private,('No cold kernel/private data consumption by NMI',m.jay_private[:12])
    assert(tuple(m.rawtags),m.upper,tuple(m.chr_latches))==maps
    assert not any(at in(0x2006,0x2007,0x4014)for _,at,_ in m.jay_hardware)
    assert not m.blocked
    state=T.peek(m,0,0x100)+T.peek(m,0x145,0x17b)+T.peek(m,0x101+c.sp,0x8000)
    view=(state,tuple(map(bytes,m.ram)),tuple(m.rawtags),m.low_bank,tuple(m.chr_latches),m.upper,
        m.ppu_addr,m.toggle,m.buffer,bytes(m.vram),m.ppuctrl,tuple(m.protection),tuple(m.jay_hardware),c.processorCycles)
    return view,dict(cycles=c.processorCycles,instructions=steps,minimum_SP=minimum,
        APU_writes=sum(0x4000<=at<=0x4017 or 0x5000<=at<=0x5015 for _,at,_ in m.jay_hardware))


def one(image,name):
    reached=set();rows=[];passes=Counter();minimum=255;source_rows=set()
    Parent=Study.CPU
    class Capture(Parent):
        def step(self):
            nonlocal minimum
            m=self.memory
            if getattr(m,'jay_active',False) and m.rawtags[1]==1 and(0xb9e8<=self.pc<0xba61 or self.pc in(0xb8f4,0xb932,0xb935,0xb937,0xb93a)):
                compare=m.ram[1][0x1ace];row=list.__getitem__(m,7)
                wrap=self.pc>=0xba0c;key=(compare,self.pc,row if wrap else None,m.ram[1][0x1ad2]==1 if not wrap else list.__getitem__(m,10)==0)
                if key not in reached:
                    reached.add(key);a,r=probe(self,False);b,s=probe(self,True)
                    assert a==b and r==s,('Actual transient AX/C NMI independence',name,key,[i for i,(x,y)in enumerate(zip(a,b))if x!=y])
                    minimum=min(minimum,r['minimum_SP']);passes[compare]+=1
                    if wrap:source_rows.add(row)
                    rows.append(dict(compare=compare,PC=self.pc,row=row if wrap else None,foreground_SP=self.sp,**r))
            return super().step()
    with patch.object(Study,'CPU',Capture),patch.object(Study,'Bus',Bus):m,cold=Study.cold(image,name)
    assert set(passes)=={0,1}and all(n>=30 for n in passes.values())
    assert {0xb9e8,0xb9eb,0xb9ed,0xb9f1,0xb9f5,0xb9f8,0xb9fb,0xb9fe,0xb9ff,0xba01,0xba04,0xba05,0xba0c,0xba36}<=set(r['PC']for r in rows)
    assert set(range(10))<=source_rows
    return dict(passed=True,name=name,reached_cuts=len(rows),actual_NMI_executions=2*len(rows),masked_IRQ_checks=2*len(rows),
        minimum_SP=minimum,compare_pass_cuts=dict(passes),actual_source_rows=sorted(source_rows),cuts=rows,
        exact='Raw AXYP/SP/PC; live caller frame/all33SMC; ZP03..0A; full private cold kernel retained and not read/written by NMI; all8 WRAM/native/APU/hardware/timing independent of transient AX/C; PRG/CHR maps restored; no partial PPU/OAM.',
        IRQ_scope='Actual current typed constructor sets I throughout both passes. Hardware IRQ is checked masked, not invoked as an unmasked software interrupt.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=T.ROM.read_bytes();image=Change.compose(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),source_SHA256=Change.H(Path(__file__).read_bytes()),
        composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,rows=[])
    outer['Jay_Steve_cold_reader_ISR_1215']=q
    for name in('JAY MCCRAY','STEVE HERMANN'):
        q['rows'].append(one(image,name));path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('JAY_STEVE_COLD_ISR',name,q['rows'][-1]['reached_cuts'],q['rows'][-1]['minimum_SP'],flush=True)
    q['passed']=True;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
