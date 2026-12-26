"""Four joined EB8C routes from actual serialStart through first stage.

Frozen periodic Load and semantic continuation models are reused intact.
Following the pad0 release, the same CPU/stack continues at real Idle.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
from types import SimpleNamespace
import argparse,inspect,json,traceback,time
import compose_lives_music_candidate_1225 as Join
import qualify_music_c108_caller_continuation_1225 as Continuation
import observe_music_c108_pair_speed_periodic_1225 as Gate
import audit_card_music_dispatch_transport_1225 as Batch
import silius_events_1214 as Silius
import music_four_1214 as Four
import analyze_music_ram6_staging_1215 as Streams

ROOT=Path(__file__).resolve().parents[2]
KEY='EB8C_joined_Start_lives_routes_1225'
CHILD='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'
H=lambda b:sha256(b).hexdigest()
T,Y,Route=Batch.T,Batch.Y,Batch.Route
CASES={'JAY MCCRAY':10,'STEVE HERMANN':11}
BASE_OBSERVER_TYPES=Gate.O.observer_types


def jay_host_binding(raw,p):
    z=p['obj']['symbols'];images=p['obj']['images']
    def take(label,n,segment,origin):return list(images[segment][z[label]-origin:z[label]-origin+n])
    lower=take('Lower',24,'EXT',0xda2c);meta=take('Meta',24,'AUX',0xd767)
    starts=take('StreamStart',10,'SPLIT',0xd943);assert starts[4]&128
    stream=Streams.Stream(raw,lower,meta,starts[4]&127);banks=[]
    for _ in range(2):
        out=bytearray()
        while len(out)<8192:
            token=stream.read()
            if token<128:out.extend(stream.read()for _ in range(token+1))
            else:
                offset=stream.read();distance=4096-(token&15)*256-offset;length=(token>>4)-5
                if length==10:length=stream.read()or 256
                assert 0<distance<=len(out)
                for _ in range(length):out.append(out[-distance])
            assert len(out)<=8192
        banks.append(bytes(out))
    source=Silius.HOST.replace(' jsr $bc00',' jsr $bc00\n lda #15\n sta $72e5\n sta $72e6').replace(
        ' sta $4015',' sta $4015\n sta $72e5\n sta $72e6')
    old='.byte '+','.join(map(str,Silius.TRACKS));assert source.count(old)==1
    source=source.replace(old,'.byte '+','.join(map(str,Four.JAY_CUES)))
    source=source.replace(' sta $4015',' sta $5004\n sta $5015\n sta $4015')
    code=Silius.S.M.assemble(source,{'HOST':(0xdb00,240)})['images']['HOST']
    assert banks[1][0x1b00:0x1b00+len(code)]==code,'Exact installed Jay host source differs'
    needle=bytes.fromhex('a2ee8e1751');assert code.count(needle)==1
    writer=0xdb00+code.index(needle)+2
    return dict(passed=True,score=10,code_bank=6,code_PC='DB00',bytes=len(code),hex=code.hex(),SHA256=H(code),
        STX5117_PC=f'{writer:04X}',writer_PC=writer,source=source,
        installed_output_SHA256s=[H(b)for b in banks],
        source_SHA256s={str(Path(m.__file__).relative_to(ROOT)):H(Path(m.__file__).read_bytes())for m in(Silius,Four)},
        ownership='CurrentSilius host RunPHP/SEI/LDXEE/STX5117 retains gameplay-compatibleE110; literal current packet/host only, no donor score reconstruction or whole composer.',
        E110_SHA256=H(raw[16+110*8192:16+111*8192]),E127_SHA256=H(raw[16+127*8192:16+128*8192]))


def recording_types(*args,**kwargs):
    Bus0,CPU0=BASE_OBSERVER_TYPES(*args,**kwargs)
    class Bus(Bus0):
        def __init__(self,*a,**kw):self.joined_Load_PPU_read_heads=Counter();super().__init__(*a,**kw)
        def __getitem__(self,address):
            value=super().__getitem__(address)
            if address==0x2007 and self.cadence.active:
                self.joined_Load_PPU_read_heads[self.cadence_point,self.cadence.in_nmi]+=1
            return value
    class CPU(CPU0):
        def one(self):
            m=self.memory;m.joined_inside_CPU_step=True
            try:return super().one()
            finally:m.joined_inside_CPU_step=False
        def step(self):
            try:return super().step()
            except Gate.O.LoadReturned:
                self.memory.joined_PPU_read_counter_at_Load=self.memory.ppu_reads
                raise
    return Bus,CPU


def actual_function():
    source=inspect.getsource(Continuation.actual)
    old='                public_state,validation=state(cpu,obj,CT,old)'
    assert source.count(old)==1
    source=source.replace(old,'                m.joined_last_cpu=cpu\n'+old)
    scope=dict(vars(Continuation));exec(compile(source,__file__+'::retain_original_release_CPU','exec'),scope)
    return scope['actual'],H(source.encode())


def memory_value(s,key):
    kind,a,b=key
    return s['native'][a]if kind=='native'else s['ram'][a][b]


class Coverage:
    def __init__(self,m,c,p):
        self.memory,self.cpu,self.proof=m,c,p;self.enabled=False;self.phase='';self.maps=[];self.accesses=Counter();self.violations=[]
        self.origin_stack_reads=[]
    def access(self,m,i,kind):
        if not self.enabled or m is not self.memory or not isinstance(i,int):return
        p=self.proof
        if kind=='read'and p.active and 0x100+self.cpu.sp<=i<0x200 and p.stack.get(i,False):
            assert p.current_mn in('PLA','PLP','RTI')or p.current_mn=='LDA'and p.current_mode in('abs','abx','aby'),('Unhandled origin stack reader',Y.point(self.cpu),i,p.current_mn,p.current_mode)
            self.origin_stack_reads.append(dict(phase=self.phase,address=f'{i:04X}',mnemonic=p.current_mn))
        if 0x6000<=i<0x8000:bank=m.low_bank
        elif i>=0x8000:
            tag=m.rawtags[(i-0x8000)//8192]
            if tag&128:return
            bank=tag&7
        else:return
        self.accesses[self.phase,kind,bank]+=1
    def mapping(self,m,i,v):
        if self.enabled and m is self.memory and isinstance(i,int)and(0x5113<=i<=0x5117 or i==0x5100):
            self.maps.append(dict(phase=self.phase,point=Y.point(self.cpu),register=f'{i:04X}',value=v))
            assert i!=0x5100 or v==3,'Native mode3 retained'


class Runner(Batch.Runner):
    def __init__(self,m,label,obj,old):
        self.m,self.label,self.c,self.obj,self.old=m,label,m.joined_last_cpu,obj,old
        self.initial_tags=tuple(m.rawtags);assert len(m.ram)==8 and m.low_bank==0
        self.p=Y.Provenance();self.cov=Coverage(m,self.c,self.p)
        self.phase='';self.head=None;self.in_step=False;self.audio_stop=None;self.writes=[];self.last={}
        self.y_proofs=[];self.audio_calls=[];self.queue_events=[];self.current_writes=[];self.events=[];self.count=0
        self.ptr=Batch.PointerOrigin(self);self.last_physical={};self.audio_keys=set();self.before_nmi=None;self.host=[]
        self.E_reads=[];self.E_writes=[]
        m.continuation_stage=None # retired observer output metadata only
    def until(self,predicate,bound=2500000):
        return super().until(predicate,bound)
    def key(self,address):
        if not isinstance(address,int):return None
        if 0x6000<=address<0x8000 and self.m.low_bank:return('ram',self.m.low_bank,address&8191)
        if address>=0x8000:
            tag=self.m.rawtags[(address-0x8000)//8192]
            if not tag&128:
                bank=tag&7
                return('native',0x6000+(address&8191),0)if bank==0 else('ram',bank,address&8191)
            return None
        return('native',address,0)
    def write(self,address,value):
        if not self.in_step or not isinstance(address,int):return
        key=self.key(address);super().write(address,value)
        if key is not None:
            self.last_physical[key]=self.writes[-1]
            if self.audio_stop:self.audio_keys.add(key)
        if address==0x5117:self.E_writes.append(dict(self.writes[-1],code_tag=self.m.rawtags[(self.c.pc-0x8000)//8192]if self.c.pc>=0x8000 else-1))
    def E_read(self,address,value):
        if not self.in_step or not isinstance(address,int)or address<0xe000 or self.m.rawtags[3]!=0xee:return
        if not getattr(self.m,'joined_inside_CPU_step',False):return
        if 'prelude'in self.phase:return
        owner='audio'if self.audio_stop else'NMI/native'if self.phase.startswith('NMI')else'Main/native'
        self.E_reads.append(dict(phase=self.phase,point=Y.point(self.c),address=address,value=value,owner=owner))
    def step(self):
        if 'prelude'in self.phase:
            # No origin has been introduced in this unchanged BPL prefix.
            # Execute the same currentCPU instructions, retaining write/I/O
            # ownership and public comparisons without inactive taint parsing.
            assert not self.p.active and not self.ptr.active
            c=self.c
            if self.audio_stop and(c.pc,c.sp)==self.audio_stop:self.audio_stop=None
            bank,pc=Y.point(c)
            assert not(bank==3 and 0xb62c<=pc<0xb64e),'Changed renderbody cannot enter coldprefix'
            if pc==0xf05d and bank>=0:
                sp=c.sp;ret=self.m[0x101+sp]+256*self.m[0x102+sp]+1
                assert self.audio_stop is None;self.audio_stop=(ret,sp+2)
                self.audio_calls.append(dict(phase=self.phase,point=(bank,pc),queue=self.m[0x101]))
            self.head=dict(physical_PRG=bank,PC=f'{pc:04X}',kind='instruction')
            self.cov.phase=self.phase;self.cov.enabled=True;self.in_step=True
            try:c.step()
            finally:self.in_step=False;self.cov.enabled=False
            return
        if Y.point(self.c)in((102,0xba2c),(102,0xbad8)):
            self.host.append(dict(phase=self.phase,point=Y.point(self.c),kind='init'if self.c.pc==0xba2c else'initdone',
                JMode=self.m[0x7380],tag=self.m[0x731d],raw=self.m[0x727d]))
        super().step()
    def snap(self):
        public,validation=Continuation.state(self.c,self.obj,T,self.old)
        s=Route.snapshot(self.m)
        # Frozen eight-bank public PPU state. ppu_reads is a host metric,
        # retained separately below; every actual cursor/buffer/latch remains.
        s['PPU']=(tuple(public['PPU']),public['upper'],public['lastset'])
        # The same frozen physical-code projection, only after validation.
        ram=list(s['ram']);copy=bytearray(ram[4])
        copy[0x1a2c:0x1bfe]=bytes(466);copy[0x1767:0x1780]=bytes(25);copy[0x1943:0x1956]=bytes(19)
        ram[4]=bytes(copy);s['ram']=tuple(ram)
        return s,public,validation
    def record(self,entry):
        s,public,validation=self.snap()
        apu=[r for r in self.current_writes if(0x4000<=int(r['address'],16)<=0x4017 and r['address']!='4014')or 0x5000<=int(r['address'],16)<=0x5015]
        audio_changes=[]
        if self.before_nmi is not None:
            for key in sorted(self.audio_keys):
                if memory_value(self.before_nmi,key)!=memory_value(s,key):audio_changes.append(key)
        return dict(phase=self.phase,registers=Y.regs(self.c),entry_registers=entry,snapshot=s,
            public=public,validation=validation,APU_writes=apu,last_writer=dict(self.last),
            E_reads=[x for x in self.E_reads if x['phase']==self.phase],
            host_PPUDATA_read_counter=self.m.ppu_reads,
            last_physical=dict(self.last_physical),audio_changes=audio_changes,
            all_writes_SHA256=H(json.dumps(self.current_writes,separators=(',',':')).encode()),writes=len(self.current_writes))
    def nmi(self,task):
        self.before_nmi=self.snap()[0];self.audio_keys=set()
        # Existing inactive scheduler phase metadata, with no native139 write.
        self.m.cadence.normal_origin_now()
        row=super().nmi(task);self.before_nmi=None
        return row


def route_pair(raw,image,p,name,host_binding):
    target=CASES[name];actual,derived=actual_function()
    with patch.object(Gate.O,'observer_types',recording_types):
        original=actual(raw,p['parent']['before'],name,target,old=True)
        print('JOINED_ORIGINAL_LOAD_READY',name,len(original.cadence_source_trace),flush=True)
        child=actual(image,p['obj'],name,target,reference=original.cadence_source_trace,periodic=True)
    print('JOINED_CHILD_LOAD_READY',name,len(child.cadence_effects),flush=True)
    contracts=[Continuation.return_relation(code,obj,p['parent']['layout']if old else p['layout'])for code,obj,old in
        ((raw,p['parent']['before'],True),(image,p['obj'],False))]
    Continuation.compare_load(original.continuation_load_record,child.continuation_load_record,*contracts,'Joined_typed_Load_return')
    assert len(original.cadence_source_trace)==len(child.cadence_source_trace)
    for a,b in zip(original.continuation_checkpoints,child.continuation_checkpoints):
        Continuation.compare(a['public'],b['public'],'Joined_'+a['stage'])
    Continuation.compare(dict(IO=original.continuation_IO,reads=original.continuation_reads),
        dict(IO=child.continuation_IO,reads=child.continuation_reads),'Joined_original_Main_release_IO')
    runners=[Runner(original,'baseline',p['parent']['before'],True),Runner(child,'candidate',p['obj'],False)]
    rows=[];prefix=[];stop=None
    def hook(r):
        cls=type(r.m);get,put=cls.__getitem__,cls.__setitem__
        def read(m,i):
            v=get(m,i);r.cov.access(m,i,'read')
            if m is r.m and r.in_step:r.ptr.bus_read(i);r.E_read(i,v)
            return v
        def write(m,i,v):
            r.cov.access(m,i,'write');r.cov.mapping(m,i,v)
            if m is r.m:
                r.write(i,v)
                if r.in_step and r.head and r.head['kind']=='hardware-NMI':r.ptr.hardware_write(i)
            return put(m,i,v)
        return patch.object(cls,'__getitem__',read),patch.object(cls,'__setitem__',write)
    hooks=[x for r in runners for x in hook(r)]
    from contextlib import ExitStack
    with ExitStack()as stack:
        for h in hooks:stack.enter_context(h)
        for r in runners:r.idle('first_following_pad_release')
        for index in range(240):
            before=[Route.Exit.state(r.m)for r in runners];assert before[0]==before[1],('Joined prelude phase',index,before)
            if before[0]['OperMode']==1 and before[0]['OperMode_Task']==1 and before[0]['ScreenRoutineTask']==10:break
            nmis=[r.nmi('prelude'+str(index))for r in runners];mains=[r.main('prelude'+str(index))for r in runners]
            for phase,pair in(('NMI',nmis),('Main',mains)):
                Continuation.compare(pair[0]['public'],pair[1]['public'],'Joined_prelude_'+phase+str(index))
            prefix.append(dict(index=index,before=before[0],after=Route.Exit.state(runners[0].m),
                public_SHA256=H(json.dumps(mains[0]['public'],separators=(',',':')).encode())))
            for r in runners:r.idle('prelude'+str(index))
        else:raise AssertionError('Joined Task10 bound')
        for task in('Task10','Task11','Task12'):
            rows.append([r.nmi(task)for r in runners]);rows.append([r.main(task)for r in runners])
            for r in runners:r.idle(task)
        rows.append([r.nmi('Setup')for r in runners])
        proof_prefix=[]
        for r in runners:
            r.begin('Main-Setup-prefix');r.until(lambda:r.ptr.dead is not None)
            assert len(r.y_proofs)==2 and not r.p.active and not r.ptr.consumer
            proof_prefix.append(r.record(Y.regs(r.c)))
        rows.append(proof_prefix)
        rows.append([r.main('Setup')for r in runners])
        for r in runners:r.idle('Setup')
        reference=runners[0].nmi('FirstTick-reference')
    values=lambda row:[(x['address'],x['value'])for x in row['APU_writes']if x['address']!='4016']
    byphase={a['phase']:(a,b)for a,b in rows}
    shifted=[(byphase['NMI-before-Setup'][0],byphase['NMI-before-Task12'][1]),
        (reference,byphase['NMI-before-Setup'][1])]
    shifted_keys=set();audio=[]
    owned_E_reads=set()
    for a,b in shifted:
        assert values(a)==values(b),('Joined derived audio packet differs',name,a['phase'],b['phase'],values(a),values(b))
        keys=set(map(tuple,a['audio_changes']))|set(map(tuple,b['audio_changes']))
        keys={k for k in keys if k[0]!='native'or not(0x100<=k[1]<0x200 or k[1]in(7,8,9,10,0x7ff4,0x7ff5,0x7ff6))}
        bad=[dict(key=k,baseline=memory_value(a['snapshot'],k),candidate=memory_value(b['snapshot'],k))for k in sorted(keys)
            if memory_value(a['snapshot'],k)!=memory_value(b['snapshot'],k)]
        assert not bad,('Joined shifted live audio state differs',name,a['phase'],bad[:24])
        Ekey=lambda x:(tuple(x['point']),x['address'],x['value'])
        ae=[Ekey(x)for x in a['E_reads']if x['owner']=='audio']
        be=[Ekey(x)for x in b['E_reads']if x['owner']=='audio']
        assert ae==be,('Joined owned audio E-read sequence differs',name,a['phase'],b['phase'])
        owned_E_reads.update((b['phase'],*v)for v in be)
        shifted_keys.update(keys);audio.append(dict(baseline=a['phase'],candidate=b['phase'],ordered_APU_exact=True,
            ordered_APU=values(a),live_audio_fields_exact=len(keys),owned_E_read_sequence_exact=True,
            owned_E_read_count=len(ae),owned_E_read_sequence_SHA256=H(json.dumps(ae,separators=(',',':')).encode())))
    early_E=False;E_contract=None
    emaps=byphase['NMI-before-Task12'];newmaps=[x['snapshot']['maps']for x in emaps]
    if newmaps[0]!=newmaps[1]:
        assert name=='JAY MCCRAY'and newmaps[0][:3]==newmaps[1][:3]and newmaps[0][3]==255 and newmaps[1][3]==238
        setup=byphase['NMI-before-Setup'];assert all(x['snapshot']['maps'][3]==238 for x in setup)
        writer=host_binding['writer_PC'];writers=[]
        for r,phase in((runners[0],'NMI-before-Setup'),(runners[1],'NMI-before-Task12')):
            actual=[e for e in r.E_writes if e['phase']==phase and e['value']==238]
            assert len(actual)==1 and actual[0]['owner']=='audio'and actual[0]['code_tag']==6
            assert actual[0]['writer']['physical_PRG']==6 and int(actual[0]['writer']['PC'],16)==writer
            assert bytes(r.m.ram[6][0x1b00:0x1b00+host_binding['bytes']])==bytes.fromhex(host_binding['hex'])
            writers.append(actual[0])
        hits=[];counts=Counter()
        for row in runners[1].E_reads:
            if row['phase']not in('NMI-before-Task12','Main-Task12','NMI-before-Setup'):continue
            expected=raw[16+127*8192+(row['address']&8191)]
            if row['value']==expected:role='literal currentE127 byte'
            else:
                assert row['owner']=='audio'and(row['phase'],tuple(row['point']),row['address'],row['value'])in owned_E_reads,('Unowned early E differential read',name,row,expected)
                role='exact shifted audio event E-read'
                hits.append(dict(row,current_E127_byte=expected,contract=role))
            counts[row['phase'],role]+=1
        early_E=True;E_contract=dict(passed=True,earlier_phase='NMI-before-Task12',normal_convergence='NMI-before-Setup',
            before_E=255,owned_E=238,exact_current_writers=writers,host_binding_SHA256=H(json.dumps(host_binding,separators=(',',':')).encode()),
            actual_read_counts=[dict(phase=p,contract=role,reads=n)for(p,role),n in sorted(counts.items())],
            differential_read_hits=hits,all_other_reached_E_reads_equal_current_E127=True,
            scope='Reached nativeCPU-step bus reads only; provenance operand probes occur outside the explicitCPU-one marker. Every actualCPU read is included. No wholeE-window equality mask or arbitraryalternate-map/IRQ/DMC reachability grant.')
    comparisons=[]
    for a,b in rows:
        d=Route.differences(a['snapshot'],b['snapshot']);unexpected=[];native=[];ram=[]
        for item in d['native']:
            address=int(item['address'],16);key=('native',address,0)
            dead=0x17b<=address<=0x100+min(a['registers'][4],b['registers'][4])
            role='deadstack'if dead else'rarecall transport'if address in(0x7ff4,0x7ff5,0x7ff6)else'owned tasktarget'if address==9 else'area cue lead'if address==0x101 else'paired audio state'if key in shifted_keys else None
            native.append(dict(**item,role=role,last_writers=[x['last_physical'].get(key)for x in(a,b)]))
            if role is None:unexpected.append(native[-1])
        for item in d['WRAM']:
            key=('ram',item['bank'],int(item['offset'],16));writers=[x['last_physical'].get(key)for x in(a,b)]
            role='paired audio state'if key in shifted_keys and any(w and w['owner']=='audio'for w in writers)else None
            ram.append(dict(**item,role=role,last_writers=writers))
            if role is None:unexpected.append(ram[-1])
        regs=[a['registers'],b['registers']]
        assert all(regs[0][i]==regs[1][i]for i in(0,1,3,4,5)),('Joined nonY public tuple differs',a['phase'],regs)
        other=dict(d['other']);typed_E=False
        if early_E and a['phase']in('NMI-before-Task12','Main-Task12')and set(other)<=set(('maps','banks')):
            am,bm=a['snapshot']['maps'],b['snapshot']['maps'];ab,bb=a['snapshot']['banks'],b['snapshot']['banks']
            assert am[:3]==bm[:3]and ab[:3]==bb[:3]and(am[3],bm[3],ab[3],bb[3])==(255,238,127,110)
            typed_E=True;other={}
        assert not unexpected and not d['VRAM']and not other,('Joined unexplained state delta',a['phase'],unexpected[:24],d['VRAM'][:8],other)
        for field in('FrameCounter','ScreenTimer','native_joypad','physical_controller_pad','OAM256_SHA256','VRAM_queue_native_SHA256','queue_controls','mode_controls'):
            assert a['public'][field]==b['public'][field],('Joined native clock/input/public output',a['phase'],field)
        comparisons.append(dict(phase=a['phase'],registers=regs,native_deltas=native,WRAM_deltas=ram,
            host_PPUDATA_read_counters=[x['host_PPUDATA_read_counter']for x in(a,b)],
            VRAM_deltas=d['VRAM'],other_deltas=d['other'],public_outputs_clocks_input_exact=True,
            exact_owned_E_relation=typed_E,raw_APU_and_controller_writes=[x['APU_writes']for x in(a,b)],
            complete_state_hashes=[Route.digest(x['snapshot'])for x in(a,b)],
            APU_packets=[values(x)for x in(a,b)],write_ledgers_SHA256=[x['all_writes_SHA256']for x in(a,b)]))
    for r in runners:
        cues=[e for e in r.queue_events if e['value']==1]
        assert len(cues)==1 and cues[0]['writer']['physical_PRG']==8 and cues[0]['writer']['PC']=='BFA1'
        assert cues[0]['phase']==('Main-Task12'if r.old else'Main-Task11')
    assert Route.Exit.state(runners[0].m)==Route.Exit.state(runners[1].m)
    assert all(Route.Exit.state(r.m)['OperMode_Task']==3 for r in runners)
    return dict(passed=True,name=name,target=target,derived_actual_observer_SHA256=derived,
        Load_and_pending_Main_release_exact=True,original_pending_Main_same_CPU=True,
        Load_contracts=contracts,Load_records=[Continuation.summary(m)for m in(original,child)],
        Load_PPUDATA_diagnostic=[dict(label=label,counter_at_Load=m.joined_PPU_read_counter_at_Load,
            counter_after_route=m.ppu_reads,read_heads=[dict(point=point,in_NMI=in_nmi,reads=n)
                for(point,in_nmi),n in sorted(m.joined_Load_PPU_read_heads.items())])for label,m in(('baseline',original),('candidate',child))],
        postLoad_prelude=prefix,rows=comparisons,derived_audio_shift=audio,
        exact_early_E_owner_contract=E_contract,
        runners=[dict(label=r.label,Y_proofs=r.y_proofs,pointer=dict(dispatches=r.ptr.dispatches,events=r.ptr.events,
            sole_own_dispatch=r.ptr.authorized_jump,complete_overwrite=r.ptr.dead,consumer=r.ptr.consumer),
            queue_writes=r.queue_events,audio_calls=r.audio_calls,host_events=r.host,
            final_state=Route.Exit.state(r.m),all8WRAM=True,
            origin_stack_reads=r.cov.origin_stack_reads,
            WRAM_access_counts=[dict(phase=p,kind=k,bank=b,count=n)for(p,k,b),n in sorted(r.cov.accesses.items())])for r in runners],
        native_fields_repaired_after_Load=False,registers_repaired=False,
        scope='Actual8-bank initialized serial menuStart, originalLoadreturn/pendingMain/release then same releaseCPU through nativeIdle/NMI and firststage task3. Existing inLoad periodic instruction-boundary/fixed514DMA model, then inactive source normal scheduler only. No whole-route physical timing or gameplayMain/Y176-ready claim.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--precheck',action='store_true');p.add_argument('names',nargs='*');a=p.parse_args()
    start=time.monotonic();raw,image,pinfo,facade,binding=Gate.reviewed(SimpleNamespace(output=ROOT/'build/music-page-wait-1215',root_reviewed_sha=Gate.CHILD))
    joined,pinfo,journal,grant=Join.plan(raw);assert H(joined)==CHILD and Join.inverse(joined)==raw
    layout=json.loads((ROOT/'build/lives-music-composition-1225/receipt.json').read_bytes())
    assert layout['candidate_SHA256']==CHILD and layout['source_SHA256']==H(Path(Join.__file__).read_bytes())
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());previous=outer.get(KEY)
    if previous and previous['source_SHA256']!=H(Path(__file__).read_bytes()):
        assert not previous['passed']
        previous=dict(receipt=previous,classification='Unqualified observer histories retained: shortMain bound; host-onlyppuread counter; then real unbound earlyE127->110 owner relation atJayNMI-beforeTask12. New exact host/source/read-sequence contract is separatelyproved; initial map stop is not relabelled an equality pass.')
    else:previous=None
    q=(outer.get(KEY)if previous is None else None)or dict(passed=False,
        source_only=True,Mesen=False,ROM_files=0,new_allocation=False,input_SHA256=H(raw),candidate_SHA256=CHILD,
        source_SHA256=H(Path(__file__).read_bytes()),layout_SHA256=H(json.dumps(layout,separators=(',',':')).encode()),
        layout_source_SHA256=layout['source_SHA256'],frozen_continuation_source_SHA256=H(Path(Continuation.__file__).read_bytes()),
        prerequisite_binding=binding,rows={})
    if previous:q['previous_attempts']=[previous]
    assert q['source_SHA256']==H(Path(__file__).read_bytes())
    q['Jay_current_host_binding']=jay_host_binding(raw,pinfo)
    if a.precheck:
        with patch.object(Route.Plan,'KEY',KEY):Route.Plan.save(path,q)
        print('JOINED_HOST_PRECHECK',q['Jay_current_host_binding']['passed'],q['Jay_current_host_binding']['STX5117_PC'],flush=True)
        return
    names=a.names or CASES;assert set(names)<=set(CASES)
    with patch.object(Route.Plan,'KEY',KEY):
        for name in names:
            if name in q['rows']:continue
            try:q['rows'][name]=route_pair(raw,joined,pinfo,name,q['Jay_current_host_binding'])
            except Exception as e:
                q['rows'][name]=dict(passed=False,first_counterexample=repr(e),traceback=traceback.format_exc(limit=6))
                print('JOINED_ROUTE_STOP',name,repr(e),flush=True)
                Route.Plan.save(path,q);break
            Route.Plan.save(path,q);print('JOINED_ROUTE_PASS',name,flush=True)
        q['passed']=set(q['rows'])==set(CASES)and all(x['passed']for x in q['rows'].values());q['last_invocation_seconds']=round(time.monotonic()-start,3)
        Route.Plan.save(path,q)
    assert H((Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())==Join.PIN


if __name__=='__main__':main()
