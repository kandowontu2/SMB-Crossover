"""Actual cold/Main pairs for the strict FF empty-contact memory prototype.

Exact code/build-cookie normalization only. Every retired stack difference
is named and watched for CPU reads before a fresh write; no history mask is
claimed as full equality or a future-reader theorem.
"""
import argparse
import ctypes
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_shared_ff_empty_contact_1204 as F

C=F.C;T=F.T;H=F.H;ROOT=F.ROOT;OUT=F.OUT


class WatchBus(T.AuditBus):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.ff_dead=set();self.ff_dead_writes=0;self.ff_dead_reads=[]
    def __getitem__(self,k):
        if isinstance(k,int)and 0<=k<0x2000 and getattr(self,'audit_fetch',None):
            p=k&0x7ff
            if p in self.ff_dead:
                self.ff_dead_reads.append((p,k,self.audit_fetch))
                raise AssertionError(('Retired history read before write',hex(p),hex(k),self.audit_fetch))
        return super().__getitem__(k)
    def __setitem__(self,k,v):
        if isinstance(k,int)and 0<=k<0x2000 and hasattr(self,'ff_dead'):
            p=k&0x7ff
            if p in self.ff_dead:self.ff_dead.remove(p);self.ff_dead_writes+=1
        return super().__setitem__(k,v)


def normalized(m,raw,image):
    q=T.N.fork(m);isnew=H(m.bundle['raw'])==H(image)
    assert H(m.bundle['raw'])in(C.PARENT,H(image))
    k=C.kernel(image if isnew else raw);header=m.bundle['raw'][C.COOKIE:C.COOKIE+16]
    assert bytes(m.ram[3][0:0x1fe0])==k[:0x1fe0]
    assert bytes(m.ram[3][0x1ff0:])==k[0x1ff0:]
    actual=bytes(m.ram[3][0x1fe0:0x1ff0]);assert actual in(header,b'\0'+header[1:])
    if isnew:
        q.ram[3][0x1700:0x17ac]=C.OLD
        q.ram[3][0x18a0:0x18a3]=bytes.fromhex('2030b0')
        old=raw[C.COOKIE:C.COOKIE+16]
        q.ram[3][0x1fe0:0x1ff0]=(old if actual[0]else b'\0'+old[1:])
    return q


def equal(models,raw,image,label,ends):
    a,b=models
    assert ends[0]==ends[1],(label,'Full Main AXYP/PC/SP',ends)
    assert T.J.state(normalized(a,raw,image))==T.J.state(normalized(b,raw,image)),(label,'All app/private/maps/peripherals')
    assert T.peek(a,0x100,0x17b)==T.peek(b,0x100,0x17b),(label,'Native0100..017A including all33SMC')
    sp=ends[0][4];assert T.peek(a,0x101+sp,0x200)==T.peek(b,0x101+sp,0x200),(label,'Live stack')
    assert a.joint_reads==b.joint_reads and a.joint_io_writes==b.joint_io_writes,(label,'Literal ordered hardware')
    assert a.ram_writes==b.ram_writes,(label,'Literal ordered private RAM writes')
    assert a.ppu_log==b.ppu_log and a.joint_oam_dma==b.joint_oam_dma,(label,'PPU/OAMDMA')
    assert not a.blocked and not b.blocked and not a.code_data_reads and not b.code_data_reads
    dead=[i for i in range(0x17b,0x101+sp)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    for m in models:m.ff_dead.update(dead)
    return dead


def mains(raw,image,name,mode):
    models=[T.Q.P.start(code,name)for code in(raw,image)]
    for m in models:T.N.put(m,CrossoverBehaviorVersion=mode)
    rows=[];all_dead=set();deltas=[]
    phases=[('idle',0)]*3+[('Right',1)]*3+[('attack',0x44 if name=='FF WHITE MAGE'else 0x40)]+[('attack_follow',0)]*32
    phases+=[('powered_state_API',0)]*2
    for phase,pad in phases:
        if phase=='powered_state_API':
            for m in models:T.N.put(m,FfPower=2,FfEarned=2,PlayerStatus=2)
        ends=[];costs=[]
        for m in models:
            T.clear(m);trace=T.Trace();main,nmi=T.B.main_step(m,pad,trace)
            ends.append(trace.end);costs.append(main)
        cells=equal(models,raw,image,(name,mode,phase,len(rows)),ends)
        all_dead.update(cells);deltas.append(costs[0]-costs[1])
        rows.append(dict(phase=phase,pad=pad,source_Main_cycles=costs,saved=costs[0]-costs[1],
            enemy_flags=[T.N.get(models[0],'Enemy_Flag',i)for i in range(6)],
            projectile_types=[list.__getitem__(models[0],0x5c1c+i)for i in(0,12,24)],
            source_power_state_API=phase=='powered_state_API'))
    # Retain exact old/new stale cells; source future-reader support is a
    # distinct gate if the measured normal NMI/nextMain has not overwritten.
    return dict(passed=True,name=name,behavior_mode=mode,Main_pairs=len(rows),rows=rows,
        saved_histogram={str(v):deltas.count(v)for v in sorted(set(deltas))},
        retired_cells=[f'{p:04X}'for p in sorted(all_dead)],
        remaining_unwritten_unread=[sorted(m.ff_dead)for m in models],
        dead_reads=[m.ff_dead_reads for m in models],
        only_exact_immutable_code_and_derived_cookie_normalized=True,
        no_full_dead_history_equality_claim=True)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--names',nargs='+',default=['FF FIGHTER'])
    ap.add_argument('--modes',nargs='+',type=int,default=[0,1]);args=ap.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.PARENT
    q=json.loads(OUT.read_bytes());assert q['stages']['ownership']['passed']and q['stages']['target_finite']['passed']
    image=C.compose(raw);assert C.inverse(image)==raw
    q['candidate_SHA256']=H(image);q['composition_inverse_exact']=True
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    with T.context(),patch.object(T.W,'ControllerBus',WatchBus):
        for name in args.names:
            for mode in args.modes:
                stage=f'Main_{name}_{mode}';assert stage not in q['stages']
                try:
                    row=mains(raw,image,name,mode);q['stages'][stage]=row
                    q.setdefault('stage_sources',{})[stage]={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in
                        (Path(__file__),Path(F.__file__),Path(C.__file__),Path(T.__file__))}
                except Exception as error:q['failure']=dict(stage=stage,type=type(error).__name__,message=str(error));save();raise
                save();print('FF_EMPTY_MAIN '+json.dumps(dict(name=name,mode=mode,Main_pairs=row['Main_pairs'],saved=row['saved_histogram'],
                    retired=row['retired_cells'],unwritten=row['remaining_unwritten_unread'],receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
