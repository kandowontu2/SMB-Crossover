"""Strict current-parent Rogue coin-walk source cases; one resumable receipt.

No emulator/ROM writer. Finite actor-API fixtures are explicitly distinguished
from separate genuine cold/controller worlds. ISR/reader/future-stack gates
are separate source supplements, never implied by these endpoint samples.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_rogue_coin_walk_1204 as C
import study_shared_frame_cache_costs_1203 as P
import check_shared_header_pair_1130 as Clone

T=P.T
ROOT=C.ROOT
OUT=ROOT/'build/shared-rogue-coin-walk-source-1204/receipt.json'
H=lambda data:sha256(data).hexdigest()
ENTRY=0xb3fc
FIELDS={'HeadCell':0x5c0b,'HeadPage':0x5c3b,'Page':0x5c0c,'Y':0x5c0d,
        'X':0x5c0e,'RadiusX':0x5c02,'RadiusY':0x5c01,'Held':0x5c29}

def stop(c):
    assert T.point(c)==(C.BANK,ENTRY)
    word=int.from_bytes(T.peek(c.memory,0x101+c.sp,0x103+c.sp),'little')
    return word+1,c.sp+2

class Capture(T.Trace):
    def __init__(self):super().__init__();self.seeds=[];self.stop=None
    def run(self,c,stop_at):
        self.stop=stop_at
        def watch(q):
            if T.point(q)==(C.BANK,ENTRY):self.seeds.append(Clone.clone(q))
        T.execute(c,stop_at,watch);self.end=T.regs(c);c.memory.joint_last_Main=self.end

def capture(raw,warm=16,buttons=0):
    C.guard(raw)
    m=T.Q.P.start(raw,'ROGUE DAWN')
    for _ in range(warm):T.B.main_step(m,0,T.Trace())
    tr=Capture();main,nmi=T.B.main_step(m,buttons,tr)
    assert tr.seeds and all(T.point(c)==(C.BANK,ENTRY) for c in tr.seeds)
    return m,tr,dict(warm=warm,buttons=buttons,flush_calls=len(tr.seeds),
        Main_model_cycles=main,NMI_model_cycles=nmi,
        actual_entry=[dict(PC=c.pc,SP=c.sp,NmiDisable=list.__getitem__(c.memory,0x139),
                          fields={k:list.__getitem__(c.memory,v)for k,v in FIELDS.items()},
                          true_return=list(stop(c)))for c in tr.seeds])

def endpoint(a,z,label):
    T.equal(a.memory,z.memory,label,[T.regs(a),T.regs(z)])
    return {i for i in range(0x17b,0x101+a.sp)
            if list.__getitem__(a.memory,i)!=list.__getitem__(z.memory,i)}

def callback(seed,raw,image,label,setup=None,status=None):
    pair=[Clone.clone(seed,raw),Clone.clone(seed,image)]
    for c in pair:
        if setup:setup(c.memory)
        if status is not None:c.p=status
        T.clear(c.memory)
    end=stop(pair[0]);cycles=[];paths=[]
    for c in pair:
        start=c.processorCycles;seen=Counter()
        def watch(q):
            if T.point(q)[0]==C.BANK:
                for pc,name in((0xb081,'LoadedCell'),(0xb50d,'Coin'),(0xb513,'Pipe'),
                                (0xb458,'DeferredHead')):
                    if q.pc==pc:seen[name]+=1
        T.execute(c,end,watch);cycles.append(c.processorCycles-start);paths.append(dict(seen))
    dead=endpoint(*pair,label)
    assert paths[0].get('Coin',0)==paths[1].get('Coin',0),(label,'First coin outcome',paths)
    return dict(passed=True,cycles=cycles,saving=cycles[0]-cycles[1],paths=paths,
                retired_cells=sorted(dead),endpoint=list(T.regs(pair[0]))),pair

def prepare(raw,image):
    spans=C.static_extents(raw,image)
    assert C.inverse(image)==raw
    old=raw[C.off(ENTRY):C.off(0xb58f)]
    new=image[C.off(ENTRY):C.off(0xb58f)]
    assert old[:0xb468-ENTRY]==new[:0xb468-ENTRY]
    assert old[0xb513-ENTRY:]==new[0xb513-ENTRY:]
    return dict(passed=True,extents=spans,whole_flush_bytes=len(old),
        whole_flush_before_SHA256=H(old),whole_flush_after_SHA256=H(new),
        exact_old_coin_native_anchors=[dict(PC=pc,bytes=raw[C.off(pc):C.off(pc)+3].hex())
                                     for pc in(0xb50d,0xb510,0xb513)],
        new_program_used=C.Study.program()['used'],spare=C.Study.program()['spare'],
        experimental_session_8571=dict(status='Exploratory, terminal0, stdout only; not relabelled formal proof',
            source_SHA256=C.STUDY,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
            source_Main_cycles=[[22088,21049],[22191,21152]],saving=1039,
            retired_cells=[0x1d0],future_reader_status='Not proved by that observation'))

def natural(raw,image):
    rows=[];dead=set();callbacks=0
    with T.context():
        memories=[T.Q.P.start(code,'ROGUE DAWN')for code in(raw,image)]
        # Start returns a separately generated real cold/menu/Start image.
        assert T.J.state(memories[0])==T.J.state(memories[1]),'Separate cold/menu/Start application state'
        assert T.peek(memories[0],0x100,0x17b)==T.peek(memories[1],0x100,0x17b)
        schedule=[('warm',0)]*16+[('idle',0)]*3+[('Right',1)]*3+[
            ('Right+A',0x81),('hold jump',0x81),('release jump',1),
            ('Right+B',0x41),('release B',1),('B',0x40),('release',0)]
        for index,(phase,pad)in enumerate(schedule):
            costs=[];traces=[]
            for m in memories:
                T.clear(m);tr= P.Cost('Main');cost=T.B.main_step(m,pad,tr)
                traces.append(tr);costs.append(cost)
            T.equal(*memories,('Genuine source Main',phase,index),[t.end for t in traces])
            changed={i for i in range(0x17b,0x101+traces[0].end[4])
                     if list.__getitem__(memories[0],i)!=list.__getitem__(memories[1],i)}
            dead.update(changed)
            rows.append(dict(index=index,phase=phase,buttons=pad,
                corrected_Main_cycles=[t.cycles for t in traces],saving=traces[0].cycles-traces[1].cycles,
                actual_NMI_cycles=[q[1]for q in costs],retired_cells=sorted(changed),
                DEC_abs_executions=[t.opcodes[0xce]for t in traces]))
    return dict(passed=True,separate_cold_menu_Start_images=2,paired_Mains=len(rows),rows=rows,
        source_controller_edges='Actual A/B upstream controller bits, no gameplay/attack flags forced',
        no_native_SMC_private_scratch_or_footer_waivers=True,retired_cells=sorted(dead),
        source_model_not_Mesen_cadence=True)

def finite(raw,image):
    counts=Counter();paths=Counter();savings=Counter();dead=set();notes=[]
    with T.context():
        _,tr,captured=capture(raw);seed=tr.seeds[0]
        def one(label,setup=None,status=None):
            result,_=callback(seed,raw,image,label,setup,status)
            counts[label[0]]+=1;savings[result['saving']]+=1
            for key,value in result['paths'][0].items():paths[key]+=value
            dead.update(result['retired_cells'])
            return result
        for status in range(256):one(('all_input_P',status),status=status)
        # This finite source-actor API domain is deliberately broader than the
        # source body-radius table. It is not labelled natural gameplay.
        edges=(0,1,15,16,31,32,47,48,127,128,239,240,254,255)
        for x in edges:
            for y in edges:
                def setup(m,x=x,y=y):
                    for name,value in(('X',x),('Y',y),('HeadCell',255),('HeadPage',0)):
                        m[FIELDS[name]]=value
                one(('coordinate_edges',x,y),setup)
        for radius in range(256):
            def setup(m,radius=radius):
                m[FIELDS['RadiusX']]=radius;m[FIELDS['X']]=(radius*37+11)&255
            one(('all_horizontal_radius',radius),setup)
        for radius in edges:
            for page in(0,1,2,254,255):
                def setup(m,radius=radius,page=page):
                    m[FIELDS['RadiusY']]=radius;m[FIELDS['Page']]=page
                one(('page_vertical_edges',radius,page),setup)
        # Loaded native buffers are typed caller inputs here, with a coin in
        # each searched position and both actual native coin metatile values.
        # Native HandleCoinMetatile executes at its exact old callsite.
        for tile in(0xc2,0xc3):
            for row in range(3):
                for col in range(3):
                    def setup(m,tile=tile,row=row,col=col):
                        m[FIELDS['HeadCell']]=255;m[FIELDS['HeadPage']]=0
                        x=list.__getitem__(m,FIELDS['X']);y=list.__getitem__(m,FIELDS['Y'])
                        rx=list.__getitem__(m,FIELDS['RadiusX']);ry=list.__getitem__(m,FIELDS['RadiusY'])
                        px=(x+(col-1)*rx)&511;py=(y+(row-1)*ry)&255
                        page=(list.__getitem__(m,FIELDS['Page'])+(x+(col-1)*rx)//256)&255
                        assert 32<=py<240
                        base=T.W.address(m.bundle,'Block_Buffer_1') if page&1==0 else T.W.address(m.bundle,'Block_Buffer_2')
                        m[base+((py&240)-32)+(px&255)//16]=tile
                    result=one(('coin_native_transaction',tile,row,col),setup)
                    assert result['paths'][0].get('Coin')==1
        for held in(0,4):
            for pair in((0,0),(0x10,0),(0x10,0x11),(0,0x11)):
                def setup(m,held=held,pair=pair):
                    m[FIELDS['Held']]=held;m[FIELDS['HeadCell']]=255;m[FIELDS['HeadPage']]=0
                    x=8;rx=8;y=160;ry=15
                    for key,val in(('X',x),('RadiusX',rx),('Y',y),('RadiusY',ry),('Page',0)):
                        m[FIELDS[key]]=val
                    base=T.W.address(m.bundle,'Block_Buffer_1');off=(((y+ry+1)&240)-32)
                    m[base+off]=pair[0];m[base+off+1]=pair[1]
                one(('pipe_typed_transaction',held,pair),setup)
        # The original head path runs before NoHead and is identical. Use a
        # typed pending-head source API input and retain its native side effect.
        for cell in(0,16,80,160,191):
            def setup(m,cell=cell):
                m[FIELDS['HeadCell']]=cell;m[FIELDS['HeadPage']]=0
            one(('deferred_head_typed_API',cell),setup)
    return dict(passed=True,capture=captured,cases=sum(counts.values()),case_counts=dict(counts),
        original_path_counts=dict(paths),cycle_saving_histogram=dict(savings),retired_cells=sorted(dead),
        all256_inputP_full_endpoint=True,typed_fixtures_not_controller_only=True,
        exact_native_coin_and_pipe_transactions=True,no_scratch_state_masks=True)

def bindings():
    paths={Path(__file__).resolve(),Path(C.__file__).resolve(),Path(C.Study.__file__).resolve()}
    paths.update(Path(m.__file__).resolve()for m in tuple(sys.modules.values())
       if getattr(m,'__file__',None)and Path(m.__file__).suffix=='.py'
       and(Path(m.__file__).resolve().is_relative_to(ROOT)or'py65'in Path(m.__file__).parts))
    return {str(p):H(p.read_bytes())for p in sorted(paths)}

def save(data):
    current=bindings()
    for key,value in data.get('bindings',{}).items():assert current.get(key,value)==value,(key,'Changed executed dependency')
    data['bindings']=dict(data.get('bindings',{}),**current)
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w',encoding='utf-8',newline='\n')as f:json.dump(data,f,separators=(',',':'));f.write('\n')
    print('ROGUE_COIN_CHECKPOINT '+json.dumps(dict(path=str(OUT),SHA256=H(OUT.read_bytes()),
        completed=list(data['stages']),qualification_complete=False),separators=(',',':')),flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--reset-unqualified',action='store_true')
    ap.add_argument('--stages',nargs='+',choices=('prepare','natural','finite'),default=['prepare','natural','finite'])
    args=ap.parse_args();raw=C.ROM.read_bytes();image=C.compose(raw)
    if OUT.exists()and not args.reset_unqualified:data=json.loads(OUT.read_text())
    else:data=dict(passed=False,source_CPU_only=True,Mesen=False,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        stages={},bindings={},ROM_files=0,output_files=1,
        outstanding=['changed-cut IRQ/NMI','5C3B source-consumer lifetime','fresh retired-cell future-reader complement','ingress/data readers'])
    if args.reset_unqualified:
        data['superseded_fixture_attempt']=dict(passed=False,stage='natural',
            reason='Start returns an AuditBus without joint_last_Main; initial cold comparator fixture failed before any Main pair. Fixed by exact application/native-global cold comparison; Main CPU endpoints remain strict.',
            no_runtime_change=True,discarded_completed_stage='prepare only, rerun under current checker')
    for name in args.stages:
        if name in data['stages']:continue
        data['stages'][name]=globals()[name](raw,image);save(data)

if __name__=='__main__':main()
