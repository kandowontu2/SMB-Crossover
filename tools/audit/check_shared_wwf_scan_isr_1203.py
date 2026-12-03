"""Genuine bounded-Scan callback IRQ/busy-NMI and retired-history proof.

Only a complete named cohort is checkpointed. Images/fixtures stay in memory.
All hardware writes remain literal; no mapper or private-footer mask exists.
"""
import argparse
import ast
from collections import Counter
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_shared_wwf_scan_used_1203 as Q
import check_shared_wwf_side_isr_1203 as Engine
import check_shared_wwf_proxy_stack_1203 as Stack

T,Clone=Q.T,Q.Clone
ROOT=Q.ROOT
OUT=ROOT/'build/shared-wwf-side-return-1203/receipt.json'
H=lambda q:sha256(q).hexdigest()
CORE_PIN='6aa2fb2fb7a0ef18deb6c1fedb46e033386f08ef8fe9fc0acae28a9bd1622571'
STACK_PIN='f4f55f37d8aa958d843f222150d697d6e2199bd95a953b181c8eba4363b19820'
NAMES=(*Q.WF,'HULK HOGAN:occupied')


def primary_protocol():
    tree=ast.parse(Path(Q.__file__).read_text())
    used={'parent','bindings','normal_state','endpoint','rebind','visible_oracle',
          'journals','Capture','capture','endpoint_memory'}
    nodes=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or
        isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in used]
    assert {n.name for n in nodes if isinstance(n,(ast.FunctionDef,ast.ClassDef))}==used
    return H(ast.dump(ast.Module(body=nodes,type_ignores=[]),include_attributes=False).encode())


class Bus(Engine.Bus):
    def __init__(self,*args,**kwargs):
        self.scan_publications=[]
        super().__init__(*args,**kwargs)
    def __setitem__(self,key,value):
        if isinstance(key,int)and self.side_vector_active:
            if 0<=key<0x2000:
                assert not 0x200<=key&0x7ff<0x300,('Vector writes shadowOAM',key,self.side_pc)
            if 0x8000<=key<0x10000:
                tag=self.rawtags[(key-0x8000)//8192]
                assert not(tag<128 and tag&3==2 and key&8191 in(0x1eb4,0x1eb7)),('Vector writes Core epoch/Visible',key,self.side_pc)
        if isinstance(key,int)and not self.side_vector_active:
            where=None
            if 0<=key<0x2000 and key&0x7ff>=0x200:where=('native',key&0x7ff)
            elif 0x5c00<=key<0x8000:where=('ordinary',key)
            elif 0x8000<=key<0x10000:
                tag=self.rawtags[(key-0x8000)//8192]
                if tag<128 and(tag&3,key&8191)!=(2,0x1eb7):where=('private',tag&3,key&8191)
            if where is not None:self.scan_publications.append((*where,value&255))
        return super().__setitem__(key,value)
    def __getitem__(self,key):
        if isinstance(key,int)and self.side_vector_active and 0x8000<=key<0x10000:
            tag=self.rawtags[(key-0x8000)//8192]
            assert not(tag<128 and tag&3==2 and key&8191 in(0x1eb4,0x1eb7)),('Vector reads Core epoch/Visible',key,self.side_pc)
        return super().__getitem__(key)


def reset(memory):
    T.clear(memory);memory.side_hw=[];memory.side_scopes=[];memory.side_active=None
    memory.side_vector_interval=None;memory.scan_publications=[]


def callback_stop(seed):
    m=seed.memory;sp=seed.sp
    return ((list.__getitem__(m,0x101+sp)|list.__getitem__(m,0x102+sp)<<8)+1,(sp+2)&255)


def trace(seed,raw,image,trial):
    c=Q.rebind(seed,raw,image)if trial else Clone.clone(seed,raw)
    reset(c.memory);stop=callback_stop(seed);points=[];classes={}
    for _ in range(20000):
        if(c.pc,c.sp)==stop:return c,points,list(classes.values())
        tag,pc=T.point(c)
        if tag==2 and(Q.C.START<=pc<Q.C.END or 0xdecb<=pc<0xded7):
            prefix=tuple(c.memory.scan_publications)
            snapshot=Clone.clone(c);points.append((prefix,snapshot))
            # All reached instruction/branch-status classes are exercised;
            # loop indices are inputs preserved by each individual vector.
            key=(pc,c.sp,c.p&0xcf)
            classes.setdefault(key,(prefix,snapshot))
        c.step()
    raise AssertionError(('Genuine Late callback bound',T.point(c),c.sp))


def hardware(a,z,label):
    rows=lambda c:[(at,v)for pc,at,v,opcode in c.memory.side_hw]
    assert rows(a)==rows(z),(label,'Every literal ordered hardware transaction',rows(a),rows(z))


def equal(a,z,raw,image,label):
    Q.endpoint(a,z,raw,image,label)
    hardware(a,z,label)


def interrupt(c,kind):
    assert list.__getitem__(c.memory,0x139)==255,('Genuine busy Main',T.point(c))
    before=T.regs(c);live=T.peek(c.memory,0x101+c.sp,0x200)
    Engine.interrupt(c,kind)
    # Engine checks hardware-synthesized B only at this individual RTI.
    # No old/new endpoint P bit is waived.
    assert before[:3]+before[4:]==T.regs(c)[:3]+T.regs(c)[4:]
    assert(before[3]&0xef)==(c.p&0xef)
    assert live==T.peek(c.memory,0x101+c.sp,0x200)


def lifetime(pair,main_stop,raw,image,label):
    memories=[c.memory for c in pair];typ=type(memories[0])
    get,put=typ.__getitem__,typ.__setitem__
    dead={at for at in range(0x17b,0x101+pair[0].sp)
          if list.__getitem__(memories[0],at)!=list.__getitem__(memories[1],at)}
    written=[set(),set()]
    def side_of(memory):return next((i for i,m in enumerate(memories)if m is memory),None)
    def read(memory,key):
        side=side_of(memory)
        if side is not None and isinstance(key,int)and 0<=key<0x2000 and key&0x7ff in dead:
            assert key&0x7ff in written[side],(label,'Retired stack read before overwrite',hex(key),getattr(memory,'side_pc',None))
        return get(memory,key)
    def write(memory,key,value):
        side=side_of(memory)
        if side is not None and isinstance(key,int)and 0<=key<0x2000 and key&0x7ff in dead:
            written[side].add(key&0x7ff)
        return put(memory,key,value)
    with patch.object(typ,'__getitem__',read),patch.object(typ,'__setitem__',write):
        for c in pair:Engine.run(c,main_stop)
        equal(*pair,raw,image,(label,'Complete current Main'))
        for memory in memories:
            reset(memory);T.B.main_step(memory,0,T.Trace())
        Q.endpoint_memory(*memories,raw,image,(label,'Following normal NMI and full Main'))
        assert memories[0].side_leading_NMI==memories[1].side_leading_NMI,(label,'Next NMI full hardware')
        hardware(*pair,(label,'Following complete Main hardware'))
    return dead,dead-set.intersection(*(w&dead for w in written))


def stack_contract(raw):
    """Reuse the source analyzer with its literal bound extended to01D5."""
    assert H(Path(Stack.__file__).read_bytes())==STACK_PIN
    tree=ast.parse(Path(Stack.__file__).read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='frame_census')
    class Bound(ast.NodeTransformer):
        changes=0
        def visit_Constant(self,n):
            if n.value==0x1c5:self.changes+=1;return ast.copy_location(ast.Constant(0x1d5),n)
            return n
    modifier=Bound();node=modifier.visit(node);assert modifier.changes==1
    derived=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
    namespace=dict(vars(Stack),CELLS=(0x1d4,0x1d5))
    exec(compile(derived,str(Path(__file__).resolve())+'::01D5_frame_reader','exec'),namespace)
    with patch.object(Stack,'CELLS',(0x1d4,0x1d5)):
        census=namespace['frame_census']();assert not census['direct_pending_reads']
        special=Stack.special_frames(raw,census)
        arrays=Stack.indexed_data(T.W.Symbols.bundle(),census)
        pointers=Stack.pointer_complement(raw)
    return dict(passed=True,covered_cells=[0x1d4,0x1d5],base_analyzer_SHA256=STACK_PIN,
        derived_frame_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
        native_allocated_end=0x17a,frame_readers=len(census['frame_readers']),
        special_live_frame_loops=special['loops'],lower_named_array_rows=len(arrays['rows']),
        direct_cell_readers=[],unclassified_data_array_readers=[],
        initialized_indirect_and_transition_domains=pointers,
        source_SHA256=census['bindings'],
        induction='Retired01D4/01D5 are below realSP. Push/JSR/vector allocation writes before loweringSP; frame reads/returns consume aboveSP. The two live-copy loops and raising/discarding TXS paths remain explicitly classified. No source-owned array/initialized indirect/RDA/VRAM data reader reaches these cells. Arbitrary corrupted indices/pointers/wrapped stack are excluded.',
        does_not_claim_already_overwritten=True)


def stage(raw,name,limit=None):
    assert H(raw)==Q.C.PARENT and H(Path(Engine.__file__).read_bytes())==CORE_PIN
    image=Q.C.compose(raw);protocol=primary_protocol()
    actor=name.split(':')[0];occupied=name.endswith(':occupied')
    with T.context(),patch.object(T.N,'NesMPU',Engine.CPU),patch.object(T.W,'ControllerBus',Bus):
        _,captured=Q.capture(raw,actor,warm=202 if occupied else 16,buttons=1 if occupied else 0)
        seed=captured.seed;assert list.__getitem__(seed.memory,0x139)==255
        stop=callback_stop(seed);old,oldpoints,_=trace(seed,raw,image,False)
        trial,newpoints,cuts=trace(seed,raw,image,True)
        equal(old,trial,raw,image,(name,'Uninterrupted callback'))
        Q.journals((old,trial),seed,(name,'Uninterrupted callback'))
        references={}
        for prefix,c in oldpoints:references.setdefault((prefix,c.sp),[]).append(c)
        selected=cuts if limit is None else cuts[:limit]
        counts=Counter();witness=[];all_dead=set();unread=set()
        for prefix,cut in selected:
            key=prefix,cut.sp;assert key in references,(name,'Unmatched genuine publication phase',T.point(cut),prefix)
            choices=references[key]
            reference=next((c for c in choices if c.p==cut.p),choices[0])
            witness.append(dict(candidate_PC=cut.pc,original_PC=reference.pc,
                candidate_SP=cut.sp,original_SP=reference.sp,candidate_P=cut.p,original_P=reference.p,
                retained_publication_count=len(prefix),retained_publication_SHA256=H(repr(prefix).encode())))
            for kind in('irq','nmi'):
                if kind=='irq'and(reference.p|cut.p)&4:counts['masked_irq']+=1;continue
                pair=[Clone.clone(reference,raw),Clone.clone(cut,image)]
                for c in pair:reset(c.memory);interrupt(c,kind);Engine.run(c,stop)
                equal(*pair,raw,image,(name,kind,T.point(cut),'True callback return'))
                dead,pending=lifetime(pair,captured.stop,raw,image,(name,kind,T.point(cut)))
                all_dead.update(dead);unread.update(pending);counts[kind]+=1
        assert unread<={0x1d4,0x1d5},('Unclosed future history cells',name,sorted(unread))
        assert primary_protocol()==protocol
    return dict(passed=True,qualification_complete=limit is None,name=name,
        source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        actual_NmiDisable=255,source_genuine_Main=True,natural_occupied=occupied,
        available_cut_classes=len(cuts),tested_cut_classes=len(selected),vectors=dict(counts),
        phase_witnesses=witness,retired_stack_cells=sorted(all_dead),remaining_unread=sorted(unread),
        native0100_017A_live_stack_SMC_private_RAM_literal_IO_exact=True,
        immutable_code_cookie_normalization_only=True,Visible_oracle_uninterrupted=True,
        individual_RTI_B_hardware_only=True,endpoint_P_masks=[],private_footer_masks=[],mapper_masks=[],
        mirror_normalized_history_read_before_write=0,full_current_and_next_Main=True,
        no_vector_epoch_Visible_read_or_write_or_shadowOAM_store=True,
        executed_primary_SHA256=H(Path(Q.__file__).read_bytes()),primary_used_protocol_SHA256=protocol)


def save(data):
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,separators=(',',':'));stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('WWF_SCAN_ISR_CHECKPOINT '+json.dumps(dict(passed=data['passed'],stages=list(data['stages']),
        receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--names',nargs='+',choices=NAMES,default=list(NAMES));ap.add_argument('--limit',type=int)
    args=ap.parse_args();ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=Q.parent();image=Q.C.compose(raw);source=H(Path(__file__).read_bytes())
    if args.limit is not None:
        print('WWF_SCAN_ISR_SMOKE '+json.dumps(stage(raw,args.names[0],args.limit),separators=(',',':')),flush=True)
    else:
        data=json.loads(OUT.read_text())if OUT.exists()else dict(passed=False,qualification_complete=False,
            source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
            ISR_source_SHA256=source,planned=list(NAMES),stages={},stack_contract=stack_contract(raw),
            bindings=Q.bindings(),executed_ISR_source=Path(__file__).read_text())
        assert data['ISR_source_SHA256']==source
        for name in args.names:
            if name in data['stages']:continue
            data['stages'][name]=stage(raw,name)
            data['qualification_complete']=data['passed']=set(data['stages'])==set(NAMES)
            data['bindings']=Q.bindings();assert H(Path(__file__).read_bytes())==source;save(data)
