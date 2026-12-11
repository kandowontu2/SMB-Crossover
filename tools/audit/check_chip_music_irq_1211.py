"""Actual Chip music NMI instruction cuts with the real fixed scanline IRQ.

Exact callback/driver state and borrowed ZP are retained; only the actual
IRQ's independently observed physical display writes are allowed to differ.
No recursive audio NMI, captures, ROM writer or native approval implied.
"""
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_chip_host_1211 as Q
import check_shared_header_pair_1130 as Clone

C,T=Q.C,Q.T
OUT=C.ROOT/'build/chip-music-irq-1211/receipt.json'
LOGS=('joint_reads','joint_io_writes','joint_oam_dma','ram_writes','ppu_log')
PORTS={0x2000,0x2005,0x2006,0x5128,0x5203,0x5204}


def clone(c):
    d=Clone.clone(c);d.__class__=Q.CPU
    for name in LOGS:setattr(d.memory,name,list(getattr(c.memory,name)))
    return d


def full(m,cuts=None):
    T.clear(m);T.N.put(m,NmiDisable=0)
    c=Q.CPU(memory=m,pc=0x5b00)
    c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,224
    before=T.regs(c);c.nmi()
    p=C.program();host=p['host']['symbols']
    for _ in range(500000):
        if(c.pc,c.sp)==(0x5b00,224):break
        tag,pc=T.point(c)
        own=(tag==0xe5 and (0xd1b0<=pc<0xdc24 or 0xddc7<=pc<0xdf00)) or (
            tag==0xf3 and 0xa176<=pc<0xa195) or(tag==0xa6 and any(
                start<=pc<end for start,end in((0xc854,0xc857),(0xc9c6,0xc9cd),(0xca74,0xca7b),(0xcab5,0xcab8))))
        key=(tag,pc,c.sp)
        if cuts is not None and own and key not in cuts:cuts[key]=clone(c)
        c.step()
    else:raise AssertionError(('Chip full NMI bound',T.point(c)))
    assert T.regs(c)==before and not c.memory.blocked
    return c


def vector(cut,pending,reference):
    c=clone(cut);m=c.memory
    if c.p&4:return dict(masked=True)
    list.__setitem__(m,0x5204,pending)
    regs=T.regs(c);before=T.peek(m,0,0x8000);private=tuple(map(bytes,m.ram))
    maps=tuple(m.rawtags);live=T.peek(m,0x101+c.sp,0x200)
    logsize={n:len(getattr(m,n))for n in LOGS}
    clock=c.processorCycles
    c.irq();T.execute(c,(regs[5],regs[4]))
    assert T.regs(c)==regs and T.peek(m,0x101+c.sp,0x200)==live
    assert tuple(map(bytes,m.ram))==private and tuple(m.rawtags)==maps
    delta={n:list(getattr(m,n)[logsize[n]:])for n in LOGS}
    assert not delta['ram_writes'] and not delta['joint_reads'] and not delta['joint_oam_dma']
    assert {a for a,v in delta['joint_io_writes']} <= PORTS
    after=T.peek(m,0,0x8000)
    assert all(a in PORTS or 0x17b<=a<0x101+regs[4] for a,(x,y)in enumerate(zip(before,after))if x!=y), 'IRQ changed non-display application state'
    irqcycles=c.processorCycles-clock
    for n in LOGS:del getattr(m,n)[logsize[n]:]
    T.execute(c,(0x5b00,224));ref=reference.memory
    assert T.regs(c)==T.regs(reference)
    assert tuple(map(bytes,m.ram))==tuple(map(bytes,ref.ram)) and m.rawtags==ref.rawtags and m.banks==ref.banks
    for n in ('joint_reads','joint_io_writes','joint_oam_dma','ram_writes','ppu_log'):
        assert getattr(m,n)==getattr(ref,n),('Resumed complete NMI I/O',n)
    raw=T.peek(m,0,0x8000);expected=T.peek(ref,0,0x8000)
    differences=[a for a,(x,y)in enumerate(zip(raw,expected))if x!=y and not 0x17b<=a<0x1e1]
    assert set(differences)<=PORTS,('Resumed complete NMI RAM',differences)
    assert T.peek(m,0x1e1,0x200)==T.peek(ref,0x1e1,0x200)
    assert not m.blocked
    return dict(masked=False,pending=pending,IRQ_cycles=irqcycles,
                actual_display_writes=delta['joint_io_writes'],display_latch_differences=differences)


def qualify(image):
    assert C.H(image)==C.CANDIDATE
    rows=[]
    Q.CPU.recorder=None
    with T.context(),patch.object(T.N,'NesMPU',Q.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Q.CPU),\
         patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        for name in ('CHIP','DALE'):
            m=T.Q.P.start(image,name)
            cuts={};reference=full(m,cuts);counts=Counter();records=[]
            for key,cut in cuts.items():
                for pending in(0,128):
                    result=vector(cut,pending,reference)
                    counts['masked' if result['masked']else'IRQ_'+str(pending)]+=1
                    records.append(dict(cut=key,result=result))
            assert counts['IRQ_0']>100 and counts['IRQ_128']>100
            rows.append(dict(name=name,passed=True,cuts=len(cuts),counts=dict(counts),rows=records))
            print('CHIP_IRQ_CHARACTER '+json.dumps(dict(name=name,cuts=len(cuts),counts=dict(counts))),flush=True)
    from check_shared_sonic_point_main_1204 import bindings
    return dict(passed=True,candidate_SHA256=C.CANDIDATE,source_CPU_only=True,Mesen=False,
        ROM_files=0,rows=rows,bindings=bindings(),
        scope='Actual normal-NMI continuation from two genuine initialized worlds; every reached owned guard/entry/driver/host head, both IRQ statuses. Full callback/native page1/33SMC, borrowed codec ZP, private data and source NMI continuation remain exact. Actual physical IRQ display effects separately retained. No recursive audio NMI claim.')


if __name__=='__main__':
    q=qualify(C.compose(C.Old.parent()))
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('CHIP_IRQ_RECEIPT '+C.H(OUT.read_bytes()),flush=True)
