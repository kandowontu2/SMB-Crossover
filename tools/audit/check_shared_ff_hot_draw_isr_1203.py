"""Changed-frontend IRQ/busy-NMI source proof, no mapper/state waiver.

The two algorithms are paired at the same SFC-publication phase before
their first mapper transaction. Individual RTI must restore the literal
registers, live frame and all33 SFC bytes. Complete callback, current Main
and next normal-NMI/Main comparisons retain all private state and hardware.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os

import check_shared_ff_hot_draw_callback_1203 as B
import check_shared_ff_hot_draw_callbacks_1203 as F
import check_shared_ff_hot_draw_main_1203 as Main

C,T,Clone=B.C,B.T,B.Clone
H=lambda q:sha256(q).hexdigest()
SOURCE=Path(__file__).read_bytes()
SLOTS=(0x16c,0x16d,0x162,0x16a)


def trace(seed,code):
    c=Clone.clone(seed,code);T.clear(c.memory);phase=[];cuts=[]
    stop,_=B.callback_stop(seed)
    for _ in range(20000):
        if(c.pc,c.sp)==stop:return c,cuts
        here=T.point(c)
        changed=here[0]==C.TAG and C.START<=c.pc<C.END
        if changed:cuts.append((tuple(phase),Clone.clone(c)))
        publication=None
        if changed and c.memory[c.pc]==0x8d:
            at=c.memory[c.pc+1]|c.memory[c.pc+2]<<8
            if at in SLOTS:publication=at
        c.step()
        if publication is not None:phase.append(publication)
    raise AssertionError(('Frontend trace bound',T.point(c),c.sp))


def prestate(a,z,phase,label):
    aa,zz=a.memory,z.memory
    left,right=list(T.J.state(aa)),list(T.J.state(zz))
    assert left[:1]==right[:1]and left[2:]==right[2:],(label,'All non-SFC application state')
    assert T.peek(aa,0x100,0x140)==T.peek(zz,0x100,0x140)
    differences=[at for at in range(0x140,0x17b)if list.__getitem__(aa,at)!=list.__getitem__(zz,at)]
    assert set(differences)<=set(phase)&set(SLOTS),(label,'Only published SFC operands',differences,phase)
    owner=list.__getitem__(aa,0x6002);assert owner==list.__getitem__(zz,0x6002)
    for at in differences:
        assert owner==22 and at in(0x162,0x16c,0x16d)
        values={0x162:(0xfc,0xbe),0x16c:(0xa2,0x06),0x16d:(0xa1,0xb4)}
        assert(list.__getitem__(aa,at),list.__getitem__(zz,at))==values[at]
    for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
        assert getattr(aa,field)==getattr(zz,field),(label,'Literal publication prefix',field)
    assert(a.p&4)==(z.p&4),(label,'Same actual I admission')


def interrupt(c,kind,pending):
    m=c.memory;assert list.__getitem__(m,0x139)==255,'Actual busy Main only'
    before=T.regs(c);stop=c.pc,c.sp
    live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    maps=tuple(m.rawtags);shadow=list.__getitem__(m,0x145)
    if kind=='irq':
        list.__setitem__(m,0x5204,pending)
        if c.p&4:return None
    begin=len(m.joint_io_writes)
    getattr(c,kind)();T.execute(c,stop)
    assert T.regs(c)==before,(kind,'Full individual RTI AXYP/PC/SP',before,T.regs(c))
    assert T.peek(m,0x101+c.sp,0x200)==live,(kind,'Individual live frame')
    assert T.peek(m,0x15a,0x17b)==smc,(kind,'All33 SFC bytes')
    assert tuple(m.rawtags)==maps and list.__getitem__(m,0x145)==shadow,(kind,'Literal mapper/shadow return')
    return begin,len(m.joint_io_writes)


def compare_callback(pair,saved,intervals,label):
    a,z=(c.memory for c in pair)
    io=[q.joint_io_writes for q in(a,z)]
    for m,(begin,end)in zip((a,z),intervals):assert 0<=begin<=end<=len(m.joint_io_writes)
    assert io[0][slice(*intervals[0])]==io[1][slice(*intervals[1])],(label,'Every literal vector I/O transaction')
    maps=[]
    for events,(begin,end)in zip(io,intervals):
        maps.append([(i,v)for i,(at,v)in enumerate(events)if at==0x5115 and not begin<=i<end])
    old,new=maps;old_values=[v for i,v in old];new_values=[v for i,v in new]
    assert old_values[:2]==[0xfc,0xcf]and old_values[-2:]==[0xcf,saved],old_values
    assert new_values[0]==0xbe and new_values[-1]==saved,new_values
    remove={old[0][0],old[1][0],old[-2][0]};assert len(remove)==3
    normalized=[q for i,q in enumerate(io[0])if i not in remove]
    assert normalized==io[1],(label,'Only exact3 foreground mapper removals')
    original=a.joint_io_writes
    try:
        a.joint_io_writes=normalized
        T.equal(a,z,label,[T.regs(c)for c in pair])
    finally:a.joint_io_writes=original
    cells={i for i in range(0x17b,0x200)if list.__getitem__(a,i)!=list.__getitem__(z,i)}
    assert all(i<=0x100+pair[0].sp for i in cells)
    return cells,remove


def continuation(pair,main_stop,remove,cells,label):
    memories=[c.memory for c in pair];typ=type(memories[0]);read=typ.__getitem__;write=typ.__setitem__
    written=[set(),set()]
    def locate(m,key):
        if not isinstance(key,int)or not 0<=key<0x2000:return None
        side=next((i for i,q in enumerate(memories)if q is m),None)
        at=key&0x7ff
        return(side,at)if side is not None and at in cells else None
    def rd(m,key):
        found=locate(m,key)
        if found is not None:
            side,at=found;assert at in written[side],(label,'Retired read before overwrite',hex(key))
        return read(m,key)
    def wr(m,key,value):
        found=locate(m,key)
        if found is not None:written[found[0]].add(found[1])
        return write(m,key,value)
    with patch.object(typ,'__getitem__',rd),patch.object(typ,'__setitem__',wr):
        for c in pair:
            T.execute(c,main_stop);c.memory.joint_last_Main=T.regs(c)
        original=memories[0].joint_io_writes
        try:
            memories[0].joint_io_writes=[q for i,q in enumerate(original)if i not in remove]
            T.equal(*memories,(label,'Current complete Main'),[T.regs(c)for c in pair])
        finally:memories[0].joint_io_writes=original
        with Main.observation():
            traces=[Main.Trace(),Main.Trace()];cost=[]
            for m,tr in zip(memories,traces):
                T.clear(m);cost.append(T.B.main_step(m,0,tr))
            Main.compare(*memories,(label,'Next normal NMI and Main'),[tr.end for tr in traces])
            assert cost[0][1]==cost[1][1],(label,'Next actual NMI cost')
    return sorted(cells-set.intersection(*written))


def qualify(raw,name='FF FIGHTER',limit=None):
    image=C.compose(raw);counts=Counter();witness=[];pending=set();unread=set()
    with T.context():
        completed,captured,entry=B.capture(raw,name)
        seed=captured.seeds[0];stop,saved=B.callback_stop(seed);main_stop=captured.stop
        old,old_cuts=trace(seed,raw);trial,new_cuts=trace(seed,image)
        by_phase={}
        for phase,c in old_cuts:by_phase.setdefault((phase,c.p&4),[]).append(c)
        selected=new_cuts if limit is None else new_cuts[:limit]
        for phase,cut in selected:
            options=by_phase[phase,cut.p&4]
            reference=min(options,key=lambda q:abs(q.sp-cut.sp))
            prestate(reference,cut,phase,(name,T.point(cut)))
            witness.append(dict(candidate=T.regs(cut),original=T.regs(reference),phase=list(phase)))
            for kind,value in(('nmi',0),('irq',0),('irq',128)):
                pair=[Clone.clone(reference,raw),Clone.clone(cut,image)]
                for c in pair:T.clear(c.memory)
                intervals=[interrupt(c,kind,value)for c in pair]
                assert(intervals[0]is None)==(intervals[1]is None)
                if intervals[0]is None:counts['masked_irq']+=1;continue
                for c in pair:T.execute(c,stop)
                label=(name,T.point(cut),kind,value)
                cells,remove=compare_callback(pair,saved,intervals,label)
                pending.update(cells)
                unread.update(continuation(pair,main_stop,remove,cells,label))
                counts[f'{kind}_{value}']+=1
            if len(witness)%8==0:
                print('FF_HOT_ISR_PROGRESS '+json.dumps(dict(name=name,cuts=len(witness),vectors=dict(counts))),flush=True)
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),name=name,pairs=sum(v for k,v in counts.items()if k!='masked_irq'),
        actual_entry=entry,actual_NmiDisable=255,candidate_reached_prefix_cuts=len(new_cuts),tested_cuts=len(selected),
        vectors=dict(counts),phase_witnesses=witness,retired_pending_union=sorted(pending),
        remaining_unread_retired_cells=sorted(unread),retired_read_before_overwrite=0,
        exact_individual_RTI_AXYP_PC_SP_live_frame_and_all33SMC=True,
        callback_current_Main_following_normal_NMI_Main_all_private_and_ordered_IO_exact=True,
        changed_IO_only_exact3_completed_foreground_maps=True,ISR_IO_literal=True,
        additional_state_mapper_footer_masks=[],future_stack_reader_gate_required=True,
        observed_retired_history_not_claimed_overwritten=True,
        scope='Reached changed-prefix instructions of a genuine selected22 busy-Main call. Same ordered SFC-publication phase, actual I flag, no fabricated ready state. Pending common-SFC cuts are a separate obligation.',
        source_CPU_only=True,Mesen=False,ROM_files=0,output_files=0,
        source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,B.__file__,F.__file__,Main.__file__,C.__file__)})


def flush(name,result,before):
    assert Path(__file__).read_bytes()==SOURCE and all(H(Path(p).read_bytes())==h for p,h in before.items())
    data=json.loads(F.OUTPUT.read_text());assert data['candidate_SHA256']==C.CANDIDATE
    assert name not in data['stages']
    data['stages'][name]=dict(result=result,executed_checker_SHA256=H(SOURCE),executed_checker_source=SOURCE.decode(),
        bindings=before,pre_post_python_dependencies_verified=True)
    with F.OUTPUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('FF_HOT_ISR_STAGE '+json.dumps(dict(stage=name,SHA256=H(F.OUTPUT.read_bytes()),pairs=result['pairs'])),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--names',nargs='+',default=['FF FIGHTER'])
    parser.add_argument('--limit',type=int);parser.add_argument('--save',action='store_true');args=parser.parse_args()
    raw=B.parent_input()
    for name in args.names:
        before=F.bindings();result=qualify(raw,name,args.limit)
        if args.save:flush('ISR_prefix_'+name.replace(' ','_'),result,before)
        else:print('FF_HOT_ISR '+json.dumps(result,separators=(',',':')),flush=True)
