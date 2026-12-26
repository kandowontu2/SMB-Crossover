"""Semantic continuation of actual serial Start through the original Main.

The frozen periodic observer owns only the admitted Load. At its return-site
instruction, this adapter records the state and retires observer phase metadata.
It does not unwind/reconstruct the caller, write native state or claim physical
timing for the following inactive source scheduler.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,importlib,inspect,json,time,traceback
import observe_music_c108_cadence_1225 as O

ROOT=O.ROOT;H,J=O.H,O.J
FROZEN_SHA='1c14003507fcf0163f3b3e09d2cedd63c08810f098eebb40632520f7d8ff7c16'
KEY='Music_C108_caller_continuation_1225'


def old_public(cpu,obj,CT):
    """AEC2 validation with its unmodified, non-SPLIT worker layout."""
    m=cpu.memory;z=obj['symbols'];own=lambda at,n:bytes(m.ram[4][(at+i)&8191]for i in range(n))
    actual=own(0xda2c,466);expected=obj['images']['EXT'].ljust(466,b'\0')
    assert len(actual)==len(expected)==466
    mutable=set(range(z['Lower']-0xda2c,z['Lower']-0xda2c+24))
    mutable.update((z['Index']+1-0xda2c,z['RefillCall']+1-0xda2c,z['RefillCall']+2-0xda2c))
    bad=[(i,a,b)for i,(a,b)in enumerate(zip(actual,expected))if i not in mutable and a!=b]
    if bad:raise O.FirstCounterexample('AEC2_static_EXT_mutation',dict(differences=bad[:24]))
    aux=own(0xd767,25);split=own(0xd943,19)
    if aux[-1:]!=b'\0'or split!=m.continuation_initial_split:
        raise O.FirstCounterexample('AEC2_AUX_or_preserved_SPLIT_mutation',dict(AUX=aux.hex(),SPLIT=split.hex(),initial=m.continuation_initial_split.hex()))
    for i in(0,2,3):
        if own(z[f'ReadSite{i}'],3)!=b'\x20'+z['Fetch'].to_bytes(2,'little'):
            raise O.FirstCounterexample('AEC2_token_reader_static_operand',dict(site=i))
    callback=int.from_bytes(own(z['RefillCall']+1,2),'little')
    assert callback in(0xd9e1,z['Refill'])
    ram=[]
    for bank,data in enumerate(m.ram):
        copy=bytearray(data)
        if bank==4:
            copy[0x1a2c:0x1bfe]=bytes(466);copy[0x1767:0x1780]=bytes(25);copy[0x1943:0x1956]=bytes(19)
        ram.append(H(copy))
    state=dict(regs=list(CT.regs(cpu)),native_SHA256=H(CT.peek(m,0,0x17b)+CT.peek(m,0x101+cpu.sp,0x8000)),
        all8RAM_SHA256=ram,logical_reader=dict(Index=own(z['Index']+1,1).hex(),Lower=own(z['Lower'],24).hex(),
            Meta=aux[:24].hex(),callback='Refill'if callback==z['Refill']else'Native',counters=own(0xda26,6).hex()),
        maps=list(m.rawtags),banks=list(m.banks),low_bank=m.low_bank,CurrentBank=O.physical(m,0x145),CurrentBankC=O.physical(m,0x7da1),
        PPU=[m.ppu_addr,m.toggle,m.buffer,m.ppuctrl],PPU_shadow=m.cadence_ppu.state(),CHR=list(m.chr_latches),
        upper=m.upper,lastset=m.lastset,VRAM_SHA256=H(bytes(m.vram)),native_joypad=O.snapshot(cpu,z,CT)['native_joypad'],
        FrameCounter=CT.N.get(m,'FrameCounter'),ScreenTimer=CT.N.get(m,'ScreenTimer'))
    detail=dict(validated_static_EXT_bytes=466-len(mutable),declared_mutable_offsets=sorted(mutable),
        AUX_padding_and_SPLIT19_exact=True,SPLIT19_verified_against='actual admitted pre-mount AEC2 bytes',token_reader='Fetch',
        inactive_stack_exclusion=[0x17b,0x101+cpu.sp],projection='Same three physical RAM4 code ranges as frozen observer; old SPLIT bytes must remain literal. No native/clock/input/output/peripheral mask.')
    return state,detail


def state(cpu,obj,CT,old=False):
    result,validation=old_public(cpu,obj,CT)if old else O.public_return(cpu,obj,CT)
    m=cpu.memory
    result.update(OAM256_SHA256=H(CT.peek(m,0x200,0x300)),
        VRAM_queue_native_SHA256=H(CT.peek(m,0x4ae,0x604)),
        queue_controls={n:CT.N.get(m,n)for n in('VRAM_Buffer1_Offset','VRAM_Buffer2_Offset','VRAM_Buffer_AddrCtrl')},
        mode_controls={n:CT.N.get(m,n)for n in('OperMode','OperMode_Task','ScreenRoutineTask','CrossoverMenuState')},
        NmiDisable=O.physical(m,0x139),DisableScreenFlag=O.physical(m,0x775),Mirror_PPUMASK=O.physical(m,0x77a),
        physical_controller_pad=getattr(m,'controller_pad',None))
    return result,validation


def types(prior,obj,CT,target,reference,periodic,old):
    BaseBus,BaseCPU=O.observer_types(prior,obj,CT,target,reference,periodic)
    class Bus(BaseBus):
        def __init__(self,*args,**kwargs):
            self.continuation_stage=None;self.continuation_IO=[];self.continuation_reads=[]
            self.continuation_scheduler=[];self.continuation_initial_split=None
            self.continuation_load_record=None;self.continuation_checkpoints=[]
            super().__init__(*args,**kwargs)
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if self.continuation_stage and at in(0x2007,0x4016,0x4017):
                self.continuation_reads.append(dict(stage=self.continuation_stage,point=self.cadence_point,address=at,value=value))
            return value
        def __setitem__(self,at,value):
            if self.continuation_stage and isinstance(at,int)and 0x2000<=at<0x6000:
                self.continuation_IO.append(dict(stage=self.continuation_stage,point=self.cadence_point,address=at,value=value&255))
            return super().__setitem__(at,value)
    class CPU(BaseCPU):
        def step(self):
            m=self.memory
            if not isinstance(m,Bus):return super().step()
            if CT.point(self)==(0x8e,obj['symbols']['LoadIfNeeded'])and self.a==target and m.cadence_call is None:
                m.continuation_initial_split=bytes(m.ram[4][0x1943:0x1956])
            try:return super().step()
            except O.LoadReturned as done:
                assert done.args[0]is m and m.continuation_load_record is None
                public,validation=state(self,obj,CT,old)
                m.continuation_load_record=dict(public=public,validation=validation,
                    snapshot=m.cadence_final,point=CT.point(self),CPU_identity=id(self),
                    pending_edges=list(m.cadence.pending),phase_dots=m.cadence.dots,
                    scope='Same CPU and caller stack; Load return-site instruction has not yet executed.')
                if m.cadence.pending:
                    raise O.UnboundTiming('Latched edge at semantic Load handoff must not be silently discarded')
                # Observer metadata only. The native return-site instruction and
                # original Main continue below without unwinding their stack.
                m.cadence.active=False;m.cadence.enabled_span=False;m.cadence_return=None
                m.continuation_stage='pending_Main'
                m.cadence.events.append(dict(kind='semantic_continuation_handoff',dots=m.cadence.dots,
                    point=CT.point(self),scope='Periodic observer retired; following route uses existing inactive source scheduler, without whole-route hardware timing claim.'))
                return self.one()
    return Bus,CPU


def actual(image,obj,name,target,reference=None,periodic=False,old=False):
    F=importlib.import_module('qualify_music_shared_fetch_context_1221')
    A=importlib.import_module('audit_jay_start_admission_1215')
    prior=F.Frames.Q.ISR.Prior;CT=prior.T;N,W=prior.N,prior.W
    Bus,CPU=types(prior,obj,CT,target,reference,periodic,old);ordinary=prior.Base.Profile.normal_nmi
    original_public=O.public_return
    def public(cpu,code,context):return old_public(cpu,code,context)if old else original_public(cpu,code,context)
    def normal(m):
        if m.cadence.active:raise O.UnboundTiming('Inactive scheduler attempted during admitted Load')
        event=dict(stage=m.continuation_stage or'preLoad',before=O.physical(m,0x139),after=0,
            scope='Existing inactive source scheduler owns native139 setup, not an adapter repair; no whole-route timing claim.')
        m.continuation_scheduler.append(event)
        m.cadence.normal_origin_now()
        return ordinary(m)
    class Calls(A.R.Probe.I.Hot.Main.Calls):
        def run(self,cpu,stop):
            super().run(cpu,stop)
            m=cpu.memory
            if isinstance(m,Bus)and m.continuation_stage:
                public_state,validation=state(cpu,obj,CT,old)
                m.continuation_checkpoints.append(dict(stage=m.continuation_stage,public=public_state,validation=validation,
                    original_Main_return=tuple(stop),CPU_identity=id(cpu),minimum_SP=self.minimum,
                    IO_count=len(m.continuation_IO),read_count=len(m.continuation_reads)))
                if m.continuation_stage=='pending_Main':
                    assert id(cpu)==m.continuation_load_record['CPU_identity'],'Original caller CPU must finish'
    with CT.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),\
         patch.object(CT.Q.P.O.UI.F,'NesMPU',CPU),patch.object(CT.B.Profile,'normal_nmi',normal),\
         patch.object(CT.Q.P.E,'Cold',prior.Long.LongCold),patch.object(A.R,'Bus',Bus),\
         patch.object(A.R,'CPU',CPU),patch.object(A.N,'Bus',Bus),patch.object(A.N,'NesMPU',CPU),\
         patch.object(O,'public_return',public):
        identities=A.R.Probe.I.Current.Cadence.Previous.roster(image);m=A.R.full_menu(image,0)
        A.N.put(m,NmiDisable=255);CT.Q.P.O.UI.key(m,64);A.title_ready(m);A.open_select(m)
        m.cadence_navigation=A.navigate(m,name,identities,image)
        CT.B.main_step(m,16,Calls())
        for frames in range(81):
            if m.continuation_load_record is not None:break
            CT.B.main_step(m,0,Calls())
        else:raise O.FirstCounterexample('serial_Start_did_not_complete_Load',dict(name=name,ingresses=m.cadence_load_ingresses))
        assert len(m.continuation_checkpoints)==1
        m.continuation_stage='first_following_pad_release'
        CT.B.main_step(m,0,Calls())
        assert len(m.continuation_checkpoints)==2 and not m.blocked
        if periodic and not m.cadence_effects:raise O.FirstCounterexample('no_periodic_normal_NMI',dict(name=name))
        return m


def summary(m):
    load=dict(m.continuation_load_record);load.pop('CPU_identity')
    points=[]
    for row in m.continuation_checkpoints:
        item=dict(row);item.pop('CPU_identity');points.append(item)
    return dict(Load=load,checkpoints=points,normal_NMIs=len(m.cadence_effects),
        source_reads=len(m.cadence_source_trace),source_sequence_SHA256=H(J(m.cadence_source_trace)),
        continuation_IO=m.continuation_IO,continuation_reads=m.continuation_reads,
        continuation_scheduler=m.continuation_scheduler,
        original_Main_same_CPU_and_stack=True,phase_handoff_events=[e for e in m.cadence.events if e['kind']=='semantic_continuation_handoff'])


def compare(left,right,label):
    fields=[k for k in left if left[k]!=right[k]]
    if fields:raise O.FirstCounterexample(label,dict(fields=fields,parent={k:left[k]for k in fields},child={k:right[k]for k in fields}))


def return_relation(image,obj,layout):
    """Bind the sole typed internal PC relation to exact authored call bytes."""
    z=obj['symbols'];game,confirm,load=(z[n]for n in('GameLoad','Confirm','LoadIfNeeded'))
    assert confirm==game+3 and load==0xa3e5
    call_row=next(r for r in obj['instructions']if r['pc']==game)
    confirm_row=next(r for r in obj['instructions']if r['pc']==confirm)
    segment=call_row['segment'];assert segment in('HOOK','GAME')
    assert call_row==dict(pc=game,op='JSR',mode='abs',operand=load,segment=segment)
    assert confirm_row==dict(pc=confirm,op='PLA',mode='imp',operand=None,segment=segment)
    # AEC2 still names its whole allocated A2EC hook HOOK; the reviewed
    # compaction splits that same source envelope into GAME and other leaves.
    base=layout[segment][0]if segment in layout else 0xa2ec
    assert base==min(r['pc']for r in obj['instructions']if r['segment']==segment)
    emitted=obj['images'][segment]
    offset=16+14*8192+(game&8191);call=image[offset:offset+3]
    assert call==emitted[game-base:game-base+3]==b'\x20'+load.to_bytes(2,'little')
    offset=16+14*8192+(confirm&8191);suffix=image[offset:offset+21]
    assert suffix==emitted[confirm-base:confirm-base+21]
    assert suffix.hex()=='68aa688d6a01a9588d6c01a9be8d6d01a9944c5a01'
    return dict(physical_PRG=14,raw_A_tag=0x8e,source_segment=segment,GameLoad=game,Confirm=confirm,LoadIfNeeded=load,
        emitted_call_hex=call.hex(),Confirm_continuation21_hex=suffix.hex(),
        derivation='The existing GAME caller compacted by one byte before GameLoad. Exact JSR20E5A3 returns to its own Confirm=GameLoad+3 (PLA); public LoadIfNeeded remainsA3E5. Following21 bytes are identical. No arbitrary PC or completed Main PC is projected.')


def compare_load(left,right,left_contract,right_contract,label):
    for row,contract in((left,left_contract),(right,right_contract)):
        actual=row['public']['regs']
        assert row['point']==(contract['raw_A_tag'],contract['Confirm'])
        assert actual[5]==contract['Confirm']==contract['GameLoad']+3
    assert left['public']['regs'][4]==right['public']['regs'][4]
    # Compare every raw field, including A/X/Y/P/SP. Only the source-bound
    # internal JSR return PC has a typed role in this comparison representation.
    a=dict(left['public']);b=dict(right['public'])
    a['regs']=a['regs'][:5]+['own_GameLoad_JSR_Confirm']
    b['regs']=b['regs'][:5]+['own_GameLoad_JSR_Confirm']
    compare(a,b,label)


def run(args):
    started=time.monotonic();assert H(Path(O.__file__).read_bytes())==FROZEN_SHA
    raw,image,p,binding=O.reviewed_inputs(args);target,name=(10,'JAY MCCRAY')if args.stage=='start10'else(11,'STEVE HERMANN')
    path=args.output/'receipt.json';initial=json.loads(path.read_bytes());key=KEY+'_'+args.stage
    frozen={k:H(J(v))for k,v in initial.items()if k!=key};previous=initial.get(key,{})
    histories=previous.get('histories',[])
    if previous.get('failure'):histories=histories+[dict(source_SHA256=previous['source_SHA256'],failure=previous['failure'],
        first_counterexample=previous.get('first_counterexample'),seconds=previous.get('seconds'),
        failed_observer_source_checkpoint=previous.get('failed_observer_source_checkpoint'))]
    positive_keys=[O.PUBLIC_KEY+'_'+s for s in('start10','start11')]
    q=dict(binding,source_only=True,source_qualified=False,native_qualified=False,passed=False,Mesen=False,ROM_files=0,installed=False,
        stage=args.stage,source_SHA256=H(Path(__file__).read_bytes()),frozen_observer_SHA256=FROZEN_SHA,histories=histories,
        prior_positive_keys={k:H(J(initial[k]))for k in positive_keys},controls={},
        scope='Semantic continuation only: periodic model covers admitted Load, then observer hands off to existing inactive source scheduler. Original pending Main CPU/stack completes; first genuine pad0 release follows. No native game-state/clock/input repair.',
        pending='Broader phase/fault/native/hardware timing and playback qualification remain; no production promotion.')
    model_files={str(Path(O.__file__).resolve())}
    F=importlib.import_module('qualify_music_shared_fetch_context_1221');prior=F.Frames.Q.ISR.Prior
    for cls in prior.CPU.__mro__:
        if cls is object:continue
        try:f=Path(inspect.getfile(cls)).resolve()
        except TypeError:continue
        if f.is_file():model_files.add(str(f))
    model_files.add(str(ROOT/'tools/audit/arthur_cache_host_controls_v1.py'))
    before={f:H(Path(f).read_bytes())for f in sorted(model_files)};q['model_files_before']=before
    def save():
        current=json.loads(path.read_bytes());assert {k:H(J(v))for k,v in current.items()if k!=key}==frozen
        current[key]=q;temp=path.with_suffix('.tmp');temp.write_text(json.dumps(current,separators=(',',':'))+'\n');temp.replace(path)
    try:
        C=importlib.import_module(O.CANDIDATE_MODULE);aw=C.A.compose(raw,p['parent'])
        contracts=dict(AEC2=return_relation(raw,p['parent']['before'],p['parent']['layout']),
            Awindow=return_relation(aw,p['parent']['after'],p['parent']['layout']),
            candidate=return_relation(image,p['obj'],p['layout']))
        assert contracts['AEC2']['Confirm']==contracts['candidate']['Confirm']+1
        assert contracts['Awindow']==contracts['candidate']
        q['typed_internal_return_PC_contracts']=contracts
        original=actual(raw,p['parent']['before'],name,target,old=True);q['controls']['AEC2']=summary(original);save()
        blocking=actual(aw,p['parent']['after'],name,target,reference=original.cadence_source_trace)
        q['controls']['Awindow']=summary(blocking);save()
        candidate=actual(image,p['obj'],name,target,reference=original.cadence_source_trace,periodic=True)
        q['candidate']=summary(candidate);save()
        for label,control in(('AEC2',original),('Awindow',blocking)):
            compare_load(control.continuation_load_record,candidate.continuation_load_record,
                contracts[label],contracts['candidate'],label+'_typed_Load_return')
            assert len(control.cadence_source_trace)==len(candidate.cadence_source_trace)
            for a,b in zip(control.continuation_checkpoints,candidate.continuation_checkpoints):
                compare(a['public'],b['public'],label+'_'+a['stage']+'_public_state')
            compare(dict(IO=control.continuation_IO,reads=control.continuation_reads),
                dict(IO=candidate.continuation_IO,reads=candidate.continuation_reads),label+'_ordered_continuation_IO_reads')
        q.update(semantic_continuation_passed=True,complete_original_Main_and_first_release_exact_against_both_controls=True)
    except BaseException as error:
        q.update(failure=repr(error),traceback=traceback.format_exc()[-8000:])
        if isinstance(error,O.FirstCounterexample):q['first_counterexample']=dict(kind=error.kind,detail=error.detail)
        q['model_files_after']={f:H(Path(f).read_bytes())for f in sorted(model_files)};assert q['model_files_after']==before
        q['seconds']=round(time.monotonic()-started,3);save();raise
    q['model_files_after']={f:H(Path(f).read_bytes())for f in sorted(model_files)};assert q['model_files_after']==before
    q['seconds']=round(time.monotonic()-started,3);save()
    print('C108_CALLER_CONTINUATION',args.stage,q['semantic_continuation_passed'],q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',required=True,choices=('start10','start11'))
    a.add_argument('--root-reviewed-sha',default='UNREVIEWED');a.add_argument('--fallback-receipt',type=Path,default=ROOT/'docs/qa/music-c108-nonadmitted-1225.json')
    a.add_argument('--fallback-key');a.add_argument('--reader-closure',type=Path,default=ROOT/'docs/qa/music-c108-readers-1225.json')
    a.add_argument('--reader-closure-key');a.add_argument('--reader-closure-sha',default=O.CLOSURE_SHA);run(a.parse_args())
