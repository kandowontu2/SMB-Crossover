"""Registered ExpandedAudioUpdate/Tick and cue-transition supplement.

Actual C6 source worlds and native915B entry, candidate only in memory.
This module is separate from the frozen atomic codec/data component.
"""
import argparse
from collections import Counter
import ctypes
import json
import os
from pathlib import Path
import time
from unittest.mock import patch

import check_shared_music_long_match_1204 as Q
import check_shared_music_long_match_ingress_1204 as Ingress
import check_shared_empty_sfx_mix_1202 as T

C=Q.C;ROOT=C.ROOT;OUT=ROOT/'build/music-long-match-source-1204/receipt.json'
COMPONENT=ROOT/'docs/qa/music-long-match-component-source-1204.json'
COMPONENT_SHA='92f41623fca280aed1eabdae096b46b2650713caa1067ec31cf0538b3c5e82f0'
STOP=0x5b00
STRUCTURAL=(0xde,0xdf,0xe0,0xe1,0xe2,0xe5,0xe6,0xe7,0xe8,0x6f39)
FAMILIES={'PIT':6,'RYGAR':7,'LUIGI':8,'BASS':9,'RYU HAYABUSA':10,
    'SOPHIA':11,'SCROOGE':12,'KIRBY':13,'META KNIGHT':14}


class Tracker:
    def __init__(self,m,side):
        self.m,self.side=m,side;self.model=None;self.record=None;self.pending=None
        self.visited=set();self.pub={};self.expected_copy=None;self.last_work=None
        self.symbols=m.bundle;self.depth=T.W.address(m.bundle,'XgAudioDepth')
        self.stack=[T.W.address(m.bundle,n)for n in('XgAudioStackLo','XgAudioStackHi','XgAudioStackBank')]
        self.stack_fields={a+i:(part,i)for part,a in enumerate(self.stack)for i in range(32)}
        p=C.program();self.macros=p['macro_pointers_old'if side==0 else'macro_pointers_new']
        self.macro_data=p['macro_records_old']
        self.macro_index={a+j:(i+32,j)for i,a in enumerate(self.macros)if i!=216 for j in range(len(self.macro_data[i]))}
        self.records={r['id']:r for r in C.plan()if'id'in r};_,v=C.authority();self.spec=v['records']
        self.roots={tuple(r['old_root'if side==0 else'new_root']):r['id']for r in self.records.values()}
        self.reset=0xcb26 if side==0 else p['mapping'][0xcb26]
        code=C.listing(p['old_code'if side==0 else'new_code'],0xc858 if side==0 else 0xc854)
        frame,_=C.frame_heads(p['old_frame'if side==0 else'new_frame'],0xc1c2)
        self.stores={r['pc']:self.stack.index(r['operand'])for r in code
            if r['op']=='STA'and r['mode']=='abx'and r['operand']in self.stack}
        assert len(self.stores)==3
        self.maps={r['pc']for r in code+list(frame.values())if r['op']=='STA'and r['mode']=='abs'and r['operand']==0x5115}
        self.raw_map=next(pc for pc in self.maps if pc>=0xcba4)
        self.begin_pc=0xcb03 if side==0 else p['mapping'][0xcb03]
        self.end_pc=0xcb25 if side==0 else p['mapping'][0xcb25]
        self.pending_store=None

    def pointer(self):
        m=self.m;bank=m[0x6f39];pc=m[0xde]|m[0xdf]<<8
        if m[self.depth]:
            assert bank==38 and pc in self.macro_index,('Typed macro cursor',self.side,bank,hex(pc))
            return('macro',*self.macro_index[pc])
        if self.model is None:
            assert(bank,pc)in self.roots,('Registered root afterReset',self.side,bank,hex(pc))
            return('record',self.roots[bank,pc],0)
        root=self.records[self.record]['old_root'if self.side==0 else'new_root']
        assert(bank,pc)==Q.ptr_after(*root,self.model.pos),('Current compressed cursor',self.side,self.record,bank,pc,self.model.pos)
        return('record',self.record,len(self.model.output))

    def begin(self,c):
        m=self.m;token=self.pointer();depth=m[self.depth]
        if depth:
            _,identity,index=token;expected=self.macro_data[identity-32][index]
            self.pending=dict(token=token,depth=depth,expected=expected,xy=(c.x,c.y),macro=True,
                ptr=(m[0x6f39],m[0xde]|m[0xdf]<<8),reads=[],maps=[])
            return
        if self.model is None:
            self.record=token[1];r=self.records[self.record]
            data=C.old_music(*self.spec[self.record]['old_file_half_open'])if self.side==0 else r['after']
            self.model=Q.LogicalDecoder(data,self.side==1);self.expected_copy=None
        model=self.model;n=len(model.output);before=model.pos
        copy=bool(model.remaining or((model.flags if model.bits else model.encoded[model.pos])&1))
        expected=model.byte();root=self.records[self.record]['old_root'if self.side==0 else'new_root']
        end,reads,maps=Q.fetch_expected(*Q.ptr_after(*root,before),model.pos-before)
        if copy:self.expected_copy=0x7400+((n-model.distance+1)&2047)
        self.pending=dict(token=token,depth=depth,expected=expected,xy=(c.x,c.y),macro=False,
            ptr=end,expected_reads=reads,expected_maps=maps,reads=[],maps=[])
        self.visited.add(self.record)

    def end(self,c):
        m=self.m;r=self.pending;assert r is not None
        assert(c.a,c.x,c.y,m[self.depth])==(r['expected'],*r['xy'],r['depth']),('Actual Byte ABI',self.side,r,c.a,c.x,c.y)
        expected_ptr=(r['ptr'][0],r['ptr'][1]+1)if r['macro']else r['ptr']
        assert(m[0x6f39],m[0xde]|m[0xdf]<<8)==expected_ptr
        assert m[0xe9]==c.a
        if r['macro']:assert not r['reads']and not r['maps']
        else:
            model=self.model
            assert(r['reads'],r['maps'])==(r['expected_reads'],r['expected_maps']),('Literal source read/map ledger',self.side,self.record,r)
            assert(m[0xe0],m[0xe1],m[0xe2])==(model.flags,model.bits,model.remaining)
            assert m[0xe3]|m[0xe4]<<8==0x7400+(len(model.output)&2047)
            if self.expected_copy is not None:
                assert m[0xe5]|m[0xe6]<<8==self.expected_copy
                assert m[0xe7]|m[0xe8]<<8==model.distance-1
        m.tick_bytes.append((r['token'],r['depth'],c.a));self.pending=None


class TickBus(T.AuditBus):
    def __getitem__(self,key):
        value=super().__getitem__(key);t=getattr(self,'tick_tracker',None)
        if t and isinstance(key,int)and 0xa000<=key<0xc000 and t.pending is not None:
            if getattr(self,'tick_source',None)==(0xa6,0xcba4):
                t.pending['reads'].append(C.off(self.rawtags[1]&127,key))
        return value

    def __setitem__(self,key,value):
        t=getattr(self,'tick_tracker',None)
        if t and isinstance(key,int):
            if key in t.stack_fields:
                if t.pending_store is not None and t.pending_store[0]==key:
                    _,token,part=t.pending_store;t.pub[key]=(token,part,value&255)
                else:t.pub.pop(key,None)
            if 0x2000<=key<=0x4017 or 0x5000<=key<=0x5130:
                point=getattr(self,'tick_source',None)
                if key==0x5115 and point and point[0]==0xa6 and point[1]in t.maps:
                    assert value==(self[0x6f39]|128),('Source-bank publication',point,value,self[0x6f39])
                    if point[1]==t.raw_map:
                        assert t.pending is not None and not t.pending['macro']
                        t.pending['maps'].append(value);self.tick_raw_crossings+=1
                    else:self.tick_normal_io.append(('typed_audio_A',t.pointer()))
                else:self.tick_normal_io.append((key,value))
        return super().__setitem__(key,value)


class TickCPU(T.AuditCPU):
    def step(self):
        m=self.memory;point=T.point(self)
        tracker=getattr(m,'tick_tracker',None)
        if m.tick_side==0:byte,ret=0xcb03,0xcb25
        else:byte,ret=C.program()['mapping'][0xcb03],C.program()['mapping'][0xcb25]
        if point==(0xa6,byte):
            m.tick_byte_entries.append((T.N.get(m,'XgAudioDepth'),m[0x6f39],m[0xde]|m[0xdf]<<8,self.x,self.y))
            if tracker:tracker.begin(self)
        if point==(0xa6,ret):
            if tracker:tracker.end(self)
            else:m.tick_bytes.append((T.N.get(m,'XgAudioDepth'),self.a))
        if tracker:
            tracker.pending_store=None
            if point==(0xa6,tracker.reset):
                assert tracker.pending is None;tracker.model=None;tracker.record=None;tracker.expected_copy=None
            if point[0]==0xa6 and point[1]in tracker.stores:
                part=tracker.stores[point[1]];tracker.pending_store=(tracker.stack[part]+self.x,tracker.pointer(),part)
        if point==(0xfe,0x916c):
            m.tick_raw_return=(self.a,self.x,self.y,self.p,self.sp)
            if tracker:tracker.last_work=tuple(m[a]for a in STRUCTURAL)
        if point==(0xfe,0x9171):m.tick_join_return=(self.a,self.x,self.y,self.p,self.sp)
        if m[self.pc]==0xce:m.tick_dec_abs+=1
        old=getattr(m,'tick_source',None);m.tick_source=point
        try:return super().step()
        finally:m.tick_source=old


def rebind(seed,image,side):
    m=T.N.fork(seed);m.bundle=dict(m.bundle,raw=image)
    for win,tag in enumerate(tuple(m.rawtags)):
        if tag&128:m.raw_page(win,tag)
    m.tick_side=side
    m.__class__=TickBus;m.tick_tracker=Tracker(m,side)
    return m


def invoke(m):
    T.clear(m);m.tick_bytes=[];m.tick_byte_entries=[];m.tick_raw_return=None;m.tick_join_return=None;m.tick_dec_abs=0
    m.tick_normal_io=[];m.tick_raw_crossings=0
    c=TickCPU(memory=m,pc=0x915b)
    c.a,c.x,c.y,c.p,c.sp=0x55,7,91,0x31,0xe0;c.stPushWord(STOP-1)
    for n in range(500000):
        if(c.pc,c.sp)==(STOP,0xe0):break
        assert m[c.pc],('Actual native Update BRK',m.tick_side,T.point(c))
        c.step()
    else:raise AssertionError(('Actual Update bound',T.point(c)))
    assert m.tick_raw_return is not None and m.tick_join_return is not None
    tracker=m.tick_tracker
    assert tracker.pending is None
    assert tuple(m[a]for a in STRUCTURAL)==tracker.last_work,('Borrowers restore exact per-run codec state',m.tick_side)
    tracker.pointer()
    return dict(regs=T.regs(c),model_cycles=c.processorCycles,
        hardware_cycles=c.processorCycles+3*m.tick_dec_abs,
        raw_return=list(m.tick_raw_return),joined=list(m.tick_join_return),
        decoded_bytes=len(m.tick_bytes))


def state(m):
    t=m.tick_tracker
    zero=set(STRUCTURAL)
    publications=[]
    for address,(token,part,value)in sorted(t.pub.items()):
        assert list.__getitem__(m,address)==value,('Last typed stack-pointer publication',address)
        zero.add(address);publications.append((address,token,part))
    native=bytearray(list.__getitem__(m,slice(0,0x8000)))
    for address in zero:native[address]=0
    native[0x17b:0x200]=bytes(0x85)
    return(bytes(native),publications,tuple(map(bytes,m.ram)),tuple(m.rawtags),tuple(m.banks),
        tuple(m.chr_latches),bytes(m.vram),m.ppuctrl,m.ppu_addr,m.toggle,m.buffer,m.ppu_reads,m.upper,m.lastset,
        tuple(m.protection),getattr(m,'controller_pad',None),tuple(getattr(m,'serial_index',())))


def pair(models,label):
    rows=[invoke(m)for m in models]
    assert models[0].tick_bytes==models[1].tick_bytes,(label,'Every actual decoded/macro Byte output')
    assert rows[0]['joined']==rows[1]['joined'],(label,'Literal actual caller9171',rows)
    assert rows[0]['regs']==rows[1]['regs'],(label,'Complete Update AXYP/SP/PC',rows)
    states=[state(m)for m in models]
    if states[0]!=states[1]:
        differences=[(a,list.__getitem__(models[0],a),list.__getitem__(models[1],a))for a in range(0x8000)
            if not 0x17b<=a<0x200 and list.__getitem__(models[0],a)!=list.__getitem__(models[1],a)]
        raise AssertionError((label,'Full typed state',[i for i,(a,z)in enumerate(zip(*states))if a!=z],differences[:28]))
    assert models[0].tick_normal_io==models[1].tick_normal_io,(label,'All ordered hardware with source-bound dataA ledger')
    assert models[0].joint_reads==models[1].joint_reads,(label,'All ordered I/O reads')
    assert models[0].ram_writes==models[1].ram_writes,(label,'All private WRAM writes')
    assert models[0].joint_oam_dma==models[1].joint_oam_dma and models[0].ppu_log==models[1].ppu_log,(label,'PPU/OAM')
    for m in models:
        assert T.peek(m,0x1e1,0x200)==T.peek(models[0],0x1e1,0x200),(label,'Literal live frame')
        assert not m.blocked
    return rows


def new_pair(source,raw,image,area,event=0):
    models=[rebind(source,b,i)for i,b in enumerate((raw,image))]
    for m in models:T.N.put(m,AreaMusicQueue=area,EventMusicQueue=event)
    return models


def cue(source,raw,image,name,kind,role,frames):
    models=new_pair(source,raw,image,1<<role if kind=='area'else 2)
    if kind=='event':
        pair(models,(name,'registered area initialization beforeevent',role))
        for m in models:T.N.put(m,AreaMusicQueue=0,EventMusicQueue=1<<role)
    costs=[[],[]];flags=Counter();decoded=0;writes=0;cross=[0,0];retired=set()
    expected=next(r['id']for r in C.Encoder.V1.Current.Data.Storage.proposal()['records']
        if any(u['family']==FAMILIES[name]and u['role']==role and u['table']==(0 if kind=='area'else 2)for u in r['uses']))
    for frame in range(frames):
        rows=pair(models,(name,kind,role,frame))
        assert T.N.get(models[0],'XgAudioCharacter')==T.N.get(models[1],'XgAudioCharacter')==FAMILIES[name]
        if frame==0:
            assert expected in models[0].tick_tracker.visited and expected in models[1].tick_tracker.visited,(name,kind,role,'Actual source table root',expected)
        for side,row in enumerate(rows):costs[side].append(row['hardware_cycles']);cross[side]+=models[side].tick_raw_crossings
        flags[f"{rows[0]['raw_return'][3]:02X}/{rows[1]['raw_return'][3]:02X}"]+=1
        decoded+=rows[0]['decoded_bytes'];writes+=len(models[0].tick_normal_io)
        for at in range(0x17b,0x1e1):
            if list.__getitem__(models[0],at)!=list.__getitem__(models[1],at):retired.add(at)
    delta=[a-z for a,z in zip(*costs)]
    return dict(passed=True,name=name,family=FAMILIES[name],kind=kind,role=role,frames=frames,
        actual_initial_record=expected,visited_records=sorted(models[0].tick_tracker.visited|models[1].tick_tracker.visited),
        decoded_and_macro_bytes=decoded,actual9171_and_complete_Update_AXYP_SP_exact=True,
        full_native0100_017A_SMC33_live_stack_private_state_exact=True,
        precise_encoded_workspace_and_published_cursor_validation=True,all_ordered_hardware_with_source_audio_A_ledger_exact=True,
        full_private_writes_and_IO_reads_exact=True,raw_Tick_P_pairs=dict(flags),raw_source_bank_crossings=cross,
        old_cycles_mean=sum(costs[0])/frames,new_cycles_mean=sum(costs[1])/frames,
        old_cycles_peak=max(costs[0]),new_cycles_peak=max(costs[1]),mean_saved=sum(delta)/frames,
        worst_frame_regression=max(0,-min(delta)),cycle_saving_histogram=dict(sorted(Counter(delta).items())),
        retired_cells=sorted(retired),future_stack_lifetime_qualified=False,
        scope='Actual native915B Update from genuine initialized world, registered area/event cue, valid canonical nearframe. FullTick andactual FE916C/9171 plusgraphicsreturn; not completeNMI, mixerflush, fulltunepeak or IRQ proof.')


def transitions(source,raw,image,name):
    models=new_pair(source,raw,image,2);rows=[]
    schedule=[('ground',{'AreaMusicQueue':2}),('pause',{'GamePauseStatus':1}),
        ('pause_hold',{}),('resume',{'GamePauseStatus':0}),('event',{'EventMusicQueue':1}),
        ('event_continue',{}),('silence',{'EventMusicQueue':128}),('silence_hold',{}),
        ('restart_ground',{'AreaMusicQueue':2}),('switch_water',{'AreaMusicQueue':1}),
        ('switch_castle',{'AreaMusicQueue':8}),('restart_castle',{'AreaMusicQueue':8}),
        ('hurry_event',{'EventMusicQueue':64}),('hurry_continue',{})]
    for label,fields in schedule:
        for m in models:T.N.put(m,**fields)
        before=[(len(m.tick_tracker.model.output)if m.tick_tracker.model else 0)for m in models]
        endpoints=pair(models,(name,'transition',label))
        if label in('pause','pause_hold','silence','silence_hold'):
            assert all(not m.tick_bytes for m in models),(name,label,'No decoder advance')
            assert before==[(len(m.tick_tracker.model.output)if m.tick_tracker.model else 0)for m in models]
        rows.append(dict(label=label,fields=fields,registers=endpoints[0]['regs'],decoded_bytes=endpoints[0]['decoded_bytes'],
            old_cycles=endpoints[0]['hardware_cycles'],new_cycles=endpoints[1]['hardware_cycles']))
    return dict(passed=True,name=name,steps=rows,full_state_hardware_and_caller_exact=True,
        visited_records=sorted(models[0].tick_tracker.visited|models[1].tick_tracker.visited))


def formal(raw,image,names,frames):
    assert frames==128
    component=json.loads(COMPONENT.read_bytes());assert C.H(COMPONENT.read_bytes())==COMPONENT_SHA and component['passed']
    assert component['candidate_SHA256']==C.CANDIDATE
    q=json.loads(OUT.read_bytes())if OUT.exists()else dict(passed=False,stages={})
    assert not q['passed']
    q.update(parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,source_CPU_only=True,Mesen=False,ROM_files=0,
        runtime_mount_qualified=False,planned_families=FAMILIES,frames_per_cue=frames,
        immutable_component=dict(path=COMPONENT.relative_to(ROOT).as_posix(),SHA256=COMPONENT_SHA),
        executed_source_SHA256=C.H(Path(__file__).read_bytes()))
    bindings=dict(component['bindings']);bindings[COMPONENT.relative_to(ROOT).as_posix()]=COMPONENT_SHA
    for path in(Path(__file__),Path(T.__file__),Path(T.N.__file__),Path(T.J.__file__),Path(T.Q.P.__file__)):
        bindings[path.relative_to(ROOT).as_posix()]=C.H(path.read_bytes())
    for name,digest in bindings.items():
        path=Path(name);path=path if path.is_absolute()else ROOT/path
        assert C.H(path.read_bytes())==digest,('Current immutable binding',name)
    q['bindings']=bindings
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context():
            for name in names:
                assert name in FAMILIES
                source=T.Q.P.start(raw,name)
                result=q['stages'].setdefault(name,dict(cues={},transitions=None))
                for kind in('area','event'):
                    for role in range(7):
                        key=f'{kind}{role}'
                        if key in result['cues']:continue
                        result['cues'][key]=cue(source,raw,image,name,kind,role,frames);save()
                        r=result['cues'][key]
                        print('MUSIC_TICK_CUE '+json.dumps(dict(name=name,cue=key,record=r['actual_initial_record'],mean_saved=r['mean_saved'],worst_regression=r['worst_frame_regression'])),flush=True)
                if result['transitions']is None:result['transitions']=transitions(source,raw,image,name);save()
                result['passed']=True;save()
        q.pop('failure',None)
        q['passed']=set(q['stages'])==set(FAMILIES)and all(v.get('passed')for v in q['stages'].values())
        q['whole_Tick_prefix_and_registered_cue_semantics_qualified']=q['passed']
        q['coverage']=dict(paired_cue_frames=sum(r['frames']for v in q['stages'].values()for r in v['cues'].values()),
            families_complete=sorted(k for k,v in q['stages'].items()if v.get('passed')),
            visited_records=sorted({i for v in q['stages'].values()for r in v['cues'].values()for i in r['visited_records']}))
        q['remaining']=['FullIRQ/NMI lifetime andnativequalification','Fullsong/completeNMI peak bounds are notinferred from128-frame cue prefixes','CurrentSonicparent disjointbridge notpartofthisC6 execution']
        save()
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error));save();raise
    print('MUSIC_TICK_STAGE '+json.dumps(dict(passed=q['passed'],completed=q['coverage']['families_complete'],SHA256=C.H(OUT.read_bytes()),bytes=OUT.stat().st_size)),flush=True)
    return q


def smoke(raw,image,name='BASS',role=1,frames=1):
    with T.context():
        seed=T.Q.P.start(raw,name)
        models=[rebind(seed,b,i)for i,b in enumerate((raw,image))]
        for m in models:T.N.put(m,AreaMusicQueue=1<<role,EventMusicQueue=0)
        results=[]
        for frame in range(frames):
            rows=[invoke(m)for m in models]
            assert models[0].tick_bytes==models[1].tick_bytes,('Every actual Byte output',frame)
            assert rows[0]['joined']==rows[1]['joined'],('Literal caller9171',frame,rows)
            assert rows[0]['regs']==rows[1]['regs'],('Full Update AXYP',frame,rows)
            assert state(models[0])==state(models[1]),('Full typed state',frame,
                [i for i,(a,z)in enumerate(zip(state(models[0]),state(models[1])))if a!=z])
            assert models[0].tick_normal_io==models[1].tick_normal_io,('All ordered hardware except independently validated audio A maps',frame)
            diff=[(a,list.__getitem__(models[0],a),list.__getitem__(models[1],a))for a in range(0x8000)
                if not 0x17b<=a<0x200 and list.__getitem__(models[0],a)!=list.__getitem__(models[1],a)]
            results.append(dict(frame=frame,rows=rows,differing_native_SRAM=diff,
                maps=[[q for q in m.joint_io_writes if 0x5114<=q[0]<=0x5117]for m in models],
                APU=[[q for q in m.joint_io_writes if 0x4000<=q[0]<=0x4017 or 0x5010<=q[0]<=0x5015]for m in models]))
            assert results[-1]['APU'][0]==results[-1]['APU'][1]
        return results


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser();ap.add_argument('--name',default='BASS');ap.add_argument('--names',nargs='+');ap.add_argument('--role',type=int,default=1);ap.add_argument('--frames',type=int,default=1);ap.add_argument('--formal',action='store_true')
    args=ap.parse_args();raw=Ingress.parent();image=C.compose(raw)
    if args.formal:formal(raw,image,args.names or [args.name],args.frames)
    else:print('MUSIC_TICK_SMOKE '+json.dumps(smoke(raw,image,args.name,args.role,args.frames),separators=(',',':')),flush=True)
