"""UNQUALIFIED changed-WWF-paint interrupt experiment, stdout/one aggregate.

Every busy-NMI/IRQ fixture starts at an actual completed cold/Main lineage.
No normal-ready Main marker or ND is manufactured; no footer masks exist.
"""
import argparse
from collections import Counter
import ctypes
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_wwf_oam_tag_skip_1202 as T

C,J,P,N,W,B = T.C,T.J,T.P,T.N,T.W,T.B
Shared=T.Shared


def rebind(seed,raw,trial):
    c=Shared.clone(seed,raw);m=c.memory
    code=C.program()[0] if trial else C.OLD
    m.ram[2][0x1F20:0x1FC5]=code
    role=list.__getitem__(m,0x5FE8)&7
    cookie=C.cookies(raw)[16*role:16*(role+1)]
    for bank in (2,3):m.ram[bank][0x1FE0:0x1FF0]=cookie
    return c


def path(seed,raw,trial,capture=False):
    c=rebind(seed,raw,trial);sp=c.sp;m=c.memory
    stop=((m[0x101+sp]|m[0x102+sp]<<8)+1,sp+2)
    cuts={}
    for _ in range(20000):
        if (c.pc,c.sp)==stop:return c,cuts,stop
        tag,pc=T.point(c)
        if capture and tag==2 and (0xDF20<=pc<0xDFC5 or 0xDECB<=pc<0xDED7):
            attr=list.__getitem__(m,0x202+c.x)&0x18 if pc>=0xDF8A else -1
            key=pc,attr,c.p&5
            if key not in cuts:cuts[key]=Shared.clone(c)
        c.step()
    raise AssertionError(('Actual LateCore bound',T.point(c),c.sp))


def reference(seed,raw,cut):
    c=rebind(seed,raw,False)
    pc=cut.pc+2 if 0xDF28<=cut.pc<=0xDF8F else cut.pc
    for _ in range(20000):
        if T.point(c)==(2,pc) and c.x==cut.x and c.sp==cut.sp:return c
        c.step()
    raise AssertionError(('Missing genuine old cut',hex(cut.pc),hex(pc),cut.x,cut.sp))


def interrupt(c,kind):
    m=c.memory;memory_type=type(m);put=memory_type.__setitem__;writes=[]
    def write(q,key,value):
        if q is m and isinstance(key,int) and 0<=key<0x2000 and 0x200<=(key&0x7FF)<0x300:
            writes.append((key,value&255))
        return put(q,key,value)
    before=T.regs(c);stop=c.pc,c.sp
    with patch.object(memory_type,'__setitem__',write):
        if kind=='irq':
            assert not c.p&4;c.irq()
        else:c.nmi()
        T.run(c,stop)
    assert not writes,('Native shadow OAM write during interrupt',kind,writes)
    assert T.regs(c)==before,('Actual RTI AXYP/SP/PC',kind,before,T.regs(c))


def qualify(raw,names=('HULK HOGAN',),limit=None):
    image=C.compose(raw);rows=[];vectors=Counter()
    with J.strict_context(),patch.object(P.W,'ControllerBus',J.ObservedBus),patch.object(P.E,'Cold',T.Trace):
        for name in names:
            m=P.start(raw,name);capture=T.Trace(True);B.main_step(m,0,capture)
            assert len(capture.seeds)==1
            seed,main_stop=capture.seeds[0]
            assert N.get(seed.memory,'NmiDisable')==255
            trial,cuts,callback_stop=path(seed,image,True,True)
            count=Counter()
            ordered=list(cuts.items())
            if limit is not None:ordered=ordered[:limit]
            for key,cut in ordered:
                old=reference(seed,raw,cut)
                for kind in ('nmi','irq'):
                    if kind=='irq' and (old.p|cut.p)&4:continue
                    a,z=Shared.clone(old,raw),Shared.clone(cut,image)
                    for c in (a,z):
                        J.clear(c.memory);interrupt(c,kind);T.run(c,callback_stop)
                        c.memory.joint_last_Main=T.regs(c)
                    label=(name,key,kind)
                    T.equal(a.memory,z.memory,(label,'Genuine Core caller return'))
                    for c in (a,z):T.run(c,main_stop);c.memory.joint_last_Main=T.regs(c)
                    T.equal(a.memory,z.memory,(label,'Complete Main'))
                    for c in (a,z):
                        J.clear(c.memory);B.main_step(c.memory,0,T.Trace())
                    T.equal(a.memory,z.memory,(label,'Next normal NMI and complete Main'))
                    count[kind]+=1;vectors[kind]+=1
            row=dict(name=name,passed=True,changed_cut_classes=len(ordered),available_cut_classes=len(cuts),
                qualification_complete=limit is None,source_SHA256=C.H(Path(__file__).read_bytes()),vectors=dict(count),
                no_shadow_OAM_writes_during_actual_ISR=True,
                exact_native_0100_017A_live_stack_full_private_RAM_IO_OAM=True,
                named_deferred_fields=[],blanket_masks=0)
            T.flush('isr_'+name.replace(' ','_'),row)
            rows.append(row);print('WWF_TAG_ISR '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,vectors=dict(vectors),source_CPU_only=True,
        scope='Actual protectedMain busy-NMI/eligibleIRQ cuts, Core return then current/next Main. Does not yet close normal-ready public calls or all possible native audio writer domains.')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--names',nargs='+',default=('HULK HOGAN',));ap.add_argument('--limit',type=int)
    args=ap.parse_args();ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=T.ROM.read_bytes();assert C.H(raw)==C.PARENT
    result=qualify(raw,args.names,args.limit)
    T.flush('isr_last',dict(result=result,source_SHA256=C.H(Path(__file__).read_bytes())))
    print('WWF_TAG_ISR_STAGE '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':main()
