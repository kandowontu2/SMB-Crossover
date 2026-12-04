"""Genuine selector cuts: own-variant IRQ RTI, completeNMI and continuations.

No nested AudioUpdate/NMI is synthesized. IRQ code is independently bound by
the source reader helper. Retired hardware/local-push history is measured,
monitored until overwrite and requires a separate future-reader source gate.
"""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import ctypes
import json
import os

import check_shared_metroid_mask_main_1203 as Main
import check_shared_metroid_mask_readers_1203 as Readers
import check_shared_header_pair_1130 as Clone

C,Leaf,I,Inputs,T=Main.C,Main.Leaf,Main.Main,Main.Inputs,Main.T
H=lambda b:sha256(b).hexdigest()
CAPTURE=None
NMI_STOP=(0x5b00,224)


class CPU(I.CPU):
    def step(self):
        if CAPTURE is not None:CAPTURE(self)
        return super().step()


@contextmanager
def context():
    with patch.object(Leaf,'C',C),patch.object(I,'C',C),T.context(),\
        patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
        patch.object(T.W,'ControllerBus',I.Bus),patch.object(T.Q.P.E,'Cold',T.Trace),\
        patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        yield


def snap(c,raw=None):
    z=Clone.clone(c,raw)
    if c.memory.selector_active is not None:
        # Native fork deep-copies attributes separately. Reconnect the
        # observer's currentrow alias, without changing emulated state.
        matches=[i for i,q in enumerate(c.memory.selector_calls)if q is c.memory.selector_active]
        assert len(matches)==1
        z.memory.selector_active=z.memory.selector_calls[matches[0]]
    for key in('writes','ram_writes','ppu_log','blocked','joint_reads','joint_io_writes','joint_oam_dma'):
        setattr(z.memory,key,list(getattr(c.memory,key)))
    return z


def capture(raw):
    global CAPTURE
    m=T.Q.P.start(raw,'ROGUE DAWN')
    for _ in range(16):I.clear(m);T.B.main_step(m,0,T.Trace())
    seeds={}
    def watch(c):
        if T.point(c)==(0xe1,C.START):
            kind='zero'if c.a==0 else'positive'
            if kind not in seeds:
                seeds[kind]=snap(c)
                # The already-completed literal prefix is equal on both
                # sides. New per-call observer records begin at this entry.
                seeds[kind].memory.selector_calls=[]
                seeds[kind].memory.selector_active=None
                seeds[kind].memory.selector_drop=[]
    CAPTURE=watch
    try:
        for pad in(0,1,128,128,64,64,0,0):
            I.clear(m);T.B.main_step(m,pad,T.Trace())
            if len(seeds)==2:break
    finally:CAPTURE=None
    assert set(seeds)=={'zero','positive'}
    assert seeds['zero'].a==0 and seeds['positive'].a>0
    return seeds


def cuts(seed,image):
    c=snap(seed,image);points=[];seen=set()
    stop=(((c.memory[0x101+c.sp]|c.memory[0x102+c.sp]<<8)+1)&65535,c.sp+2)
    for _ in range(300):
        if(c.pc,c.sp)==stop:break
        p=T.point(c);assert p[0]==0xe1 and C.START<=c.pc<C.END
        key=c.pc,c.sp
        if key not in seen:seen.add(key);points.append(snap(c))
        c.step()
    else:raise AssertionError('Selector cut bound')
    return points


def interrupt(c,pending):
    m=c.memory;before=T.regs(c);stop=c.pc,c.sp
    assert not c.p&4,('Actual selector IRQ disabled',before)
    live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    maps=tuple(m.rawtags);shadows=T.peek(m,0x140,0x15a)
    protected=(T.peek(m,0xe0,0xe6),m[C.STATE],m[C.CHANNEL])
    # Same pending port value is supplied to each actual interrupt ABI. The
    # zero-pending case is conservative direct-IRQ coverage, not hardware
    # assertion that an unpending MMC5 would spontaneously raiseIRQ.
    list.__setitem__(m,0x5204,pending)
    start=c.processorCycles;c.irq();T.execute(c,stop,bound=1000)
    assert T.regs(c)==before,('Own-variant exactIRQ RTI',before,T.regs(c))
    assert T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc
    assert tuple(m.rawtags)==maps and T.peek(m,0x140,0x15a)==shadows
    assert protected==(T.peek(m,0xe0,0xe6),m[C.STATE],m[C.CHANNEL])
    return c.processorCycles-start


def endpoint(a,z,label):
    result=I.equal(a.memory,z.memory,label,[T.regs(a),T.regs(z)])
    return result


def finish_nmi(c):
    T.execute(c,NMI_STOP)
    assert c.memory.selector_active is None
    return c


def compare_retired(pair,label):
    a,z=pair
    # This is exactly the ordinary comparator except that its optional whole
    # retired-page equality is deferred to the explicit measured lifetime.
    assert len(a.memory.selector_calls)==len(z.memory.selector_calls)
    for old,new in zip(a.memory.selector_calls,z.memory.selector_calls):
        mask=old['entry'][0]
        assert old['entry']==new['entry']and old['end']==new['end']and old['stop']==new['stop']
        assert old['mask_writes']==Leaf.state_writes(mask)+[mask]and new['mask_writes']==[mask]
    T.equal(a.memory,z.memory,label,[T.regs(a),T.regs(z)])
    assert not a.memory.selector_data_reads and not z.memory.selector_data_reads
    cells={at for at in range(0x17b,0x101+a.sp)if list.__getitem__(a.memory,at)!=list.__getitem__(z.memory,at)}
    assert all(list.__getitem__(a.memory,at)==list.__getitem__(z.memory,at)for at in range(0x100,0x200)if at not in cells)
    return cells


@contextmanager
def monitor(pair,cells,written,label):
    memories=[c.memory for c in pair];typ=type(memories[0]);rd,wr=typ.__getitem__,typ.__setitem__
    def locate(m,key):
        if isinstance(key,int)and 0<=key<0x2000 and key&0x7ff in cells:
            return next(i for i,q in enumerate(memories)if q is m),key&0x7ff
        return None
    def read(m,key):
        q=locate(m,key)
        if q is not None:assert q[1]in written[q[0]],(label,'Retired history read beforeoverwrite',hex(key))
        return rd(m,key)
    def write(m,key,value):
        q=locate(m,key)
        if q is not None:written[q[0]].add(q[1])
        return wr(m,key,value)
    with patch.object(typ,'__getitem__',read),patch.object(typ,'__setitem__',write):
        yield


def lifetime(pair,cells,label,written):
    memories=[c.memory for c in pair]
    with monitor(pair,cells,written,label):
        traces=[]
        for m in memories:
            c,stop=T.B.cpu_main(m);tr=T.Trace();tr.run(c,stop);traces.append(tr)
        T.equal(*memories,(label,'rest currentMain'),[q.end for q in traces])
        for m in memories:I.clear(m)
        traces=[T.Trace(),T.Trace()]
        for m,tr in zip(memories,traces):T.B.main_step(m,0,tr)
        T.equal(*memories,(label,'following NMI/Main'),[q.end for q in traces])
    return sorted(cells-set.intersection(*written))


def qualify(raw,image,kind,seed,limit=None):
    assert C.compose(raw)==image
    points=cuts(seed,image)
    if limit is not None:points=points[:limit]
    rows=[];retired=set();unread=set();headset=set()
    for cut in points:
        for pending in(0,128):
            pair=[snap(seed),snap(cut)]
            # Unchanged oldentry and actual newcut are distinct valid phases.
            # IRQ observes none of their differing selector scratch/AXY.
            for c in pair:interrupt(c,pending)
            cells={at for at in range(0x17b,0x101+min(c.sp for c in pair))
                if list.__getitem__(pair[0].memory,at)!=list.__getitem__(pair[1].memory,at)}
            written=[set(),set()]
            with monitor(pair,cells,written,(kind,hex(cut.pc),pending,'RTI-toNMIreturn')):
                for c in pair:finish_nmi(c)
            at_nmi=compare_retired(pair,(kind,hex(cut.pc),pending,'complete normalNMI'))
            assert at_nmi<=cells,('New unexplained NMI history',at_nmi-cells)
            pending_cells=lifetime(pair,cells,(kind,hex(cut.pc),pending),written)
            retired.update(cells);unread.update(pending_cells);headset.add(cut.pc)
            rows.append(dict(PC=cut.pc,SP=cut.sp,pending=pending,retired_cells=sorted(cells),different_at_NMI_return=sorted(at_nmi),remaining_unread=pending_cells,
                own_variant_RTIs_exact=True,complete_NMI_current_and_following_Main_exact=True))
    return dict(passed=True,kind=kind,input_mask=seed.a,input_X=seed.x,actual_entry=list(T.regs(seed)),
        tested_cuts=len(points),vectors=len(rows),cut_heads=sorted(headset),rows=rows,
        retired_cells=sorted(retired),remaining_unread=sorted(unread),pilot=limit is not None,
        actual_IRQ_within_non_nested_normal_NMI=True,nested_audio_NMI_not_admitted=True,
        state_and_IO_normalizations=0,
        reference_phase='Actual old CheckSFXFlag entry; candidate actualinstructioncut. Byte-boundIRQ straight-line domain proves no selector scratch/AY observer; each ownRTI is literal.',
        future_reader_source_gate_required=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--kinds',nargs='+',default=['zero','positive']);p.add_argument('--limit',type=int);a=p.parse_args()
    raw=C.Old.Parent.Begin.ROM.read_bytes();assert H(raw)==C.PARENT;image=C.compose(raw)
    Readers.qualify(raw,image)
    data=json.loads(Inputs.OUT.read_text());assert not data['passed']
    with context():
        seeds=capture(raw)
        for kind in a.kinds:
            key=('IRQ_pilot_'if a.limit else'IRQ_')+kind;assert key not in data['stages']
            data['stages'][key]=qualify(raw,image,kind,seeds[kind],a.limit)
            for k,v in Inputs.bindings().items():
                assert k not in data['bindings']or data['bindings'][k]==v,(k,'Historical binding changed')
                data['bindings'][k]=v
            Inputs.OUT.write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')
            row=data['stages'][key]
            print(json.dumps(dict(stage=key,passed=True,cuts=row['tested_cuts'],vectors=row['vectors'],retired=row['retired_cells'],unread=row['remaining_unread'],receipt_SHA256=H(Inputs.OUT.read_bytes()))),flush=True)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    main()
