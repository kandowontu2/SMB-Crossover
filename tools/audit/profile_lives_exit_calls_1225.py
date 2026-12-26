"""Six current-AEC2 late-lives/first-four-Main source call profiles.

No ROM changes, native execution or generated fixture trees.  The established
controller route's four final warmups are recorded rather than discarded.
Historical native timings keep their original image hashes and scope.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,inspect,json,time
import study_shared_main_calls_1203 as Trace

ROOT=Path(__file__).resolve().parents[2]
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
KEY='AEC2_lives_exit_source_calls_1225'
NAMES=('MARIO','FF FIGHTER','HULK HOGAN','SCROOGE MCDUCK','KIRBY','OCTOPUS')
H=lambda b:sha256(b).hexdigest()
T=Trace.T


def save(path,value):
    old=path.read_bytes();text=old.decode();decoder=json.JSONDecoder();at=text.index('{')+1;found=False
    while True:
        while text[at].isspace():at+=1
        if text[at]=='}':break
        key,end=decoder.raw_decode(text,at);at=end
        while text[at].isspace():at+=1
        assert text[at]==':';at+=1
        while text[at].isspace():at+=1
        _,end=decoder.raw_decode(text,at)
        if key==KEY:text=text[:at]+json.dumps(value,separators=(',',':'))+text[end:];found=True;break
        at=end
        while text[at].isspace():at+=1
        if text[at]==',':at+=1
        else:assert text[at]=='}'
    if not found:
        end=text.rfind('}');text=text[:end]+(','if json.loads(old)else'')+json.dumps(KEY)+':'+json.dumps(value,separators=(',',':'))+text[end:]
    original=json.loads(old);new=json.loads(text)
    assert {k:v for k,v in original.items()if k!=KEY}=={k:v for k,v in new.items()if k!=KEY}
    temp=path.with_name('receipt.exit.tmp');temp.write_text(text)
    assert path.read_bytes()==old;temp.replace(path)


def state(m):
    fields=('OperMode','OperMode_Task','ScreenRoutineTask','ScreenTimer','GameEngineSubroutine',
        'Player_Y_Position','FrameCounter','SelectedCharacter')
    return {name:T.N.get(m,name)for name in fields}


def symbol_map(bundle):
    result={}
    for name,sym in bundle['syms'].items():
        if 'seg'not in sym or 'val'not in sym:continue
        seg=bundle['segs'][sym['seg']]
        if 'ooffs'not in seg:continue
        pc=int(sym['val'],0);file=int(seg['ooffs'],0)+pc-int(seg['start'],0)
        if 16<=file<1048592 and pc>=0x8000:
            result.setdefault(((file-16)//8192,pc),[]).append(name)
    return result


def profile_actor(raw,name):
    rows=[];mains=0;symbols={};started=time.monotonic()
    class FourStageReturns(Exception):pass
    original=T.B.main_step
    def step(m,pad,discarded_trace=None):
        nonlocal mains,symbols
        before=state(m);mains+=1
        if not symbols:symbols=symbol_map(m.bundle)
        collect=before['OperMode']==1 and (before['OperMode_Task']in(2,3)or
            before['OperMode_Task']==1 and before['ScreenRoutineTask']>=7 and before['ScreenTimer']<=1)
        if not collect:return original(m,pad,discarded_trace)
        trace=Trace.Calls();main,nmi=original(m,pad,trace)
        assert sum(trace.banks.values())==main-trace.begin
        completed=Trace.summary(trace.closed,22);elided=Trace.summary(trace.elided,6)
        exclusive=[]
        for (tag,pc),value in sorted(trace.closed.items(),key=lambda p:p[1]['exclusive'],reverse=True)[:12]:
            exclusive.append(dict(tag=tag,PC=f'{pc:04X}',**value,
                symbols=symbols.get((tag&127,pc),[])[:3]if tag>=128 else[]))
        for item in completed+elided:
            item['symbols']=symbols.get((item['tag']&127,int(item['PC'],16)),[])[:3]if item['tag']>=128 else[]
        rows.append(dict(route_Main=mains,before=before,after=state(m),Main_cycles=main,
            NMI_cycles=nmi,minimum_SP=trace.minimum,
            instruction_cycles_by_tag=dict(trace.banks),
            top32B_regions=[dict(tag=t,PC=f'{pc:04X}',cycles=n)for(t,pc),n in trace.regions.most_common(12)],
            completed_JSR_targets=completed,elided_JSR_scopes=elided,
            top_exclusive_JSR_targets=exclusive,
            FarCall_count=sum(trace.far.values()),
            FarCall_targets=[dict(tag=t,PC=f'{pc:04X}',calls=n)for(t,pc),n in trace.far.most_common(12)],
            FF_descriptor_arguments=trace.descriptors,
            exact_current_code_bindings=[dict(tag=item['tag'],PC=item['PC'],first32_SHA256=H(raw[
                16+(item['tag']&127)*8192+(int(item['PC'],16)&8191):
                16+(item['tag']&127)*8192+(int(item['PC'],16)&8191)+32]))
                for item in completed if item['tag']>=128]))
        print('EXIT_SOURCE_MAIN',name,mains,before['OperMode_Task'],before['ScreenRoutineTask'],main,nmi,flush=True)
        if sum(r['before']['OperMode_Task']==3 for r in rows)==4:raise FourStageReturns(m)
        return main,nmi
    with T.context(),patch.object(T.Q.P.B,'main_step',step):
        try:m=T.Q.P.start(raw,name)
        except FourStageReturns as done:m=done.args[0]
    first=[row for row in rows if row['before']['OperMode_Task']==3]
    assert len(first)==4,(name,len(first))
    late=[row for row in rows if row['before']['OperMode_Task']==1]
    rows=late[-2:]+[row for row in rows if row['before']['OperMode_Task']in(2,3)]
    return dict(passed=True,name=name,source_SHA256=H(Path(__file__).read_bytes()),seconds=round(time.monotonic()-started,3),route_Main_count=mains,
        rows=rows,first_four_gameplay_source_Main=[r['Main_cycles']for r in first],
        first_four_source_NMI=[r['NMI_cycles']for r in first],terminal=state(m),
        setup_scope='Established source controller route; logical normal-NMI scheduler sets NmiDisable0 before each Main. No native/hardware-phase or missed-input count inferred.')


def historical(names):
    path=ROOT/'build/global-lag-1214/dispatch.json';ledger=json.loads(path.read_bytes())
    image='45b6e440c7994d07471f546851ce4818fefcea2efeb2deb8ba475404fa951ad5';result={}
    for name in names:
        actor={}
        for key in ('stage_bank_calls_1215','card_dispatch_cycles_1215','Roster_lives_exit_CPU_profile_1215'):
            row=ledger.get(key,{}).get(image,{}).get(name)
            if row is None:continue
            actor[key]=dict(original_record_SHA256=H(json.dumps(row,sort_keys=True,separators=(',',':')).encode()))
            for field in ('costs','stage_Main_costs','controller_frame_phases','edges','counts'):
                if field in row:actor[key][field]=row[field]
        if actor:result[name]=actor
    return dict(path=str(path.relative_to(ROOT)),original_image_SHA256=image,rows=result,
        scope='Retained historical native observations only. Interrupt/DMA-inclusive clocks differ from fresh source calls; no AEC2 native relabelling.')


def profile_exit_nmi(raw,name):
    """Targeted follow-up for the newly observed setup/first-stage NMI spike."""
    ordinary=T.B.main_step;original_nmi=T.B.Profile.normal_nmi
    symbols={};route=0;stages=0;wanted=False;observed=[];transitions=[];costs=[];nmis=[];last=None
    current_nmi=None
    class Finished(Exception):pass
    class NMICalls(Trace.Calls):
        def run(self,c,stop):
            # Calls.run publishes debug metadata intended for foreground Main;
            # keep that non-emulated annotation unchanged during an NMI trace.
            had=hasattr(c.memory,'joint_last_Main');old=getattr(c.memory,'joint_last_Main',None)
            try:return super().run(c,stop)
            finally:
                if had:c.memory.joint_last_Main=old
                elif hasattr(c.memory,'joint_last_Main'):del c.memory.joint_last_Main
    def nmi(m):
        nonlocal current_nmi
        if not wanted:return original_nmi(m)
        # Exact established helper setup and CPU tuple; only its instruction
        # loop gets a call-cost observer. This is not hardware scheduling.
        T.N.put(m,NmiDisable=0)
        c=T.N.NesMPU(memory=m,pc=0x5b00);c.sp,c.p=224,0x31
        smc=T.peek(m,0x15a,0x17b);c.nmi();trace=NMICalls();trace.run(c,(0x5b00,224))
        assert T.peek(m,0x15a,0x17b)==smc
        completed=Trace.summary(trace.closed,18)
        for item in completed:item['symbols']=symbols.get((item['tag']&127,int(item['PC'],16)),[])[:3]if item['tag']>=128 else[]
        exclusive=[]
        for(tag,pc),value in sorted(trace.closed.items(),key=lambda p:p[1]['exclusive'],reverse=True)[:10]:
            exclusive.append(dict(tag=tag,PC=f'{pc:04X}',**value,symbols=symbols.get((tag&127,pc),[])[:3]if tag>=128 else[]))
        current_nmi=dict(cycles=c.processorCycles,completed_JSR_targets=completed,top_exclusive_JSR_targets=exclusive,
            top32B_regions=[dict(tag=t,PC=f'{pc:04X}',cycles=n)for(t,pc),n in trace.regions.most_common(10)])
        return c.processorCycles
    def step(m,pad,trace=None):
        nonlocal route,stages,wanted,symbols,current_nmi,last
        route+=1;before=state(m)
        if not symbols:symbols=symbol_map(m.bundle)
        wanted=before['OperMode']==1 and (before['OperMode_Task']in(2,3)or
            before['OperMode_Task']==1 and before['ScreenRoutineTask']>=8)
        current_nmi=None;main,nmi_cost=ordinary(m,pad,trace);after=state(m)
        phase=before['OperMode_Task'],before['ScreenRoutineTask']
        if phase!=last:
            transitions.append(dict(route_Main=route,before=before,after=after,Main_cycles=main,NMI_cycles=nmi_cost));last=phase
        if current_nmi:observed.append(dict(route_Main=route,before=before,after=after,Main_cycles=main,NMI=current_nmi))
        if before['OperMode_Task']==3:
            stages+=1;costs.append(main);nmis.append(nmi_cost)
            if stages==4:raise Finished
        return main,nmi_cost
    with T.context(),patch.object(T.Q.P.B,'main_step',step),patch.object(T.B.Profile,'normal_nmi',nmi):
        try:T.Q.P.start(raw,name)
        except Finished:pass
    assert stages==4
    return dict(passed=True,name=name,source_SHA256=H(Path(__file__).read_bytes()),
        phase_transitions=transitions,observed_NMIs=observed,
        first_four_gameplay_source_Main=costs,first_four_source_NMI=nmis,
        scope='Same established logical source NMI, with its existing NmiDisable0 scheduler write. Entry7 cycles included, DMA stalls/physical phase not modeled. Debug metadata restored, no emulated game state repair.')


def findings(raw,q):
    """Compact interpretation of retained observations; never reruns a fixture."""
    actors={}
    for name,v in q['observations'].items():
        stage=[r for r in v['rows']if r['before']['OperMode_Task']==3]
        setup=[r for r in v['rows']if r['before']['OperMode_Task']==2]
        smc=next(x for x in stage[2]['completed_JSR_targets']if x['PC']=='015A')
        actors[name]=dict(Main=v['first_four_gameplay_source_Main'],
            preceding_logical_NMI=v['first_four_source_NMI'],
            setup_Main=setup[0]['Main_cycles'],setup_NMI=setup[0]['NMI_cycles'],
            third_Main_SMC_calls=smc['calls'],third_Main_SMC_exclusive=smc['exclusive'])
    audio={}
    for name,v in q.get('targeted_NMI_followup',{}).items():
        first=next(r for r in v['observed_NMIs']if r['before']['OperMode_Task']==3)
        audio[name]=dict(first_NMI=first['NMI']['cycles'],
            largest_exclusive_calls=first['NMI']['top_exclusive_JSR_targets'][:4],
            matched_Main_and_NMI=v['matched_existing_Main_and_NMI_cycle_arrays'])
    sites=((102,0xba2c),(49,0xc717),(108,0xc332),(108,0xc6eb),(42,0xd4fd),(77,0xb194))
    code=[]
    for bank,pc in sites:
        at=16+bank*8192+(pc&8191)
        code.append(dict(physical_PRG=bank,PC=f'{pc:04X}',first32_SHA256=H(raw[at:at+32])))
    return dict(actors=actors,targeted_audio=audio,exact_input_code_bindings=code,
        common_work='Late lives to stage setup enters ExpandedAudioUpdate/VgAudioDispatch. The first gameplay NMI then runs the first sequencer tick; Scrooge/Kirby/Octopus have a large one-time tick beyond setup initialization. This establishes shared timing placement, not redundant or removable audio work.',
        sustained_work='FF Fighter and Hulk Hogan remain expensive in gameplay Main3/4. Their nested draw and game bridge chains dominate; one-time exit dispatch does not explain the sustained cost.',
        shared_transport='The shared015A FarCall body costs exactly53 exclusive cycles per completed call in each third Main (23..38 calls). Nested inclusive call sums overlap and must not be added. Removing all of this body is neither a proposed optimization nor a feasible saving claim.',
        bounded_unmeasured_candidate=dict(owner='Octopus cold PnEnsure',physical_PRG=77,PC='B194',
            observation='Third Main contains8304 exclusive PnEnsure cycles and2670 exclusive VvEnsure cycles; fourth Main no longer pays this initialization.',
            source='src/parodius_adapter.s:PnEnsure',
            idea='Fuse the existing indexed5C00/5E00 clear with the224-byte5F00 clear, retaining exactly the existing addresses and final state. Its source instruction sequence can be three bytes shorter in place.',
            status='Not assembled, patched, executed or accepted. No measured saving. The altered write order needs native/interrupt observer ownership and exact public-return proof; final-state equality alone would be insufficient.'),
        scope='Source instruction-cycle observations on exactAEC2 only. Logical NMI helper sets NmiDisable0, DMA/DMC stalls and physical NMI phase are not modeled. Retained native records remain bound to their historical45b6 image. No ROM changes, native run, allocation, candidate savings or production qualification.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--nmi',action='store_true');p.add_argument('names',nargs='*');a=p.parse_args()
    names=tuple('SCROOGE MCDUCK'if v=='SCROOGE'else v for v in a.names)or NAMES;assert set(names)<=set(NAMES)
    image_path=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=image_path.read_bytes();assert H(raw)==PIN
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.get(KEY)
    if q is None:
        q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,ROM_modified=False,new_allocation=False,
            input_SHA256=PIN,source_SHA256=H(Path(__file__).read_bytes()),
            profiler_SHA256=H(Path(Trace.__file__).read_bytes()),controller_route_SHA256=H(Path(T.Q.P.__file__).read_bytes()),
            observations={},historical_native=historical(NAMES),
            scope='Actual linked source calls through established controller/menu/lives fixtures and first4 gameplay Mains. Nested inclusive totals overlap; no wall-time, native cadence or savings claim.')
    else:
        assert q['input_SHA256']==PIN
        if not q['observations']and q['source_SHA256']!=H(Path(__file__).read_bytes()):
            q['observer_fix_history']=[dict(source_SHA256=q['source_SHA256'],
                issue='Established start() can execute gameplay Mains before its final4 warmups; stop at the actual fourth mode3 Main return instead.')]
            q['source_SHA256']=H(Path(__file__).read_bytes())
        if q['source_SHA256']!=H(Path(__file__).read_bytes()):
            prior=q['source_SHA256']
            for row in q['observations'].values():row.setdefault('source_SHA256',prior)
            q.setdefault('source_revision_history',[]).append(dict(source_SHA256=prior,
                scope='Preexisting actor observations retain their own source hashes without rerun; later revisions add canonical names, exclusive summaries, targeted NMI observations or a compact findings ledger.'))
            q['source_SHA256']=H(Path(__file__).read_bytes());q['historical_native']=historical(NAMES)
        assert q['source_SHA256']==H(Path(__file__).read_bytes())
    save(path,q)
    for name in names:
        if a.nmi:
            if name in q.setdefault('targeted_NMI_followup',{}):continue
            result=profile_exit_nmi(raw,name);prior=q['observations'][name]
            assert result['first_four_gameplay_source_Main']==prior['first_four_gameplay_source_Main']
            assert result['first_four_source_NMI']==prior['first_four_source_NMI']
            result['matched_existing_Main_and_NMI_cycle_arrays']=True;q['targeted_NMI_followup'][name]=result
            print('EXIT_NMI_FOLLOWUP',name,result['first_four_source_NMI'],flush=True)
        else:
            if name in q['observations']:continue
            q['observations'][name]=profile_actor(raw,name)
        save(path,q)
    assert H(image_path.read_bytes())==PIN
    q['passed']=set(q['observations'])==set(NAMES)
    if q['passed']:q['findings']=findings(raw,q)
    save(path,q)
    print('EXIT_SOURCE_COMPLETE',q['passed'],list(q['observations']),flush=True)


if __name__=='__main__':main()
