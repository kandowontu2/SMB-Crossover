"""Reached Prince cold decoder cuts through actual current busy NMI vectors.

Only genuine menu/Start cold states are used. IRQ remains hardware masked by
the existing constructor. A second NMI run changes transient foreground AX/C;
complete persistent state, hardware writes and instruction timing must agree.
"""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json
import compose_prince_cold_bit_reader_1215 as Change
import qualify_prince_cold_bit_reader_1215 as Base
import qualify_lives_portrait_isr_1214 as Clone

T,N,Cold=Base.T,Base.N,Base.Cold


class Bus(Base.Bus):
    prince_isr=False
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.prince_isr and isinstance(at,int) and self.private_offset(at) is not None and self.private_offset(at)<0x100:
            self.prince_private_access.append(('read',self.prince_point,at,value))
        return value
    def __setitem__(self,at,value):
        if self.prince_isr and isinstance(at,int):
            if self.private_offset(at) is not None and self.private_offset(at)<0x100:
                self.prince_private_access.append(('write',self.prince_point,at,value&255))
            if 0x2000<=at<=0x2007 or 0x4000<=at<=0x4017 or 0x5000<=at<=0x5206:
                self.prince_hardware.append((self.prince_cycle,at,value&255))
        return super().__setitem__(at,value)


class IsrCPU(Base.CPU):
    def step(self):
        self.memory.prince_cycle=self.processorCycles
        return super().step()


def probe(original,variant):
    assert original.p&4 and N.get(original.memory,'NmiDisable')==255
    m=Clone.clone(original.memory);m.prince_isr=True;m.prince_private_access=[];m.prince_hardware=[];m.prince_cycle=0
    c=IsrCPU(memory=m,pc=original.pc)
    c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    if variant:c.a^=0x5a;c.x^=0x10;c.p^=1
    before=T.regs(c);live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    private=bytes(m.ram[2][:0x100]);dest=T.peek(m,3,5);maps=tuple(m.rawtags),m.upper,tuple(m.chr_latches)
    # The actual cold worker sets I before all four decoder calls. Hardware
    # IRQ must be a no-op; do not label this an unmasked IRQ execution.
    irq_regs=T.regs(c);irq_cycles=c.processorCycles;c.irq()
    assert T.regs(c)==irq_regs and c.processorCycles==irq_cycles
    with patch.object(Cold,'monitor',None):
        c.nmi();minimum=c.sp
        for steps in range(200000):
            if(c.pc,c.sp)==(before[5],before[4]):break
            minimum=min(minimum,c.sp);c.step()
        else:raise AssertionError(('Prince actual busy NMI bound',T.point(c)))
    m.prince_isr=False
    assert T.regs(c)==before,('Raw AXYP/SP/PC',before,T.regs(c))
    assert T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc,'Live caller frame/all33 SMC'
    assert bytes(m.ram[2][:0x100])==private and not m.prince_private_access,('Decoder private lifetime',m.prince_private_access[:8])
    assert T.peek(m,3,5)==dest,'Live decoder output pointer restored'
    assert (tuple(m.rawtags),m.upper,tuple(m.chr_latches))==maps,'Busy NMI restores actual PRG/CHR maps'
    assert not any(at in(0x2006,0x2007,0x4014)for _,at,_ in m.prince_hardware),'No partial OAM/PPU publication'
    assert not m.blocked
    native=T.peek(m,0,0x100)+T.peek(m,0x145,0x17b)+T.peek(m,0x101+c.sp,0x8000)
    view=(native,tuple(map(bytes,m.ram)),tuple(m.rawtags),m.low_bank,tuple(m.chr_latches),m.upper,
        m.ppu_addr,m.toggle,m.buffer,bytes(m.vram),m.ppuctrl,tuple(m.protection),tuple(m.prince_hardware),c.processorCycles)
    return view,dict(cycles=c.processorCycles,instructions=steps,minimum_SP=minimum,
        APU_writes=sum(0x4000<=at<=0x4017 or 0x5000<=at<=0x5015 for _,at,_ in m.prince_hardware))


def run(image):
    reached=set();rows=[];streams=Counter();minimum=255
    Parent=Base.CPU
    class Capture(Parent):
        def step(self):
            nonlocal minimum
            m=self.memory;mon=Cold.monitor
            if mon and mon.active and m.rawtags[2]==2 and (0xc085<=self.pc<0xc0b0 or self.pc in(0xc00d,0xc01a,0xc01d,0xc01f,0xc022)):
                index=mon.active['index'];sentinel=m.ram[2][0xe7]
                key=(index,self.pc,sentinel==1)
                if key not in reached:
                    reached.add(key);a,row=probe(self,False);b,other=probe(self,True)
                    assert a==b,('Actual initialized NMI transient AX/C independence',key,[i for i,(x,y)in enumerate(zip(a,b))if x!=y])
                    assert row==other
                    minimum=min(minimum,row['minimum_SP']);streams[index]+=1
                    rows.append(dict(stream=index,PC=self.pc,refill_sentinel=sentinel==1,foreground_SP=self.sp,**row))
            return super().step()
    with patch.object(Base,'CPU',Capture),patch.object(Base,'Bus',Bus):model,cold=Base.cold(image)
    assert set(streams)=={0,1,2,3} and all(n>=20 for n in streams.values())
    assert {0xc085,0xc088,0xc08a,0xc08d,0xc08e,0xc08f,0xc092,0xc095,0xc096,0xc098,0xc09b,0xc09c,0xc09e,0xc0a1,0xc0a2}<=set(r['PC']for r in rows)
    return dict(passed=True,reached_cuts=len(rows),actual_NMI_executions=2*len(rows),hardware_masked_IRQ_checks=2*len(rows),
        minimum_SP=minimum,streams=dict(streams),cuts=rows,
        exact='Raw AXYP/SP/PC; live caller stack; all33 SMC; ZP03/04 output pointer restored; no physical RAM2 decoder-prefix read/write by NMI; all8 WRAM/native state, hardware writes and timing independent of foreground AX/C; actual maps/CHR restored; no partial PPU/OAM.',
        IRQ_scope='All genuine constructor decoder entries have I set. Hardware IRQ is verified masked, not executed as an unmasked software interrupt.',
        initialized_scope='Actual current eight-bank archive boot and Prince menu/Select/Start cold constructor. No audio state or raw code mapping is invented.',
        full_cold_cycles=cold['total_source_CPU_cycles'])


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--emit-only',action='store_true');a=ap.parse_args()
    raw=T.ROM.read_bytes();image=Change.compose(raw)
    q=dict(parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),source_SHA256=Change.H(Path(__file__).read_bytes()),
        composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    q.update(run(image))
    if not a.emit_only:
        path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Prince_cold_bit_reader_ISR_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('PRINCE_COLD_ISR '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
