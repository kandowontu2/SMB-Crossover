"""Source-only fixed bridge/terrain-clear qualification; one durable aggregate.

The runtime composer is not edited. Real cold/Main frames are captured before
the existing near calls; alias supplements change only the E-window code view.
No ROM, emulator, capture, inventory grant or physics-state producer exists.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import ctypes
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_parser_native_funding_1203 as C
import check_shared_empty_sfx_mix_1202 as T
import check_shared_header_pair_1130 as Shared
import profile_current_cpu_pages_1130 as P
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Header

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/shared-parser-native-funding-1203/receipt.json'
COMPOSER='47ed2f0b6960610f0769450da6905a74d17362377d674705fcdb1ce3373eadcc'
ALIASES=(119,120,125,127)
NAMES=('BILL RIZER','LANCE BEAN','MARIO','MINI MARIO','HULK HOGAN','SONIC','PRINCE PERSIA')
J,N,W,B=T.J,T.N,T.W,T.B
H=lambda data:sha256(data).hexdigest()
point=T.point
peek=T.peek
regs=T.regs


def bindings():
    paths=(__file__,C.__file__,T.__file__,J.__file__,Shared.__file__,P.__file__,
        Residency.__file__,Header.__file__,N.__file__,W.__file__,B.__file__,
        T.Strict.__file__,ROOT/'src/player.s',ROOT/'src/megaman_environment.s',
        ROOT/'src/megaman_physics.s',ROOT/'src/bill_source_body.s',
        ROOT/'tools/reference/native_parser_paired_shadow_1110.s',
        ROOT/'tools/audit/prepare_thomas_natural_host_1031_v3.py',
        ROOT/'tools/audit/compose_smb2_postbg_mirror_1113.py',
        ROOT/'docs/qa/allocations/smb2-postbg-mirrors-1113.json',
        ROOT/'src/smb2_roster_audio_writers.inc')
    return {Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes()) for p in paths}


def image(raw):
    assert H(Path(C.__file__).read_bytes())==COMPOSER
    trial,proof=C.prototype(raw,parser=False)
    assert len(C.NEW_BRIDGE)==31 and len(C.CLEAR)==17
    return trial,proof


def flush(key,value,raw):
    trial,proposal=image(raw)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    receipt=json.loads(OUT.read_text()) if OUT.exists() else dict(
        passed=False,source_CPU_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(trial),proposal=proposal,stages={})
    assert receipt['parent_SHA256']==H(raw) and receipt['candidate_SHA256']==H(trial)
    receipt['stages'][key]=value
    receipt['source_SHA256']=bindings()
    receipt['passed']=False
    OUT.write_text(json.dumps(receipt,indent=2)+'\n')
    print('NATIVE_FUNDER_STAGE '+json.dumps(dict(key=key,result=value),separators=(',',':')),flush=True)


def run(c,stop,bound=2500000):
    for _ in range(bound):
        if (c.pc,c.sp)==stop:
            c.memory.joint_last_Main=regs(c)
            return
        c.memory.funding_running_pc=point(c)
        c.step()
    raise AssertionError(('Fixed funder continuation bound',point(c),c.sp,stop))


def equal(a,z,label):
    J.equal(a.memory,z.memory,label,registers=(regs(a),regs(z)))
    assert peek(a.memory,0x100,0x17b)==peek(z.memory,0x100,0x17b),(label,'all native0100..017A')
    assert a.memory.joint_io_writes==z.memory.joint_io_writes,(label,'all ordered mapper/hardware writes')


@contextmanager
def dead_watch(pair,label):
    """Watch only differing history below the genuine current SP, no masks."""
    a,z=pair
    assert a.sp==z.sp
    tracked={at for at in range(0x17b,0x101+a.sp)
             if list.__getitem__(a.memory,at)!=list.__getitem__(z.memory,at)}
    models=[a.memory,z.memory]
    typ=type(models[0]);get=typ.__getitem__;put=typ.__setitem__
    written=[set(),set()];events=[]
    def locate(m,key):
        side=next((i for i,q in enumerate(models) if m is q),None)
        if side is not None and isinstance(key,int) and 0<=key<0x2000:
            at=key&0x7ff
            if at in tracked:return side,at
        return None
    def read(m,key):
        hit=locate(m,key)
        if hit is not None:
            side,at=hit
            assert at in written[side],(label,'retired history read before overwrite',side,hex(key),hex(at),getattr(m,'funding_running_pc',None))
            events.append(('r',side,at))
        return get(m,key)
    def write(m,key,value):
        hit=locate(m,key)
        if hit is not None:
            side,at=hit;written[side].add(at);events.append(('w',side,at))
        return put(m,key,value)
    proof=dict(tracked=[f'{i:04X}' for i in sorted(tracked)],read_before_overwrite=0)
    with patch.object(typ,'__getitem__',read),patch.object(typ,'__setitem__',write):
        yield proof
    both=set.intersection(*written)
    proof.update(overwritten_before_read=[f'{i:04X}' for i in sorted(both)],
                 remaining_unread=[f'{i:04X}' for i in sorted(tracked-both)],events=len(events))


class Recorder:
    def __init__(self,holder=None):
        self.holder={} if holder is None else holder
    def run(self,c,stop):
        pending=[]
        for _ in range(2500000):
            if (c.pc,c.sp)==stop:
                for seed in pending:seed.memory.funding_Main_stop=stop
                c.memory.joint_last_Main=regs(c)
                return
            tag,pc=point(c)
            key='bridge' if tag in (247,248,253,255) and pc==0xe5cc else 'clear' if (tag,pc)==(254,0x908b) else None
            if key is not None and key not in self.holder:
                seed=Shared.clone(c);self.holder[key]=seed;pending.append(seed)
            c.memory.funding_running_pc=point(c);c.step()
        raise AssertionError(('Actual native frame capture bound',point(c)))


def captures(raw,name):
    holder={}
    with patch.object(P.E,'Cold',lambda:Recorder(holder)):
        m=P.start(raw,name)
    live={}
    B.main_step(m,0,Recorder(live))
    assert 'bridge' in live,(name,'Actual native1:A173 bridge not reached')
    assert peek(live['bridge'].memory,0x101+live['bridge'].sp,0x103+live['bridge'].sp)==bytes.fromhex('75a1')
    return m,live['bridge'],holder.get('clear')


def callback(seed,raw,trial,kind):
    c=Shared.clone(seed,trial)
    stop=(0xa176,seed.sp+2) if kind=='bridge' else (0x908e,seed.sp)
    begin=c.processorCycles
    run(c,stop)
    return c,c.processorCycles-begin


def finish_pair(pair,seed,label):
    main_stop=seed.memory.funding_Main_stop
    with dead_watch(pair,label) as history:
        for c in pair:run(c,main_stop)
        equal(*pair,(label,'current complete Main'))
        for c in pair:
            J.clear(c.memory);B.main_step(c.memory,0,Recorder())
            c.a,c.x,c.y,c.p,c.sp,c.pc=c.memory.joint_last_Main
        equal(*pair,(label,'next normal NMI and complete Main'))
    return history


def callbacks(raw,names=NAMES):
    trial,proposal=image(raw);rows=[]
    with T.context():
        for name in names:
            models=[P.start(code,name) for code in (raw,trial)]
            main=[]
            for phase,pad in (('idle',0),('Right',1),('Right+A',129),('release',0)):
                costs=[]
                for m in models:
                    J.clear(m);cost,_=B.main_step(m,pad,Recorder());costs.append(cost)
                # Construct CPUs only to compare the actual completed endpoints.
                cp=[]
                for m in models:
                    c=N.NesMPU(memory=m,pc=0);c.a,c.x,c.y,c.p,c.sp,c.pc=m.joint_last_Main;cp.append(c)
                equal(*cp,(name,phase,'separate cold complete Main'))
                main.append(dict(phase=phase,cycles=costs,saved=costs[0]-costs[1]))
            _,seed,_=captures(raw,name)
            pair=[];costs=[]
            for code in (raw,trial):
                c,cost=callback(seed,raw,code,'bridge');pair.append(c);costs.append(cost)
            equal(*pair,(name,'genuine1:A173 toA176'))
            history=finish_pair(pair,seed,(name,'bridge'))
            row=dict(name=name,raw=N.get(seed.memory,'SelectedCharacter'),
                entry_AXYP_SP=list(regs(seed)),NmiDisable=N.get(seed.memory,'NmiDisable'),
                caller_return='native1:A176',cycles=costs,saved=costs[0]-costs[1],
                independent_cold_Main=main,dead_history=history)
            rows.append(row);flush('callback_'+name,row,raw)
    return dict(passed=True,rows=rows,actual_Main=4*len(rows),source_CPU_only=True)


def interrupt(c,kind):
    before=regs(c);resume=c.pc,c.sp
    live=peek(c.memory,0x101+c.sp,0x200);smc=peek(c.memory,0x140,0x17b)
    getattr(c,kind)();run(c,resume,1000000)
    arch=lambda r:r[:3]+(r[3]&0xef,)+r[4:]
    assert arch(before)==arch(regs(c)),(kind,'RTI AXYP/SP/PC',before,regs(c))
    assert live==peek(c.memory,0x101+c.sp,0x200),(kind,'own interrupted liveframe')
    assert smc==peek(c.memory,0x140,0x17b),(kind,'all transport SMC restored')


def path(seed,code,kind):
    c=Shared.clone(seed,code)
    stop=(0xa176,seed.sp+2) if kind=='bridge' else (0x908e,seed.sp)
    cuts={}
    for _ in range(200000):
        if (c.pc,c.sp)==stop:return c,cuts,stop
        tag,pc=point(c)
        watched=(0xe5cc<=pc<0xe5fd and tag in (247,248,253,255))
        if kind=='bridge' and N.get(seed.memory,'SelectedCharacter')==3:
            watched |= tag==254 and (0x9237<=pc<=0x92d4 or 0x92ee<=pc<=0x9348)
        if kind=='clear': watched |= (tag,pc)==(254,0x908b) or tag==130 and 0xbfdd<=pc<0xbfee
        if watched:
            # Repeated clear rows have distinct store addresses/borrow outcomes.
            key=(tag,pc,c.y if kind=='clear' else -1,c.p&5)
            if key not in cuts:cuts[key]=Shared.clone(c)
        c.memory.funding_running_pc=point(c);c.step()
    raise AssertionError(('Native callback path bound',kind,point(c),c.sp))


def bridge_reference(seed,code,cut,old_to_new=False):
    """Reach genuine corresponding cuts, retaining each implementation's frame."""
    c=Shared.clone(seed,code);pc=cut.pc;bill=N.get(seed.memory,'SelectedCharacter')==3
    if old_to_new:
        if pc in (0xe5d9,0xe5da,0xe5db,0xe5dd):want=0xe5d9
        elif pc in (0xe5e0,0xe5e1,0xe5e2):want=0xa176
        elif pc in (0xe5e3,0xe5e6):want=0xe5dc
        elif 0xe5e9<=pc<0xe5f8:want=pc-13
        else:want=pc
    else:
        if pc==0xe5d9 and bill:want=0xe5d9
        elif 0xe5dc<=pc<0xe5eb:want=pc+13
        else:want=pc
    stop=(0xa176,seed.sp+2)
    for _ in range(200000):
        if c.pc==want and (c.pc<0xe000 or point(c)[0]in(247,248,253,255)):
            # Same leaf instruction can recur; match actual logical arguments.
            if pc>=0xe000 or (c.x,c.y)==(cut.x,cut.y):return c
        if (c.pc,c.sp)==stop:break
        c.step()
    raise AssertionError(('Missing genuine bridge cut',hex(pc),hex(want),bill,point(c),c.sp))


def bridge_isr(raw,name):
    trial,proposal=image(raw)
    with T.context():
        _,seed,_=captures(raw,name)
        old,oldcuts,stop=path(seed,raw,'bridge')
        new,newcuts,_=path(seed,trial,'bridge')
        pairs=[]
        for key,cut in newcuts.items():pairs.append(('new',key,bridge_reference(seed,raw,cut),cut))
        # Removed instruction boundaries are independently exercised as well.
        for key,cut in oldcuts.items():
            if 0xe5d9<=cut.pc<0xe5e9:
                pairs.append(('old_removed',key,cut,bridge_reference(seed,trial,cut,True)))
        counts=Counter();history=set()
        for origin,key,left,right in pairs:
            for kind in ('irq','nmi'):
                if kind=='irq' and (left.p|right.p)&4:counts['masked_irq']+=1;continue
                pair=[Shared.clone(left,raw),Shared.clone(right,trial)]
                for c in pair:
                    J.clear(c.memory);interrupt(c,kind);run(c,stop)
                equal(*pair,(name,origin,key,kind,'native caller return'))
                proof=finish_pair(pair,seed,(name,origin,key,kind))
                history.update(proof['tracked']);counts[kind]+=1
        row=dict(passed=True,name=name,cut_pairs=len(pairs),new_cuts=len(newcuts),
                 old_removed_cuts=len(pairs)-len(newcuts),vectors=dict(counts),
                 dead_history=sorted(history),read_before_overwrite=0,
                 native0100_017A_all_SMC_liveframe_WRAM_IO_nextMain_exact=True,
                 B_bit_RTI_architecture_normalization_only=True,blanket_masks=0)
        flush('bridge_isr_'+name,row,raw);return row


def clear_alias(raw,alias):
    trial,proposal=image(raw)
    with T.context():
        _,_,seed=captures(raw,'BILL RIZER')
        assert seed is not None,'Actual native FE908B cold-column call not observed'
        seed=Shared.clone(seed,raw);seed.memory.raw_page(3,alias|128)
        pair=[];cost=[]
        for code in(raw,trial):
            c,cycles=callback(seed,raw,code,'clear');pair.append(c);cost.append(cycles)
        equal(*pair,('Clear source column',alias))
        history=finish_pair(pair,seed,('Clear source column',alias))
        _,cuts,stop=path(seed,trial,'clear');counts=Counter();allhistory=set(history['tracked'])
        for key,cut in cuts.items():
            left=Shared.clone(seed,raw)
            if cut.pc==0x908b:want=0x908b
            else:want=0xbfdd+(cut.pc-0xe5eb)
            for _ in range(200000):
                if left.pc==want and left.y==cut.y and left.sp==cut.sp:break
                left.step()
            else:raise AssertionError(('Missing original clear row',key,hex(want)))
            for kind in('irq','nmi'):
                if kind=='irq' and(left.p|cut.p)&4:counts['masked_irq']+=1;continue
                pair=[Shared.clone(left,raw),Shared.clone(cut,trial)]
                for c in pair:
                    J.clear(c.memory);interrupt(c,kind);run(c,stop)
                equal(*pair,('Clear alias',alias,key,kind))
                proof=finish_pair(pair,seed,('Clear alias',alias,key,kind))
                allhistory.update(proof['tracked']);counts[kind]+=1
        row=dict(passed=True,E_alias=alias,cuts=len(cuts),vectors=dict(counts),
            actual_column_entry_AXYP_SP=list(regs(seed)),
            NmiDisable=N.get(seed.memory,'NmiDisable'),cycles=cost,
            whole17B_original_branch_offsets_and_stores_exact=True,
            source_API_alias_supplement_not_natural_DMC_sample=True,
            genuine_cold_Main_column_inputs=True,dead_history=sorted(allhistory),
            read_before_overwrite=0,all_native_0100_017A_SMC_liveframe_WRAM_IO_nextMain_exact=True)
        flush('clear_alias_'+str(alias),row,raw);return row


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stage',choices=('callbacks','bridge-isr','clear'),required=True)
    ap.add_argument('--names',nargs='+',default=NAMES)
    ap.add_argument('--alias',type=int,choices=ALIASES,default=127)
    args=ap.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=T.ROM.read_bytes();assert H(raw)==C.PARENT
    if args.stage=='callbacks':result=callbacks(raw,args.names)
    elif args.stage=='bridge-isr':result=[bridge_isr(raw,name) for name in args.names]
    else:result=clear_alias(raw,args.alias)
    print('NATIVE_FUNDER_RESULT '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':main()
