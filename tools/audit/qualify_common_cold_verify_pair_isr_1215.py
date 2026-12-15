"""Actual reached common-worker heads through initialized current busy NMI."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json
import qualify_common_cold_verify_pair_1215 as Routes

Change,Base,T,N,Clone=Routes.Change,Routes.Base,Routes.T,Routes.N,Routes.Clone


class Bus(Routes.Bus):
    common_isr=False
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.common_isr and isinstance(at,int):
            off=self.private_offset(at)
            if off is not None and off<0x300:self.common_private.append(('read',self.prince_point,at,value))
            if at in(0x2002,0x2007):self.common_ppu_reads.append((at,value))
        return value
    def __setitem__(self,at,value):
        if self.common_isr and isinstance(at,int):
            off=self.private_offset(at)
            if off is not None and off<0x300:self.common_private.append(('write',self.prince_point,at,value&255))
            if 0x2000<=at<=0x2007 or 0x4000<=at<=0x4017 or 0x5000<=at<=0x5206:
                self.common_hardware.append((self.common_cycles,at,value&255))
        return super().__setitem__(at,value)


class CPU(Base.CPU):
    def step(self):
        self.memory.common_cycles=self.processorCycles
        return super().step()


def probe(original,variant):
    assert original.p&4 and N.get(original.memory,'NmiDisable')==255
    m=Clone.clone(original.memory);m.copy_active=False;m.common_isr=True
    m.common_private=[];m.common_ppu_reads=[];m.common_hardware=[];m.common_cycles=0
    c=CPU(memory=m,pc=original.pc);c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    if variant:c.a^=0x5a;c.x^=0x10;c.p^=0x41
    before=T.regs(c);live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    private=bytes(m.ram[2][:0x300]);ptr=T.peek(m,3,8);ppu=m.ppu_addr,m.toggle,m.buffer
    maps=list(m.rawtags),m.upper,list(m.chr_latches)
    pending=m.rawtags[2]!=N.get(m,'CurrentBankC')
    if pending:
        assert bytes(m[c.pc+i]for i in range(3))in(bytes.fromhex('8c1651'),bytes.fromhex('8e1651'))
        assert N.get(m,'CurrentBankC')in(2,3)
        maps[0][2]=N.get(m,'CurrentBankC')
    irq=T.regs(c);cycles=c.processorCycles;c.irq()
    assert T.regs(c)==irq and c.processorCycles==cycles
    with patch.object(Base.Cold,'monitor',None):
        c.nmi();minimum=c.sp
        for steps in range(200000):
            if(c.pc,c.sp)==(before[5],before[4]):break
            minimum=min(minimum,c.sp);c.step()
        else:raise AssertionError(('Common actual busyNMI bound',T.point(c)))
    m.common_isr=False
    assert T.regs(c)==before and T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc
    assert T.peek(m,3,8)==ptr and bytes(m.ram[2][:0x300])==private and not m.common_private
    assert(m.rawtags,m.upper,m.chr_latches)==tuple(maps),('Actual pending-mapper contract',before,pending,m.rawtags,maps)
    assert(m.ppu_addr,m.toggle,m.buffer)==ppu and not m.common_ppu_reads
    assert not any(at in(0x2006,0x2007,0x4014)for _,at,_ in m.common_hardware)and not m.blocked
    # If shadow was one instruction ahead, NI restores the new C bank early.
    # The unchanged next foreground MMIO store makes interrupted/uninterrupted
    # maps converge. Check actual register-backed store only for baseline;
    # variants deliberately perturb that live X/Y-independent test register.
    if pending and not variant:
        left=Clone.clone(original.memory);left.copy_active=False
        d=CPU(memory=left,pc=original.pc);d.a,d.x,d.y,d.p,d.sp=original.a,original.x,original.y,original.p,original.sp
        c.step();d.step()
        assert T.regs(c)==T.regs(d)and m.rawtags==left.rawtags and N.get(m,'CurrentBankC')==N.get(left,'CurrentBankC')
        # Restore probe CPU position/cost for comparison across variants.
        c.pc=before[5];c.processorCycles-=d.processorCycles
    native=T.peek(m,0,0x100)+T.peek(m,0x145,0x17b)+T.peek(m,0x101+c.sp,0x8000)
    view=(native,tuple(map(bytes,m.ram)),tuple(m.rawtags),m.low_bank,tuple(m.chr_latches),m.upper,
        m.ppu_addr,m.toggle,m.buffer,bytes(m.vram),m.ppuctrl,tuple(m.protection),tuple(m.common_hardware),c.processorCycles)
    return view,dict(cycles=c.processorCycles,instructions=steps,minimum_SP=minimum,pending_C_store=pending,
        APU_writes=sum(0x4000<=at<=0x4017 or 0x5000<=at<=0x5015 for _,at,_ in m.common_hardware))


def run(output):
    raw=T.ROM.read_bytes();assert Change.H(raw)==Routes.PARENT
    image=Change.compose(raw);_,_,program,_=Change.Build.program()
    sites={i['pc']for i in program['instructions']if i['segment']=='BB_COLD_PROPOSAL'and 0xaf40<=i['pc']<0xafcb}
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),
        source_SHA256=Change.H(Path(__file__).read_bytes()),composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),rows={})
    outer['Common_cold_verify_pair_ISR_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    with patch.object(Routes,'Bus',Bus):
        for name in('EXCITEBIKE','JAY MCCRAY','MEGA GIANT MARIO'):
            original,entry=Routes.seed(raw,name);seen=set();cuts=[];minimum=255
            def visit(c):
                nonlocal minimum
                if c.pc not in sites or c.memory.rawtags[1]!=0xfb:return
                y=c.y if c.y in(0,1,254,255)else'other'
                row=c.memory[5];kind='code'if row<entry['code_rows']else'metadata'
                key=c.pc,y,kind,c.sp
                if key in seen:return
                seen.add(key);a,left=probe(c,False);b,right=probe(c,True)
                assert a==b and left==right,('Actual NMI AX/C/V independence',name,key)
                minimum=min(minimum,left['minimum_SP']);cuts.append(dict(PC=c.pc,Y_class=y,kind=kind,foreground_SP=c.sp,**left))
            cpu,result=Routes.execute(original,image,callback=visit)
            assert cpu.p&1 and len(cuts)>50
            q['rows'][name]=dict(passed=True,entry=entry,reached_cuts=len(cuts),actual_busy_NMI=2*len(cuts),hardware_masked_IRQ_checks=2*len(cuts),
                minimum_SP=minimum,pending_C_store_cuts=sum(r['pending_C_store']for r in cuts),cuts=cuts,whole_worker=result)
            save();print('COMMON_PAIR_ISR',name,len(cuts),minimum,flush=True)
    q.update(passed=True,scope='Actual current eight-bank archive/menu/Start worker entry for registered8KiB Excite, stack-staged2KiB Jay and stack-staged2KiB MegaGiant. Every reached new source head plus both pair positions/page ends, code/metadata branches and full zero/copy/verify loops. Real busyNMI vectors preserve raw AXYP/live frame/33SMC/ZP03..07/private prefix/maps/PPU cursor and all8WRAM/APU timing independently of transient AX/C/V. Shadow-before-MMIO C-bank cuts converge after original next store. Hardware IRQ remains masked by actual I1; no unmaskedIRQ claim.')
    save();print('COMMON_PAIR_ISR_PASSED',flush=True);return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
