"""Inspect/prove source-bound pending SFC phases of the FF draw shortcut.

Fixtures stay in memory. This supplement is separate from the immutable
changed-prefix ISR proof; no broad mapper or private-state comparison mask.
"""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os

import check_shared_ff_hot_draw_isr_1203 as Core
import check_shared_parser_mapper_1203 as Prior

B,C,T,F=Core.B,Core.C,Core.T,Core.F
Clone=B.Clone
H=lambda q:sha256(q).hexdigest()
SOURCE=Path(__file__).read_bytes()
PCS=(0x15d,0x160,0x161,0x163,0x166,0x169,0x16b,0x16e,0x171,0x172,0x175,0x178,0x17a)
RESTORES=dict(Prior.RESTORES)


class Bus(T.AuditBus):
    def __init__(self,*a,**kw):
        self.pending_vector=False;self.pending_own_view=False;self.pending_site=None
        super().__init__(*a,**kw)
    def __setitem__(self,key,value):
        if self.pending_vector and key==0x5115:
            self.pending_own_view=False
            if self.pending_site in RESTORES and value==self.pending_logical_A:
                pc=self.pending_site[1];signature=T.peek(self,pc-4,pc+3).hex()
                assert signature==RESTORES[self.pending_site],('Own-A restore bytes',self.pending_site,signature)
                self.pending_restores.append((len(self.joint_io_writes),self.pending_site,signature,value))
                self.pending_own_view=True
        return super().__setitem__(key,value)
    def __getitem__(self,key):
        if self.pending_vector and self.pending_own_view:
            assert not isinstance(key,int)or not 0xa000<=key<0xc000,('ISR reads restored interrupted A view',self.pending_site,key)
        return super().__getitem__(key)


class CPU(T.AuditCPU):
    def step(self):
        if isinstance(self.memory,Bus):self.memory.pending_site=T.point(self)
        return super().step()


@contextmanager
def context():
    with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
            patch.object(T.W,'ControllerBus',Bus):yield


def pending(c):
    return c.pc in PCS or T.point(c)[0]==0xff and 0xfe2f<=c.pc<0xfe40


def capture(raw,name):
    m=T.Q.P.start(raw,name)
    for _ in range(16):T.B.main_step(m,0,T.Trace())
    cap=B.Capture();T.B.main_step(m,0,cap)
    assert len(cap.seeds)==1
    return cap.seeds[0],cap.stop


def walk(seed,code):
    c=Clone.clone(seed,code);T.clear(c.memory);cuts=[];stop,saved=B.callback_stop(seed)
    for _ in range(20000):
        if(c.pc,c.sp)==stop:return c,cuts
        if pending(c):
            cuts.append(Clone.clone(c))
        c.step()
    raise AssertionError(('Pending SFC trace bound',T.point(c)))


def describe(c):
    m=c.memory
    return dict(point=T.point(c),regs=T.regs(c),maps=list(m.rawtags),shadow=list.__getitem__(m,0x145),
        bank=list.__getitem__(m,0x162),target=list.__getitem__(m,0x16c)|list.__getitem__(m,0x16d)<<8,
        maps_so_far=[v for at,v in m.joint_io_writes if at==0x5115])


def inspect(raw,name):
    image=C.compose(raw)
    with T.context():
        seed,main_stop=capture(raw,name)
        traces=[walk(seed,q)for q in(raw,image)]
    return dict(parent_SHA256=H(raw),candidate_SHA256=H(image),source_CPU_only=True,
        rows=[[describe(c)for c in cuts]for end,cuts in traces],
        source_SHA256=H(SOURCE),Mesen=False,ROM_files=0,output_files=0,qualified=False)


def normalize_prefix(events,removed):
    return[q for i,q in enumerate(events)if i not in removed]


def prestate(a,z,label):
    aa,zz=a.memory,z.memory
    # These are explicit transient SFC transport fields, not application
    # state. Their exact values remain in every phase witness and each own
    # ISR must restore all33 bytes literally. No final comparison masks them.
    differences=[i for i in range(0x8000)if not 0x17b<=i<0x200 and list.__getitem__(aa,i)!=list.__getitem__(zz,i)]
    assert set(differences)<={0x145,0x162,0x16a,0x16c,0x16d,0x179,0x5115},(label,'Application prefix differences',differences)
    assert tuple(map(bytes,aa.ram))==tuple(map(bytes,zz.ram)),(label,'Every private byte')
    for field in('joint_reads','joint_oam_dma','ppu_log','ram_writes'):
        assert getattr(aa,field)==getattr(zz,field),(label,'Same completed application phase',field)
    assert(a.p&4)==(z.p&4)
    return differences


def interrupt(c,kind,value):
    m=c.memory;before=T.regs(c);stop=c.pc,c.sp
    assert list.__getitem__(m,0x139)==255
    live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    maps=tuple(m.rawtags);shadow=list.__getitem__(m,0x145)
    if kind=='irq':
        list.__setitem__(m,0x5204,value)
        if c.p&4:return None
    begin=len(m.joint_io_writes);m.pending_vector=True;m.pending_own_view=True
    m.pending_logical_A=shadow;m.pending_restores=[]
    try:getattr(c,kind)();T.execute(c,stop)
    finally:m.pending_vector=False
    assert T.regs(c)==before,(kind,'Literal individual RTI',before,T.regs(c))
    assert T.peek(m,0x101+c.sp,0x200)==live and T.peek(m,0x15a,0x17b)==smc
    assert list.__getitem__(m,0x145)==shadow and tuple(m.rawtags)[::2]==maps[::2]and m.rawtags[3]==maps[3]
    if maps[1]!=shadow:
        assert c.pc in(0x166,0x175)and m.rawtags[1]in(maps[1],shadow)
    else:assert m.rawtags[1]==maps[1]
    end=len(m.joint_io_writes);events=list(m.joint_io_writes[begin:end]);restores=list(m.pending_restores)
    for index,site,signature,logical in restores:
        assert m.joint_io_writes[index]==(0x5115,logical)==(0x5115,shadow)
        events[index-begin]=(0x5115,'source-bound interrupted logical A')
    amaps=[i for i,(at,value)in enumerate(m.joint_io_writes[begin:end],begin)if at==0x5115]
    if kind=='irq':assert not amaps
    elif amaps:assert restores and restores[-1][0]==amaps[-1]
    return dict(begin=begin,end=end,events=events,restores=restores)


def compare(pair,saved,vectors,label):
    a,z=(c.memory for c in pair);assert vectors[0]['events']==vectors[1]['events'],(label,'All ordered ISR events')
    event_lists=[list(m.joint_io_writes)for m in(a,z)]
    maps=[]
    for rows,vector in zip(event_lists,vectors):
        for index,site,signature,value in vector['restores']:
            assert rows[index]==(0x5115,value);rows[index]=(0x5115,'source-bound interrupted logical A')
        maps.append([(i,v)for i,(at,v)in enumerate(rows)if at==0x5115 and not vector['begin']<=i<vector['end']])
    old,new=maps
    assert[v for i,v in old][:2]==[0xfc,0xcf]and[v for i,v in old][-2:]==[0xcf,saved]
    assert[v for i,v in new][0]==0xbe and[v for i,v in new][-1]==saved
    removed={old[0][0],old[1][0],old[-2][0]};assert len(removed)==3
    event_lists[0]=normalize_prefix(event_lists[0],removed)
    assert event_lists[0]==event_lists[1],(label,'Only3 exact retired transport maps plus bound own-A value')
    original=[m.joint_io_writes for m in(a,z)]
    try:
        for m,rows in zip((a,z),event_lists):m.joint_io_writes=rows
        T.equal(a,z,label,[T.regs(c)for c in pair])
    finally:
        for m,rows in zip((a,z),original):m.joint_io_writes=rows
    cells={i for i in range(0x17b,0x200)if list.__getitem__(a,i)!=list.__getitem__(z,i)}
    assert all(i<=0x100+pair[0].sp for i in cells)
    # Observation lists alone are normalized for the enclosing comparison;
    # CPU/game state and real mapper state are never changed.
    for m,rows in zip((a,z),event_lists):m.joint_io_writes=rows
    return cells


def qualify(raw,name='FF FIGHTER',limit=None):
    image=C.compose(raw);counts=Counter();witness=[];retired=set();unread=set();restores=Counter()
    for site,encoded in RESTORES.items():
        if site[0]<0:continue
        at=C.off(site[0],site[1]-4);assert raw[at:at+7].hex()==encoded,(site,'Current restore guard')
    with context():
        seed,main_stop=capture(raw,name);stop,saved=B.callback_stop(seed)
        old,old_cuts=walk(seed,raw);trial,cuts=walk(seed,image)
        old_maps=[i for i,(at,value)in enumerate(old.memory.joint_io_writes)if at==0x5115]
        assert[old.memory.joint_io_writes[i][1]for i in old_maps][:2]==[0xfc,0xcf]
        removed={old_maps[0],old_maps[1],old_maps[-2]}
        selected=cuts if limit is None else cuts[:limit]
        for ordinal,cut in enumerate(selected):
            options=[c for c in old_cuts if T.point(c)==T.point(cut)and(c.p&4)==(cut.p&4)
                and normalize_prefix(c.memory.joint_io_writes,removed)==cut.memory.joint_io_writes
                and c.memory.ram_writes==cut.memory.ram_writes and c.memory.joint_reads==cut.memory.joint_reads]
            assert options,(name,'No source/ordered-prefix phase',describe(cut))
            def score(c):
                return(sum(x!=y for x,y in zip(T.peek(c.memory,0x15a,0x17b),T.peek(cut.memory,0x15a,0x17b))),
                    sum(x!=y for x,y in zip(c.memory.rawtags,cut.memory.rawtags)),abs(c.sp-cut.sp))
            reference=min(options,key=score)
            changed=prestate(reference,cut,(name,ordinal,T.point(cut)))
            witness.append(dict(candidate=describe(cut),original=describe(reference),transient_transport_fields=changed))
            for kind,value in(('nmi',0),('irq',0),('irq',128)):
                pair=[Clone.clone(reference,raw),Clone.clone(cut,image)]
                # Retain the genuine source hardware/application prefix.
                for c,source in zip(pair,(reference,cut)):
                    for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
                        setattr(c.memory,field,list(getattr(source.memory,field)))
                vectors=[interrupt(c,kind,value)for c in pair]
                assert(vectors[0]is None)==(vectors[1]is None)
                if vectors[0]is None:counts['masked_irq']+=1;continue
                for c in pair:T.execute(c,stop)
                label=(name,ordinal,T.point(cut),kind,value)
                cells=compare(pair,saved,vectors,label);retired.update(cells)
                unread.update(Core.continuation(pair,main_stop,set(),cells,label))
                restores.update(str(site)for vector in vectors for index,site,encoded,logical in vector['restores'])
                counts[f'{kind}_{value}']+=1
            if(ordinal+1)%8==0:print('FF_HOT_PENDING_PROGRESS '+json.dumps(dict(name=name,cuts=ordinal+1,vectors=dict(counts))),flush=True)
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),name=name,pairs=sum(v for k,v in counts.items()if k!='masked_irq'),
        cuts=len(cuts),tested_cuts=len(selected),phase_witnesses=witness,vectors=dict(counts),
        retired_pending_union=sorted(retired),remaining_unread_retired_cells=sorted(unread),retired_read_before_overwrite=0,
        individual_RTI_full_rawP_registers_live_frame_all33SMC=True,
        callback_current_and_next_Main_normal_NMI_all_state_no_footer_masks=True,
        exact3_foreground_mapper_removals_and_only_signature_bound_own_A_restore_values=True,
        own_A_restore_sites=dict(restores),no_restored_A_view_read_until_RTIReturn_or_next_map=True,
        future_stack_reader_gate_required=True,observed_retired_history_not_claimed_overwritten=True,
        source_CPU_only=True,Mesen=False,ROM_files=0,output_files=0,
        source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,Core.__file__,Prior.__file__,B.__file__,C.__file__)},
        scope='Every reached common pending-SFC phase in a genuine busy selected22 draw callback. Original counterpart has same actual source PC, actual I and exact retained hardware/application prefix; SFC operands/maps/stack phase are explicit. Full application/private state is strict at callback/current/nextMain. Only exact CurrentBank own-A restore values use a source-bound relation, with no A-view read before RTI/nextmap.')


def flush(name,result,before):
    assert Path(__file__).read_bytes()==SOURCE and all(H(Path(p).read_bytes())==h for p,h in before.items())
    data=json.loads(F.OUTPUT.read_text());assert data['candidate_SHA256']==C.CANDIDATE and name not in data['stages']
    data['stages'][name]=dict(result=result,executed_checker_SHA256=H(SOURCE),executed_checker_source=SOURCE.decode(),bindings=before,pre_post_python_dependencies_verified=True)
    with F.OUTPUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('FF_HOT_PENDING_STAGE '+json.dumps(dict(stage=name,SHA256=H(F.OUTPUT.read_bytes()),pairs=result['pairs'])),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',default='FF FIGHTER')
    parser.add_argument('--inspect',action='store_true');parser.add_argument('--limit',type=int);parser.add_argument('--save',action='store_true')
    args=parser.parse_args();raw=B.parent_input();before=F.bindings()
    result=inspect(raw,args.name)if args.inspect else qualify(raw,args.name,args.limit)
    if args.save:flush('ISR_pending_'+args.name.replace(' ','_'),result,before)
    else:print('FF_HOT_PENDING '+json.dumps(result,separators=(',',':')),flush=True)
