"""Reached five-stage Prince byte worker/helper cuts, actual current busy NMI.

The cold constructor masks hardware IRQ. This verifies that mask and executes
real NMI vectors; it does not invent an unmasked IRQ or an audio state.
"""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json
import compose_prince_byte_restore_1215 as Change
import qualify_prince_cold_bit_reader_isr_1215 as Prior
import qualify_prince_byte_mount_faults_1215 as Mount

Base,T,N,Cold,Clone=Prior.Base,Prior.T,Prior.N,Prior.Cold,Prior.Clone


class Bus(Base.Bus):
    prince_isr=False
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.prince_isr and isinstance(at,int):
            off=self.private_offset(at)
            if off is not None and off<0x300:self.prince_private_access.append(('read',self.prince_point,at,value))
            if at in(0x2002,0x2007):self.prince_ppu_reads.append((at,value))
        return value
    def __setitem__(self,at,value):
        if self.prince_isr and isinstance(at,int):
            off=self.private_offset(at)
            if off is not None and off<0x300:self.prince_private_access.append(('write',self.prince_point,at,value&255))
            if 0x2000<=at<=0x2007 or 0x4000<=at<=0x4017 or 0x5000<=at<=0x5206:
                self.prince_hardware.append((self.prince_cycle,at,value&255))
        return super().__setitem__(at,value)


class IsrCPU(Base.CPU):
    def step(self):
        self.memory.prince_cycle=self.processorCycles
        return super().step()


def probe(original,variant):
    assert original.p&4 and N.get(original.memory,'NmiDisable')==255
    m=Clone.clone(original.memory);m.prince_isr=True;m.prince_private_access=[]
    m.prince_hardware=[];m.prince_ppu_reads=[];m.prince_cycle=0
    c=IsrCPU(memory=m,pc=original.pc)
    c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    if variant==1:c.a^=0x5a;c.x^=0x10;c.p^=1
    elif variant==2:c.p^=0x40
    before=T.regs(c);live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    private=bytes(m.ram[2][:0x300]);dest=T.peek(m,3,5)
    maps=tuple(m.rawtags),m.upper,tuple(m.chr_latches)
    ppu=m.ppu_addr,m.toggle,m.buffer
    irq_regs=T.regs(c);irq_cycles=c.processorCycles;c.irq()
    assert T.regs(c)==irq_regs and c.processorCycles==irq_cycles
    with patch.object(Cold,'monitor',None):
        c.nmi();minimum=c.sp
        for steps in range(200000):
            if(c.pc,c.sp)==(before[5],before[4]):break
            minimum=min(minimum,c.sp);c.step()
        else:raise AssertionError(('Actual Prince busy NMI bound',T.point(c)))
    m.prince_isr=False
    assert T.regs(c)==before,('Raw AXYP/SP/PC',before,T.regs(c))
    assert T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc
    assert bytes(m.ram[2][:0x300])==private and not m.prince_private_access,('Physical prefix lifetime',m.prince_private_access[:8])
    assert T.peek(m,3,5)==dest and(tuple(m.rawtags),m.upper,tuple(m.chr_latches))==maps
    assert(m.ppu_addr,m.toggle,m.buffer)==ppu and not m.prince_ppu_reads
    assert not any(at in(0x2006,0x2007,0x4014)for _,at,_ in m.prince_hardware)
    assert not m.blocked
    native=T.peek(m,0,0x100)+T.peek(m,0x145,0x17b)+T.peek(m,0x101+c.sp,0x8000)
    view=(native,tuple(map(bytes,m.ram)),tuple(m.rawtags),m.low_bank,tuple(m.chr_latches),m.upper,
        m.ppu_addr,m.toggle,m.buffer,bytes(m.vram),m.ppuctrl,tuple(m.protection),tuple(m.prince_hardware),c.processorCycles)
    return view,dict(cycles=c.processorCycles,instructions=steps,minimum_SP=minimum,
        APU_writes=sum(0x4000<=at<=0x4017 or 0x5000<=at<=0x5015 for _,at,_ in m.prince_hardware))


class Transport(Base.Transport):
    def decoder(self,c):
        m=c.memory;index=Change.P.ORDER[len(self.completed)];start,dst,count,size=self.rows[index]
        direct=min(count,0xdc00-start);addresses=list(range(start,start+direct))+list(range(0xc2c0,0xc2c0+count-direct))
        assert len(addresses)==count==len(set(addresses)) and bytes(m[k]for k in addresses)==self.packed[index]
        assert m.rawtags[1]==(1 if index==3 else 3) and N.get(m,'CurrentBank')==m.rawtags[1]
        assert c.p&4 and N.get(m,'NmiDisable')==255 and N.get(m,'DisableScreenFlag')
        assert not N.get(m,'Mirror_PPUMASK')&0x18 and m.ram[2][0x1fe0]==m.ram[3][0x1fe0]==0
        ret=(m[0x100+((c.sp+1)&255)]+256*m[0x100+((c.sp+2)&255)]+1)&65535
        self.active=dict(index=index,dst=dst,size=size,cursor=0,writes=0,addresses=addresses,
            indices={v:i for i,v in enumerate(addresses)},ret=(ret,(c.sp+2)&255),bank=m.rawtags[1])


def run(output):
    raw=T.ROM.read_bytes();assert Change.H(raw)==Change.Build.C.INSTALLED
    image=Change.compose(raw);reached=set();rows=[];counts=Counter();minimum=255;armed=False
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),
        source_SHA256=Change.H(Path(__file__).read_bytes()),composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),cuts=rows)
    outer['Prince_byte_restore_ISR_1215']=q
    def save():
        q.update(reached_cuts=len(rows),actual_NMI_executions=3*len(rows),hardware_masked_IRQ_checks=3*len(rows),minimum_SP=minimum,counts=dict(counts))
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    class Capture(Base.CPU):
        def step(self):
            nonlocal armed,minimum
            m=self.memory;mon=Cold.monitor
            if mon and m.rawtags[2]==2 and self.pc==0xc100 and not mon.completed:armed=True
            role=None;phase=None;state=None
            if armed and mon and m.rawtags[2]==2:
                if mon.active:
                    phase=mon.active['index']
                    if 0xc000<=self.pc<0xc0fe:role='decoder'
                    elif 0xc26a<=self.pc<0xc2ba:role='helper'
                    state=(m.ram[2][0xe7]==1,m.ram[2][0xe6]==0,self.sp)
                elif len(mon.completed)<4 and 0xc100<=self.pc<0xc215:
                    role='worker';phase=m.ram[2][Mount.CONFIG_INDEX&8191]
                    # Every reached PC in each source row and store/compare
                    # phase. Include pointer boundary classes at the data op.
                    state=(m.ram[2][Mount.DATA_OP&8191],self.sp)
                    if self.pc in(Mount.DATA_OP,Mount.DATA_OP+2):
                        low=m[3];state+=(low in(0,0xaa,0xec,0xfd,0xff),)
            if role:
                key=(role,phase,self.pc,state)
                if key not in reached:
                    reached.add(key);a,row=probe(self,0)
                    for variant in(1,2):
                        b,other=probe(self,variant)
                        assert a==b and row==other,('Actual NMI transient AX/C/V independence',key,variant)
                    minimum=min(minimum,row['minimum_SP']);counts[role]+=1
                    rows.append(dict(role=role,phase=phase,PC=self.pc,state=state,foreground_SP=self.sp,**row))
                    if len(rows)%100==0:save();print('PRINCE_BYTE_ISR',len(rows),dict(counts),flush=True)
            return super().step()
    save()
    with patch.object(Base,'CPU',Capture),patch.object(Base,'Bus',Bus),patch.object(Base,'Transport',Transport),\
         patch.object(Base.Change,'inspect',Change.inspect),patch.object(Cold.C,'compatibility',Change.Build.compatibility):
        model,cold=Base.cold(image)
    assert all(counts[k]>10 for k in('decoder','helper','worker'))
    assert {r['phase']for r in rows if r['role']=='decoder'}=={0,1,2,3}
    assert any(r['phase']==32 for r in rows if r['role']=='worker')
    q.update(passed=True,full_cold_cycles=cold['total_source_CPU_cycles'],
        exact='Raw AXYP/SP/PC, live stack,33 SMC operands, ZP03/04, all8WRAM/native state/hardware/APU output and timing; physical RAM2 first768B not accessed by busyNMI; PRG/CHR maps and PPU cursor/latch/buffer exact; no partial PPU/OAM publication.',
        IRQ_scope='Actual reached constructor has I set. Hardware IRQ is checked masked at every sampled cut; no unmasked IRQ execution claim.',
        initialized_scope='Actual current8-bank archive boot, genuine Prince menu/Select/Start cold constructor, first3 byte-group decoders,80B helper, relocated staging store/compare rows including partially mounted decoder and last original decoder.')
    save();print('PRINCE_BYTE_RESTORE_ISR_PASSED',len(rows),dict(counts),flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
