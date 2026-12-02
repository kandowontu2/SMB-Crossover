"""Changed-C2 IRQ/busy-NMI continuations from genuine Main query frames.

Source CPU only, stdout only. No forged NmiDisable/Main marker, native run,
ROM, receipt, fixture or capture writer. Names may be split into bounded jobs.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import ctypes
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_collision_metadata_1202 as T
import check_shared_collision_metadata_ingress_1202 as Review
import check_shared_header_pair_1130 as Shared
import check_shared_a1_admission_1130 as A1
import check_shared_e0_ready_exit_1130 as E0

C,J,P,N,W = T.C,T.J,T.P,T.N,T.W
ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
peek=T.peek
point=T.point
REGS=lambda c:(c.a,c.x,c.y,c.p,c.sp,c.pc)
NAMED=((1,0x1ffa),(1,0x1ffb),(1,0x1ffd))


def run(c,stop,bound=3000000):
    for _ in range(bound):
        if(c.pc,c.sp)==stop:return
        if point(c)in((0xc2,C.START),(0xc2,C.BOX)):
            owner=N.get(c.memory,'SelectedCharacter')
            if c.a==owner and(owner==22 or owner>=27 and owner!=41):
                c.memory.metadata_isr_following_calls+=1
        c.memory.metadata_running_pc=point(c);c.step()
    raise AssertionError(('Metadata ISR continuation bound',point(c),c.sp,stop))


class NextMain:
    def run(self,c,stop):
        run(c,stop);c.memory.joint_last_Main=REGS(c)


def paths(seed,raw):
    c=Shared.clone(seed,raw);stop=T.callback_stop(c);frames=[]
    for _ in range(2500):
        if(c.pc,c.sp)==stop:return c,frames
        if c.pc==0x16b:
            target=list.__getitem__(c.memory,0x16c)|list.__getitem__(c.memory,0x16d)<<8
            tag=c.memory.rawtags[(target-0x8000)//8192] if target>=0x8000 else -1
            if(tag,target)not in T.IGNORED:
                c.step();return c,frames
        if point(c)[0]==0xc2:frames.append(Shared.clone(c))
        c.step()
    raise AssertionError(('ISR prefix bound',point(c),c.sp))


def changed(c):
    tag,pc=point(c)
    return tag==0xc2 and (C.START<=pc<C.END or C.BOX_HOOK<=pc<C.BOX_HOOK+3
        or any(base<=pc<base+len(code)for base,code in C.SHARED.values()))


def old_cut(cut,frames):
    """Match an actual old C2 phase; only forwarding target staging may differ.

    The new direct CF staging has no identical old PC: the old code staged
    its FC prefix first. No old register, flag, map, scope or stack is forged.
    Full converged callback/Main equality is checked after the real vectors.
    """
    matches=[]
    for old in frames:
        if old.sp!=cut.sp or(old.x,old.y)!=(cut.x,cut.y):continue
        if peek(old.memory,0x101+old.sp,0x200)!=peek(cut.memory,0x101+cut.sp,0x200):continue
        left,right=list(J.state(old.memory)),list(J.state(cut.memory))
        x,y=bytearray(left[1]),bytearray(right[1])
        for address in(0x16c,0x16d):x[address-0x140]=y[address-0x140]=0
        left[1],right[1]=bytes(x),bytes(y)
        if left!=right or peek(old.memory,0x100,0x140)!=peek(cut.memory,0x100,0x140):continue
        smc=sum(a!=b for a,b in zip(peek(old.memory,0x140,0x17b),peek(cut.memory,0x140,0x17b)))
        matches.append((smc,old.p!=cut.p,old.a!=cut.a,old))
    assert matches,('No genuine old C2 phase',point(cut),cut.sp,REGS(cut))
    return min(matches,key=lambda q:q[:3])[-1]


def interrupt(c,kind):
    m=c.memory
    assert list.__getitem__(m,0x139)==255,('Genuine busy Main only',point(c))
    if kind=='irq':assert not c.p&4,('Actual IRQ is masked',point(c),c.p)
    before=REGS(c);live=peek(m,0x101+c.sp,0x200);smc=peek(m,0x140,0x17b)
    maps=tuple(m.rawtags),peek(m,0x145,0x147),list.__getitem__(m,0x7da1)
    resume=c.pc,c.sp
    getattr(c,kind)();T.run(c,resume,bound=1000000)
    after=REGS(c)
    # B is not an architectural 6502 flag; py65 materializes it on RTI.
    arch=lambda r:r[:3]+(r[3]&0xef,)+r[4:]
    assert arch(before)==arch(after),('ISR foreground AXYP/PC/SP',kind,before,after)
    assert live==peek(m,0x101+c.sp,0x200),('ISR foreground live frame',kind,point(c))
    assert smc==peek(m,0x140,0x17b),('ISR all transport bytes',kind,point(c))
    assert maps==(tuple(m.rawtags),peek(m,0x145,0x147),list.__getitem__(m,0x7da1)),('ISR mappings',kind)


def residues(a,z,label,proof):
    """Every non-equal byte must have an individually bound overwrite proof."""
    left,right=J.state(a.memory),J.state(z.memory)
    assert left[:3]==right[:3]and left[4:]==right[4:],(label,'Non-private state')
    assert peek(a.memory,0x100,0x17b)==peek(z.memory,0x100,0x17b),(label,'Native page1/transport')
    assert REGS(a)==REGS(z),(label,'Callback AXYP/PC/SP',REGS(a),REGS(z))
    assert peek(a.memory,0x101+a.sp,0x200)==peek(z.memory,0x101+z.sp,0x200),(label,'Live stack')
    differences=[(bank,i,x,y)for bank in range(4)for i,(x,y)in enumerate(zip(*[q[3][bank]for q in(left,right)]))if x!=y]
    assert all((b,i)in NAMED for b,i,x,y in differences),(label,'Unexpected private difference',differences[:16])
    if differences:
        assert N.get(a.memory,'SelectedCharacter')==N.get(z.memory,'SelectedCharacter')==29
        assert proof and proof['transport']['passed']and proof['status']['passed']
        for b,i,x,y in differences:
            if i==0x1ffd:assert not(x^y)&~0xc3,(label,'Saved status outside NZCV',x,y)
    return {(b,i)for b,i,x,y in differences}


def retained_io(a,z,label,removed_fc=0,nmi_io=()):
    x,y=a.memory,z.memory
    assert x.joint_reads==y.joint_reads,(label,'Ordered IO reads')
    assert [(p,v)for p,v in x.joint_io_writes if p!=0x5115]==[(p,v)for p,v in y.joint_io_writes if p!=0x5115],(label,'Retained ordered IO')
    assert x.ppu_log==y.ppu_log and x.joint_oam_dma==y.joint_oam_dma,(label,'PPU/OAM')
    old=[(p,v)for p,v in x.joint_io_writes if 0x5114<=p<=0x5117]
    new=[(p,v)for p,v in y.joint_io_writes if 0x5114<=p<=0x5117]
    if removed_fc:
        prefix=[(p,v)for p,v in nmi_io if 0x5114<=p<=0x5117]
        assert old[:len(prefix)]==new[:len(prefix)]==prefix
        first=second=len(prefix);removed=0
        while first<len(old)and second<len(new):
            if old[first]==new[second]:first+=1;second+=1
            else:
                assert old[first:first+2]==[(0x5115,0xfc),new[second]] and new[second]==(0x5115,0xcf),(label,'Unexpected mapper transaction',old[first:first+4],new[second:second+3])
                first+=1;removed+=1
        assert first==len(old)and second==len(new)and removed==removed_fc,(label,'Observed eligible Hot-query map count',removed,removed_fc)
    else:assert old==new,(label,'Mapper writes')
    assert len(x.ram_writes)==len(y.ram_writes),(label,'Private write count')
    for first,second in zip(x.ram_writes,y.ram_writes):
        assert first[:2]==second[:2],(label,'Private write order')
        if first[2]!=second[2]:
            assert first[:2]in NAMED,(label,'Private write value',first,second)


@contextmanager
def watch(models,tracked,named,label):
    """Mirror-aware reads-before-overwrite; no RAM/footer bytes are erased."""
    kind=type(models[0]);get,put=kind.__getitem__,kind.__setitem__
    written=[set(),set()];events=[Counter(),Counter()]
    def locate(m,key):
        side=next((i for i,q in enumerate(models)if m is q),None)
        if side is None or not isinstance(key,int):return None
        if 0<=key<0x2000:
            address=key&0x7ff
            if address in tracked:return side,('native',address)
        elif 0x8000<=key<0x10000:
            raw=m.rawtags[(key-0x8000)//8192]
            field=raw&3,key&8191
            if not raw&128 and field in named:return side,field
        return None
    def read(m,key):
        found=locate(m,key)
        if found:
            side,field=found
            assert field in written[side],(label,'Read before overwrite',hex(key),field,getattr(m,'metadata_running_pc',None))
            events[side]['reads']+=1
        return get(m,key)
    def write(m,key,value):
        found=locate(m,key)
        if found:
            side,field=found;written[side].add(field);events[side]['writes']+=1
        return put(m,key,value)
    with patch.object(kind,'__getitem__',read),patch.object(kind,'__setitem__',write):
        yield dict(written=written,events=events)


def continuation(old,cut,seed,raw,image,kind,proof):
    a,z=Shared.clone(old,raw),Shared.clone(cut,image)
    stop=T.callback_stop(seed)
    for c in(a,z):J.clear(c.memory);interrupt(c,kind)
    assert a.memory.joint_reads==z.memory.joint_reads,('ISR ordered reads',point(cut),kind)
    assert a.memory.joint_io_writes==z.memory.joint_io_writes,('ISR ordered writes',point(cut),kind)
    nmi_io=tuple(a.memory.joint_io_writes)
    for c in(a,z):T.owning_boundary(c,stop)
    label=(N.get(seed.memory,'SelectedCharacter'),hex(seed.pc),hex(cut.pc),kind)
    named=residues(a,z,(label,'Unchanged owning boundary'),proof)
    owner=N.get(seed.memory,'SelectedCharacter')
    fast=int((owner==22 or owner>=27 and owner!=41)and seed.a==owner)
    retained_io(a,z,label,fast,nmi_io)
    tracked={i for i in range(0x17b,0x101+a.sp)if list.__getitem__(a.memory,i)!=list.__getitem__(z.memory,i)}
    for c in(a,z):c.memory.metadata_isr_following_calls=0
    with watch((a.memory,z.memory),tracked,named,label)as observed:
        for c in(a,z):run(c,stop)
        named_at_callback=residues(a,z,(label,'Real caller return'),proof)
        assert named_at_callback<=named,(label,'New callback residue')
        assert a.memory.metadata_isr_following_calls==z.memory.metadata_isr_following_calls
        retained_io(a,z,label,fast+a.memory.metadata_isr_following_calls,nmi_io)
        for c in(a,z):
            run(c,c.memory.metadata_full_main_stop)
            c.memory.joint_last_Main=REGS(c)
        named_at_main=residues(a,z,(label,'Original complete Main'),proof)
        assert named_at_main<=named
        assert a.memory.metadata_isr_following_calls==z.memory.metadata_isr_following_calls
        retained_io(a,z,label,fast+a.memory.metadata_isr_following_calls,nmi_io)
        for c in(a,z):
            J.clear(c.memory);c.memory.metadata_isr_following_calls=0
            P.B.main_step(c.memory,0,NextMain())
        assert a.memory.joint_last_Main==z.memory.joint_last_Main,(label,'Actual next Main register endpoint')
        T.endpoint(a,z,(label,'Next normal NMI and complete Main, every byte'))
        assert not residues(a,z,(label,'No named residue remains'),proof)
        assert a.memory.metadata_isr_following_calls==z.memory.metadata_isr_following_calls
        retained_io(a,z,(label,'Next NMI/Main IO'),a.memory.metadata_isr_following_calls)
        # After convergence every hardware/private write value is literal.
        assert a.memory.joint_reads==z.memory.joint_reads
        assert [(p,v)for p,v in a.memory.joint_io_writes if p!=0x5115]==[(p,v)for p,v in z.memory.joint_io_writes if p!=0x5115]
    return dict(named_fields=[(b,hex(i))for b,i in sorted(named)],
        dead_bytes=len(tracked),events=[dict(q)for q in observed['events']],
        unread_dead_bytes=[hex(i)for i in sorted(tracked)if not all(('native',i)in q for q in observed['written'])])


def bindings():
    files=(__file__,T.__file__,C.__file__,Review.__file__,J.__file__,P.__file__,
        Shared.__file__,A1.__file__,E0.__file__,N.__file__,W.__file__,P.B.__file__,
        J.Strict.__file__,P.O.UI.__file__,P.O.UI.F.__file__,
        'tools/reference/wwf_roster_native_support_v1.s','src/reset.s')
    return {str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(p).read_bytes())for p in files}


def qualify(raw,names):
    raw=bytes(raw);image=C.compose(raw);before=bindings()
    assert H(Path(Review.__file__).read_bytes())=='0ce54e21e7e2948691741c0eac147f7a33e9573e1140974bcccd99d0ee46608c'
    assert H(Path(C.__file__).read_bytes())==Review.COMPOSER
    rows=[];vectors=Counter();pcs=set();proof=None;skipped=[]
    with J.strict_context(),patch.object(P.W,'ControllerBus',J.ObservedBus),patch.object(P.E,'Cold',T.MainTrace):
        for name in names:
            m=P.start(raw,name);trace=T.MainTrace(capture=True);P.B.main_step(m,0,trace)
            if not trace.seeds:
                skipped.append(dict(name=name,reason='No actual Main Hot query; no detached/Main scope was fabricated'))
                continue
            assert len(trace.seeds)==2,(name,'Both real metadata calls')
            counts=Counter();fields=Counter();dead=set();cases=0;queries=[]
            for pc,seed in trace.seeds.items():
                assert list.__getitem__(seed.memory,0x139)==255,(name,'Real captured busy context')
                if N.get(seed.memory,'SelectedCharacter')==29 and proof is None:
                    proof=dict(transport=A1.audio_backup_proof(seed),status=E0.backup_proof(seed))
                original,old_frames=paths(seed,raw);trial,candidate_frames=paths(seed,image)
                T.equal_boundary(original,trial,(name,hex(pc),'Uninterrupted owning boundary'))
                cuts=[q for q in candidate_frames if changed(q)]
                query_count=0
                for cut in cuts:
                    old=old_cut(cut,old_frames)
                    for kind in('irq','nmi'):
                        if kind=='irq'and cut.p&4:
                            assert old.p&4;counts['IRQ_masked_actual']+=1;continue
                        result=continuation(old,cut,seed,raw,image,kind,proof)
                        counts[kind]+=1;vectors[kind]+=1;cases+=1;query_count+=1
                        pcs.add((point(cut)[1],cut.p&5))
                        for field in result['named_fields']:fields[str(field)]+=1
                        dead.update(result['unread_dead_bytes'])
                queries.append(dict(pc=hex(pc),changed_instruction_cuts=len(cuts),vectors=query_count))
                print('METADATA_ISR_QUERY '+json.dumps(dict(name=name,**queries[-1]),separators=(',',':')),flush=True)
            row=dict(name=name,cases=cases,vectors=dict(counts),queries=queries,
                named_backup_continuations=dict(fields),remaining_unread_dead=sorted(dead))
            rows.append(row);print('METADATA_ISR_COHORT '+json.dumps(row,separators=(',',':')),flush=True)
            assert bindings()==before,'ISR qualification inputs changed'
    return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),
        candidate_SHA256=H(image),bindings=before,names=list(names),rows=rows,skipped=skipped,
        vectors=dict(vectors),changed_PC_flag_classes=len(pcs),
        real_Main_frames_only=True,no_NmiDisable_or_Main_marker_mutation=True,
        exact_ISR_foreground_AXYP_live_stack_all_transport_maps=True,
        exact_callback_and_Main_except_individually_proved_dead_WWF_publications=True,
        every_byte_exact_after_next_normal_NMI_complete_Main=True,
        native_0100_013F_and_0140_017A_always_paired_exact=True,
        mirror_normalized_dead_history_read_before_overwrite=0,
        named_publication_source_proof=proof,blanket_footer_masks=0,output_files=0,
        scope='IRQ only at genuinely unmasked changed-C2/reused-suffix cuts; busy NMI at real captured Main cuts. Existing non-nested NMI contract. No fabricated normal-ready Main interleaving, hardware cadence or stage-clear claim.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names',nargs='+',required=True)
    args=parser.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    result=qualify(Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes(),args.names)
    print('METADATA_ISR_PROOF '+json.dumps(result,separators=(',',':')),flush=True)
