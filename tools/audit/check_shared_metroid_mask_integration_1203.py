"""Current whole cold/Main/NMI comparisons for the62B Rogue selector.

The exact superseded native-SRAM mask stores have a separate per-call oracle.
Ordered mapped-WRAM, all memory/stack/I/O/read/mapper state remain literal.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import ctypes
import json
import os

import compose_shared_metroid_mask_selector_1203 as C
import check_shared_metroid_mask_selector_1203 as Leaf
import study_shared_metroid_mask_inputs_1203 as Inputs

T,ROOT=Inputs.T,C.ROOT
H=lambda b:sha256(b).hexdigest()


class Bus(T.AuditBus):
    def __init__(self,*a,**kw):
        self.selector_calls=[];self.selector_active=None;self.selector_drop=[];self.selector_data_reads=[]
        super().__init__(*a,**kw)
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if isinstance(at,int)and C.START<=at<C.END and self.rawtags[2]==0xe1 and self.audit_fetch is not None:
            lo,hi,where=self.audit_fetch
            if not lo<=at<hi:self.selector_data_reads.append((where,at,value))
        return value
    def __setitem__(self,at,value):
        row=self.selector_active
        scoped=row is not None and at==C.STATE and self.audit_fetch is not None and self.audit_fetch[2][0]==0xe1 and C.START<=self.audit_fetch[2][1]<C.END
        n=len(self.ram_writes)if scoped else None
        result=super().__setitem__(at,value)
        if scoped:
            # Native6000..7FFF SRAM is not a mappedA/C-WRAM transaction.
            assert len(self.ram_writes)==n
            row['mask_writes'].append(value&255)
        return result


class CPU(T.AuditCPU):
    def step(self):
        m=self.memory
        if isinstance(m,Bus):
            q=m.selector_active
            if q is not None and (self.pc,self.sp)==tuple(q['stop']):
                q['end']=list(T.regs(self));q['cycles']=self.processorCycles-q.pop('begin')
                m.selector_active=None
            if T.point(self)==(0xe1,C.START):
                assert m.selector_active is None
                s=self.sp;assert s<=0xfc
                stop=(((m[0x101+s]|m[0x102+s]<<8)+1)&65535,s+2)
                q=dict(entry=list(T.regs(self)),stop=list(stop),begin=self.processorCycles,mask_writes=[])
                m.selector_calls.append(q);m.selector_active=q
        return super().step()


def clear(m):
    T.clear(m)
    assert m.selector_active is None
    m.selector_calls.clear();m.selector_drop.clear();m.selector_data_reads.clear()


def equal(a,z,label,ends):
    assert len(a.selector_calls)==len(z.selector_calls)
    savings=[];masks=[]
    for old,new in zip(a.selector_calls,z.selector_calls):
        assert old['entry']==new['entry']and old['stop']==new['stop']and old['end']==new['end'],(label,'Complete selector ABI',old,new)
        mask=old['entry'][0]
        assert old['mask_writes']==Leaf.state_writes(mask)+[mask] and new['mask_writes']==[mask],(label,'Exact removed mask-store oracle',old,new)
        savings.append(old['cycles']-new['cycles']);masks.append(mask)
    assert not a.selector_data_reads and not z.selector_data_reads,(label,'Changed code read as data',a.selector_data_reads,z.selector_data_reads)
    saved=[q.ram_writes for q in(a,z)]
    try:
        for q in(a,z):
            drop=set(q.selector_drop);q.ram_writes=[v for i,v in enumerate(q.ram_writes)if i not in drop]
        T.equal(a,z,label,ends)
        assert T.peek(a,0x100,0x200)==T.peek(z,0x100,0x200),(label,'Entire page1 including retired cells')
    finally:
        for q,rows in zip((a,z),saved):q.ram_writes=rows
    return dict(calls=len(savings),masks=masks,selector_cycle_saving=sum(savings),per_call_savings=savings)


def qualify(raw,image,name,warm=16):
    assert H(raw)==C.PARENT and C.compose(raw)==image
    rows=[]
    phases=(('idle',0,3,{}),('Right',1,3,{}),('A',128,2,{}),('B',64,2,{}),
        ('fireball-request',0,1,dict(Square1SoundQueue=1)),('coin-request',0,1,dict(Square2SoundQueue=1)),
        ('brick-request',0,1,dict(NoiseSoundQueue=1)),('effects-held',0,3,{}),
        ('pause',0,1,dict(GamePauseStatus=1)),('resume',0,1,dict(GamePauseStatus=0,PauseSoundQueue=2)),('release',0,2,{}))
    with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.W,'ControllerBus',Bus):
        pair=[T.Q.P.start(q,name)for q in(raw,image)]
        cold=equal(*pair,(name,'separate genuine cold/menu/Start'),[m.joint_last_Main for m in pair])
        for index in range(warm):
            traces=[T.Trace(),T.Trace()]
            for m,tr in zip(pair,traces):clear(m);T.B.main_step(m,0,tr)
            equal(*pair,(name,'warm',index),[tr.end for tr in traces])
        for phase,pad,count,queues in phases:
            for index in range(count):
                costs=[];traces=[T.Trace(),T.Trace()]
                for m,tr in zip(pair,traces):
                    clear(m)
                    if queues:T.N.put(m,**queues)
                    costs.append(T.B.main_step(m,pad,tr))
                row=equal(*pair,(name,phase,index),[tr.end for tr in traces])
                # The established harness returns foreground and scheduled
                # NMI costs separately; never add overlapping scopes.
                row.update(phase=phase,index=index,costs=[list(v)for v in costs],
                    Main_saving=costs[0][0]-costs[1][0],NMI_saving=costs[0][1]-costs[1][1])
                assert row['Main_saving']==0 and row['NMI_saving']==row['selector_cycle_saving']
                rows.append(row)
    return dict(passed=True,name=name,warm_idle_updates=warm,cold=cold,rows=rows,
        updates=len(rows),cycle_saving_histogram=dict(Counter(r['NMI_saving']for r in rows)),
        masks=dict(Counter(v for r in rows for v in r['masks'])),
        exact_AXYP_PC_SP_all_native_RAM_entire_page1_private_RAM_ordered_IO_PPU_OAM=True,
        mapped_WRAM_event_normalizations=0,
        native_SRAM_store_oracle='Exact old per-call1..8 mask-ASL writes and finalrestore removed; initial mask and every other effect retained.',
        asynchronous_IRQ_or_nested_NMI_not_claimed=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--names',nargs='+',default=['ROGUE DAWN']);a=p.parse_args()
    raw=C.Parent.Begin.ROM.read_bytes();assert H(raw)==C.PARENT;image=C.compose(raw)
    result=json.loads(Inputs.OUT.read_text());assert not result['passed']
    for name in a.names:
        key='Main_'+name
        assert key not in result['stages']
        result['stages'][key]=qualify(raw,image,name)
        for k,v in Inputs.bindings().items():
            assert k not in result['bindings']or result['bindings'][k]==v,(k,'Bound source changed')
            result['bindings'][k]=v
        for module in(C,Leaf):
            q=Path(module.__file__).resolve();result['bindings'][q.relative_to(ROOT).as_posix()]=H(q.read_bytes())
        Inputs.OUT.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
        row=result['stages'][key]
        print(json.dumps(dict(stage=key,passed=True,updates=row['updates'],savings=row['cycle_saving_histogram'],masks=row['masks'],receipt_SHA256=H(Inputs.OUT.read_bytes()))),flush=True)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    main()
