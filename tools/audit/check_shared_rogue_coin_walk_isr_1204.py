"""Rogue changed-loop IRQ/NMI, actual caller and retired-byte continuations.

Genuine busy Main cuts plus separately labelled conservative normal-video
injections. No scratch/hardware waiver; the only unequal return bytes are
explicit retired hardware/JSR history and require a separate future-reader
source gate. One existing aggregate, no case files or emulator.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_rogue_coin_walk_1204 as Q

C,T,Clone,H=Q.C,Q.T,Q.Clone,Q.H
FIELDS=(0x5c31,0x5c32,0x5c33,0x5c35,0x5c36,0x5c37,0x5c3b)
FIELD_SET=frozenset(FIELDS)

class Bus(T.AuditBus):
    def __init__(self,*a,**kw):
        self.coin_vector=False;self.coin_pc=None;self.coin_field_access=[]
        super().__init__(*a,**kw)
    def __getitem__(self,key):
        if self.coin_vector and isinstance(key,int)and key in FIELD_SET:
            self.coin_field_access.append(('read',self.coin_pc,key))
        return super().__getitem__(key)
    def __setitem__(self,key,value):
        if self.coin_vector and isinstance(key,int)and key in FIELD_SET:
            self.coin_field_access.append(('write',self.coin_pc,key,value&255))
        return super().__setitem__(key,value)

class CPU(T.AuditCPU):
    def step(self):
        if isinstance(self.memory,Bus):self.memory.coin_pc=T.point(self)
        return super().step()

@contextmanager
def context():
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(T.N,'NesMPU',CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):yield

def snap(c):
    z=Clone.clone(c)
    for name in('writes','ram_writes','ppu_log','blocked'):
        setattr(z.memory,name,list(getattr(c.memory,name)))
    return z

def trace(seed,image):
    c=Clone.clone(seed,image);T.clear(c.memory);points={};nohead=None
    end=Q.stop(c)
    for _ in range(10000):
        if(c.pc,c.sp)==end:return c,points,nohead
        p=T.point(c)
        if p==(C.BANK,C.START)and nohead is None:nohead=snap(c)
        if p[0]==C.BANK and C.START<=p[1]<C.END:
            points.setdefault(p[1],snap(c))
        c.step()
    raise AssertionError(('Coin-loop trace bound',T.point(c),c.sp))

def interrupt(c,kind,pending=0):
    m=c.memory;before=T.regs(c);resume=c.pc,c.sp
    live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    maps=tuple(m.rawtags);shadows=T.peek(m,0x140,0x15a);cshadow=list.__getitem__(m,0x7da1)
    fields=bytes(list.__getitem__(m,p)for p in FIELDS)
    if kind=='irq':
        list.__setitem__(m,0x5204,pending)
        if c.p&4:return False
    m.coin_vector=True;m.coin_field_access=[]
    try:getattr(c,kind)();T.execute(c,resume)
    finally:m.coin_vector=False
    after=T.regs(c)
    # py65 RTI synthesizes B. Each own interrupted architectural status and
    # all final old/new raw flags stay checked; no application P bit is masked.
    arch=lambda r:r[:3]+(r[3]&0xef,)+r[4:]
    assert arch(before)==arch(after),(kind,'Own complete RTI',before,after)
    assert T.peek(m,0x101+c.sp,0x200)==live
    assert T.peek(m,0x15a,0x17b)==smc and tuple(m.rawtags)==maps
    assert T.peek(m,0x140,0x15a)==shadows and list.__getitem__(m,0x7da1)==cshadow
    assert bytes(list.__getitem__(m,p)for p in FIELDS)==fields
    assert not m.coin_field_access,('ISR consumed borrowed/private scratch',kind,m.coin_field_access)
    return True

def lifetime(pair,main_stop,label):
    memories=[c.memory for c in pair];typ=type(memories[0]);read,write=typ.__getitem__,typ.__setitem__
    dead=Q.endpoint(*pair,(label,'True flush caller return'));written=[set(),set()]
    def locate(m,key):
        if not isinstance(key,int)or not 0<=key<0x2000 or key&0x7ff not in dead:return None
        side=next((i for i,q in enumerate(memories)if m is q),None)
        return None if side is None else(side,key&0x7ff)
    def rd(m,key):
        q=locate(m,key)
        if q is not None:assert q[1]in written[q[0]],(label,'Retired read before overwrite',hex(key),m.coin_pc)
        return read(m,key)
    def wr(m,key,value):
        q=locate(m,key)
        if q is not None:written[q[0]].add(q[1])
        return write(m,key,value)
    with patch.object(typ,'__getitem__',rd),patch.object(typ,'__setitem__',wr):
        for c in pair:T.execute(c,main_stop);c.memory.joint_last_Main=T.regs(c)
        Q.endpoint(*pair,(label,'Complete current Main'))
        traces=[]
        for m in memories:
            T.clear(m);tr=T.Trace();T.B.main_step(m,0,tr);traces.append(tr)
        T.equal(*memories,(label,'Following normal NMI/Main'),[tr.end for tr in traces])
    return dead,dead-set.intersection(*written)

def stage(raw,image,limit=None):
    counts=Counter();dead=set();unread=set();witness=[]
    with context():
        _,tr,summary=Q.capture(raw);seed=tr.seeds[0]
        old,oldpoints,reference=trace(seed,raw)
        new,points,_=trace(seed,image)
        assert reference is not None and list.__getitem__(reference.memory,0x139)==255
        Q.endpoint(old,new,'Uninterrupted captured flush')
        selected=sorted(points.items());selected=selected if limit is None else selected[:limit]
        for pc,cut in selected:
            # No native coin/pipe side effect has happened during these loop
            # cuts. The old NoHead is the genuine same-call/source phase;
            # private Rh and the borrowed page differ until frame restoration.
            for kind,pending,normal in(('nmi',0,False),('irq',0,False),('irq',128,False),('nmi',0,True)):
                pair=[snap(reference),snap(cut)]
                for c in pair:
                    if normal:list.__setitem__(c.memory,0x139,0)
                    T.clear(c.memory)
                if kind=='irq'and any(c.p&4 for c in pair):
                    assert all(c.p&4 for c in pair);counts['masked_irq']+=1;continue
                for c in pair:assert interrupt(c,kind,pending)
                end=Q.stop(seed)
                for c in pair:T.execute(c,end)
                label=('Rogue',pc,kind,pending,'synthetic-normal'if normal else'actual-busy')
                Q.endpoint(*pair,(label,'Callback'))
                # For synthetic normal video, reestablish only the same ND0
                # test input in each path. The actual original caller and
                # current/following Main remain literal and comparable.
                cells,pending_cells=lifetime(pair,tr.stop,label)
                dead.update(cells);unread.update(pending_cells)
                counts['normal_nmi_synthetic'if normal else kind+str(pending)]+=1
                witness.append(dict(candidate_PC=pc,old_PC=reference.pc,
                    candidate_SP=cut.sp,old_SP=reference.sp,vector=kind,pending=pending,
                    actual_NmiDisable=255,injected_NmiDisable=0 if normal else 255,
                    retired_cells=sorted(cells),remaining_unread=sorted(pending_cells)))
    return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        limited=limit is not None,capture=summary,unique_reached_changed_heads=len(points),tested_cuts=len(selected),
        vectors=dict(counts),witnesses=witness,retired_cells=sorted(dead),remaining_unread=sorted(unread),
        dead_read_before_overwrite=0,borrowed_headpage_and_saved_Rh_ISR_accesses=0,
        complete_callback_current_and_following_Main=True,all_native0100_017A_live_stack_private_SMC_and_rawP_exact=True,
        literal_ordered_IO_mapper_PPU_OAM_private_store_comparison=True,
        individual_RTI_model_B_normalization_only=True,
        scope='Every unique instruction head reached by genuine warm16 empty-loop callback. Actual busy NMI/IRQ plus separately labelled stronger synthetic ND0 video cuts; no assertion that ND0 is reachable inside real Main. Finite coin/head/page branches and source-consumer/stack proofs are separate gates.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int);args=ap.parse_args()
    raw=C.ROM.read_bytes();image=C.compose(raw);data=json.loads(Q.OUT.read_text())
    name='ISR_smoke'if args.limit is not None else'ISR_busy_and_normal'
    assert name not in data['stages']
    data['stages'][name]=stage(raw,image,args.limit);Q.save(data)
    print('ROGUE_COIN_ISR '+json.dumps(dict(passed=True,stage=name,**{k:data['stages'][name][k]
        for k in('tested_cuts','vectors','retired_cells')}),separators=(',',':')),flush=True)

if __name__=='__main__':main()
