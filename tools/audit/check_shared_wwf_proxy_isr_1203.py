"""Actual changed-prefix WWF Snapshot IRQ/NMI and retired-stack lifetime.

One representative genuine busy-Main slot0 call per roster. Normal-ready
guarded-public decline and full slot/P/error domains are separate gates.
All fixtures/images stay in memory; a single aggregate is checkpointed.
"""
import argparse
from collections import Counter,defaultdict
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_shared_wwf_side_isr_1203 as Core
import check_shared_wwf_proxy_continuation_1203 as Calls
import check_shared_wwf_proxy_interrupt_domains_1203 as Domains
import compose_shared_wwf_proxy_empty_1203 as C

T,Clone=Core.T,Core.Clone
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/shared-wwf-side-return-1203/receipt.json'
H=lambda data:sha256(data).hexdigest()
NAMES=Calls.Q.NAMES
FROZEN={Core.__file__:'6aa2fb2fb7a0ef18deb6c1fedb46e033386f08ef8fe9fc0acae28a9bd1622571',
    Calls.__file__:'fe47406c3659c387d8263538c8200fea7f3560106cf279977b03a99d8bcd6d99',
    Domains.__file__:'197a862d6bfa09c03611cdc93c343ed6946ab8964b127d26bed4d3a93af402b6',
    C.__file__:'4f553862e7629fc8ac38b9e437241c0da7c29be2f088ba92c3697187a7cd16c8'}


def reset(m):
    T.clear(m);m.side_hw=[];m.side_scopes=[];m.side_active=None
    m.side_vector_interval=None


def hardware(a,z,label):
    first=[(at,v)for pc,at,v,op in a.memory.side_hw]
    second=[(at,v)for pc,at,v,op in z.memory.side_hw]
    assert first==second,(label,'Literal ordered hardware including every mapper value',first,second)


def trace(seed,image):
    c=Clone.clone(seed,image);reset(c.memory);points=[];stop=Calls.callback_stop(c)
    for _ in range(5000):
        if(c.pc,c.sp)==stop:Core.observe(c);return c,points
        if T.point(c)[0]==C.BANK and C.START<=c.pc<C.SLOW:
            points.append((tuple(c.memory.ram_writes),Clone.clone(c)))
        c.step()
    raise AssertionError(('Snapshot trace bound',T.point(c),c.sp))


def prestate(a,z,label):
    # Actual local stack and intermediate A/X/Y/P differ between algorithms.
    # Every application byte and completed private publication is identical.
    assert T.J.state(a.memory)==T.J.state(z.memory),(label,'Complete nonstack application state')
    assert T.peek(a.memory,0x100,0x17B)==T.peek(z.memory,0x100,0x17B),(label,'Native page1 globals/SMC')
    for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log'):
        assert getattr(a.memory,field)==getattr(z.memory,field),(label,'Literal prefix',field)
    hardware(a,z,(label,'Literal prefix hardware'))


def stage(raw,name,mode):
    assert H(raw)==C.PARENT and mode=='Main'
    image=C.compose(raw);counts=Counter();witness=[];dead_all=set();unread=set()
    with T.context(),patch.object(T.N,'NesMPU',Core.CPU),patch.object(T.W,'ControllerBus',Core.Bus),patch.object(Core,'hardware',hardware):
        completed,captured,summary=Calls.capture(raw,name)
        seed=captured.seeds[0];main_stop=captured.stop
        assert list.__getitem__(seed.memory,0x139)==255
        assert seed.x==0 and seed.memory[0x10]==0
        stop=Calls.callback_stop(seed)
        old,old_points=trace(seed,raw);trial,cuts=trace(seed,image)
        # Pick the first genuine original phase with the exact same ordered
        # application-publication prefix; no snapshot write is invented,
        # masked or moved across the injected vector in the comparison.
        original={}
        for prefix,c in old_points:original.setdefault(prefix,c)
        for prefix,c in cuts:
            assert prefix in original,(name,mode,'Unmatched publication phase',prefix,T.point(c))
            prestate(original[prefix],c,(name,mode,T.point(c),prefix))
        Core.equal(old,trial,(name,mode,'Uninterrupted callback'),None)
        hardware(old,trial,(name,mode,'Uninterrupted callback'))
        for prefix,cut in cuts:
            reference=original[prefix]
            witness.append(dict(candidate_PC=cut.pc,original_PC=reference.pc,
                candidate_SP=cut.sp,original_SP=reference.sp,
                prefix=[list(q)for q in prefix],candidate_AXYP_SP_PC=T.regs(cut),
                original_AXYP_SP_PC=T.regs(reference)))
            for kind in('irq','nmi'):
                if kind=='irq'and cut.p&4:counts['masked_irq']+=1;continue
                pair=[Clone.clone(reference,raw),Clone.clone(cut,image)]
                for c in pair:reset(c.memory);Core.interrupt(c,kind);Core.run(c,stop)
                residues=Core.equal(*pair,(name,mode,kind,T.point(cut),'Snapshot true caller return'),None)
                hardware(*pair,(name,mode,kind,T.point(cut),'Snapshot true caller return'))
                dead,pending=Core.lifetime(pair,main_stop,(name,mode,kind,T.point(cut)),None,residues)
                dead_all.update(dead);unread.update(pending)
                first,second=(c.memory for c in pair)
                assert first.joint_last_Main==second.joint_last_Main,(name,mode,kind,'Following full Main AXYP')
                sp=first.joint_last_Main[4]
                assert T.peek(first,0x101+sp,0x200)==T.peek(second,0x101+sp,0x200)
                counts[kind]+=1
    return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        name=name,mode=mode,cut_count=len(cuts),tested_cuts=len(cuts),vectors=dict(counts),capture=summary,
        actual_NmiDisable=list.__getitem__(seed.memory,0x139),actual_slot=0,
        private_publication_phase_witnesses=witness,retired_stack_bytes=sorted(dead_all),
        remaining_unread_retired_stack_bytes=sorted(unread),dead_read_before_overwrite=0,
        full_callback_current_and_following_Main=True,native0100_017A_live_stack_all_private_SMC_and_rawP_exact=True,
        every_ordered_mapper_PPU_OAM_IO_and_private_store_literal=True,additional_state_or_hardware_masks=[],
        individual_RTI_P_scope='Immutable6aa core normalizes py65 synthesized B only at each own RTI check; final old/new rawP is exact.',
        scope='Every reached changed-prefix instruction in the first genuine empty slot0 Snapshot under actual busy Main. No fabricated NmiDisable, normal-ready raw admission or full all-slot concurrency claim. Normal-ready outer public decline is a separate gate.',
        source_SHA256=bindings())


def bindings():
    value=Calls.Q.bindings()
    for p in('tools/reference/wwf_roster_native_support_v1.s',
        'docs/qa/checkpoints/2026-11-01/wwf-roster-compact-source-v1/source.zip'):
        value[p]=H((ROOT/p).read_bytes())
    return value


def save(data):
    data['bindings']=bindings()
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('WWF_PROXY_ISR_CHECKPOINT '+json.dumps(dict(path=OUT.relative_to(ROOT).as_posix(),
        SHA256=H(OUT.read_bytes()),passed=data['passed'],completed=list(data['stages'])),separators=(',',':')),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names',nargs='+',choices=NAMES,default=list(NAMES))
    parser.add_argument('--modes',nargs='+',choices=('Main',),default=['Main'])
    args=parser.parse_args()
    for path,digest in FROZEN.items():assert H(Path(path).read_bytes())==digest,(path,'Frozen dependency')
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=C.current_parent(T.ROM.read_bytes());image=C.compose(raw)
    source=H(Path(__file__).read_bytes())
    if OUT.exists():
        data=json.loads(OUT.read_text())
        assert data['parent_SHA256']==H(raw)and data['candidate_SHA256']==H(image)
        assert data['ISR_source_SHA256']==source
    else:
        data=dict(passed=False,source_CPU_only=True,Mesen=False,qualified=False,
            parent_SHA256=H(raw),candidate_SHA256=H(image),ISR_source_SHA256=source,
            static_domains=Domains.qualify(raw,image),stages={},
            planned=[name+':Main'for name in NAMES],
            executed_source_text={Path(p).resolve().relative_to(ROOT).as_posix():Path(p).read_text()
                for p in(__file__,Domains.__file__,Calls.__file__,C.__file__)})
        save(data)
    for name in args.names:
        for mode in args.modes:
            key=name+':'+mode
            if key in data['stages']:continue
            data['stages'][key]=stage(raw,name,mode)
            data['passed']=set(data['stages'])==set(data['planned'])
            assert H(Path(__file__).read_bytes())==source
            save(data)


if __name__=='__main__':main()
