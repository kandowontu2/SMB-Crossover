"""Narrow actual-ISR forks at reached post-enable Restore, beforeLoad return."""
from pathlib import Path
from unittest.mock import patch
import argparse,inspect
from verify_native_relocation import NesMPU
import qualify_bgm_restore_smc_first_use_1225 as F

KEY='BGM_restore_preenable_to_return_ISR_1225'
BASE='05fb1ed68d77df2ef48c51ac60dec92e8934d070f03285b62e10b03299ebea53'
H=F.H
PROBES=[]


def isr_probe(original,kind):
    source=original.memory;m=F.F.R.Fork.clone(source)
    context=dict(target=source.smc_load['target'],mode=source[0x771],menu=source[0x7307],hero=source[0x73c9],selected=source[0x6002])
    m.smc_pending={a:dict(phase='postSTA2000/preLoadReturn',kind=kind)for a in F.OPERANDS};m.smc_reads=[];m.smc_rows=[]
    c=NesMPU(memory=m,pc=original.pc)
    for k in('a','x','y','p','sp','processorCycles'):setattr(c,k,getattr(original,k))
    entry=F.Q.Options.regs(c);assert c.pc==0xa473 and c.p&4 and m.ppuctrl&128
    assert m[0x139]==255 and m[0x771]==0 and m[0x7307]in(2,8)
    smc=bytes(list.__getitem__(m,i)for i in range(0x15a,0x17b))
    stack=bytes(m[i]for i in range(0x101+c.sp,0x200));queue=bytes(m[i]for i in range(0x4ae,0x504))
    ram=tuple(map(bytes,m.ram[1:]));maps=tuple(m.rawtags);low=m.low_bank;CHR=tuple(m.chr_latches)
    before=c.processorCycles
    if kind=='IRQ':
        c.irq();assert F.Q.Options.regs(c)==entry and c.processorCycles==before
        PROBES.append(dict(kind=kind,context=context,entry=entry,I1_rejects=True,operand_reads=0,handler_steps=0));return
    c.nmi();steps=0;minimum=c.sp;heads=set()
    for steps in range(200000):
        if(c.pc,c.sp)==(entry[5],entry[4]):break
        tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1;m.smc_point=(tag&127,c.pc)
        heads.add(m.smc_point);assert m[c.pc],('ActualISR BRK',m.smc_point);c.step();minimum=min(minimum,c.sp)
    else:raise AssertionError('Actual post-enable NMI bound')
    assert F.Q.Options.regs(c)==entry and bytes(m[i]for i in range(0x101+c.sp,0x200))==stack
    assert bytes(list.__getitem__(m,i)for i in range(0x15a,0x17b))==smc and not m.smc_reads
    assert bytes(m[i]for i in range(0x4ae,0x504))==queue
    assert tuple(map(bytes,m.ram[1:]))==ram and tuple(m.rawtags)==maps and m.low_bank==low and tuple(m.chr_latches)==CHR
    assert set(m.smc_pending)==set(F.OPERANDS),'Handler must not touch any retired operand'
    PROBES.append(dict(kind=kind,context=context,entry=entry,return_registers=F.Q.Options.regs(c),handler_steps=steps,cycles=c.processorCycles-before,
        unique_heads=len(heads),minimum_SP=minimum,operand_reads=0,operand_writes=0,SMC33_live_stack_queue_WRAM1_7_maps_CHR_exact=True,
        actual_tuple=dict(mode=m[0x771],menu=m[0x7307],selected=m[0x6002],NmiDisable=m[0x139],PPUCTRL=m.ppuctrl),
        scope='Conservative CPU.nmi at an actually reached HW-enabled instruction beforeLoad returns. Native edge timing not claimed; nativeRAM0 audio/scratch changes remain authoredISR effects.'))


def run(output):
    assert H(Path(F.__file__).read_bytes())==BASE
    text=inspect.getsource(F.run)
    anchor="            if m.smc_load and(self.pc,self.sp)==(m.smc_load['return_PC'],m.smc_load['return_SP']):"
    extra="""            if tag==0x8e and self.pc==z['Restore']and m.smc_load and m.smc_load['cold']:
                assert not m.smc_pending
                isr_probe(self,'NMI');isr_probe(self,'IRQ')
"""
    assert text.count(anchor)==1;text=text.replace(anchor,extra+anchor)
    old="q.update(passed=True,seconds=round(time.monotonic()-begin,3),actual_smc_reads_before_write=0);save()"
    new="q.update(ISR_probes=PROBES);save()\n        seen={(r['kind'],r['context']['target'],r['context']['menu'])for r in PROBES}\n        assert {(kind,target,menu)for kind in('NMI','IRQ')for target in(10,11)for menu in(2,8)}<=seen,('RequiredactualISRcontexts',len(PROBES),seen)\n        q.update(passed=True,seconds=round(time.monotonic()-begin,3),actual_smc_reads_before_write=0,ISR_window_closed=True,ISR_probes=PROBES,derived_run_SHA256=H(derived_text.encode()),base_source_SHA256=BASE);save()"
    assert text.count(old)==1;text=text.replace(old,new)
    scope=dict(vars(F));scope.update(__file__=__file__,KEY=KEY,isr_probe=isr_probe,PROBES=PROBES,BASE=BASE,derived_text=text)
    exec(compile(text,__file__+'::post-enable-ISR-window','exec'),scope);scope['run'](output)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
