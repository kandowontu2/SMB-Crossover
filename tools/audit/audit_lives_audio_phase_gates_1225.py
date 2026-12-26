"""Current lives-exit audio predicates, observed without scheduling changes.

Only existing source controller routes execute. No candidate, extra audio tick,
emulator, ROM output, allocation or complete host composer is involved.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import profile_lives_exit_calls_1225 as Exit

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_lives_audio_phase_gates_1225'
T=Exit.T
H=lambda b:sha256(b).hexdigest()
FIELDS=('OperMode','OperMode_Task','ScreenRoutineTask','ScreenTimer','SelectedCharacter',
    'GamePauseStatus','AreaMusicQueue','EventMusicQueue','Sprite0HitDetectFlag',
    'XgAudioCharacter','RgAudioCharacter','RgAudioSong','RgAudioRequest',
    'RgAudioSilenced','XgAudioStatus','XgAudioEvent','PlayerEntranceCtrl',
    'AltEntranceControl','AreaType','CloudTypeOverride')
EXTRA=dict(JMode=0x7380,JExpectedTag=0x731d,JParam=0x731f)
POINTS={(126,0x915b):'ExpandedAudioUpdate',(38,0xdfe8):'VgAudioDispatch',
    (102,0xbe60):'FamilyRelay',(102,0xbbb8):'ScroogePre',(102,0xb890):'JPre',
    (102,0xbe42):'ValidMode',(102,0xb8a9):'OwnerTagBranch',(102,0xb8b1):'OwnerCharacterBranch',
    (102,0xb95c):'SilenceCue',(102,0xb96b):'AreaCue',(102,0xb982):'EventCue',
    (102,0xb99c):'OwnerInitialization',(102,0xb9ad):'Pause',
    (102,0xb9d9):'Silenced',(102,0xb9ec):'Request',(102,0xb9fd):'InitModeSuppressesTick',
    (102,0xba2c):'JInitTrack',(102,0xbad8):'JInitDone',(102,0xba0c):'JQueues',
    (102,0xbd60):'JStatus',(43,0xf6ce):'ScroogeBridge',(43,0xf6b5):'ParodiusBridge',
    (109,0xfd80):'KirbyBridge',(110,0xfd80):'KirbyBridge',
    (126,0x8d8b):'GetAreaMusic',(126,0x8791):'QueueThenAdvanceMode',
    (3,0xb62c):'Task11Palette',(3,0xb63b):'Task12DrawTitle',(3,0xb64a):'Task12QueueTail'}


def observe(raw,name):
    ordinary=T.B.main_step;normal=T.B.Profile.normal_nmi
    route=0;wanted=False;mode='';events=[];rows=[];addresses={};tracked={};last=None;returns=[];stages=0
    class Finished(Exception):pass
    def snap(m):
        return {k:m[a]for k,a in addresses.items()}
    def point(c):
        return ((c.memory.rawtags[(c.pc-0x8000)//8192]&127)if c.pc>=0x8000 else-1,c.pc)
    def walk(c,stop):
        nonlocal last
        for _ in range(2500000):
            if(c.pc,c.sp)==stop:
                if mode=='Main':c.memory.joint_last_Main=Exit.Trace.T.regs(c)
                return
            bank,pc=point(c);label=POINTS.get((bank,pc));before=c.memory[0x101]
            if label:
                events.append(dict(kind='head',phase=mode,bank=bank,PC=f'{pc:04X}',label=label,
                    A=c.a,X=c.x,Y=c.y,P=c.p,SP=c.sp,state=snap(c.memory)))
                assert len(events)<250
                if label=='GetAreaMusic':
                    sp=c.sp;ret=c.memory[0x101+sp]+256*c.memory[0x102+sp]+1
                    returns.append((ret,sp+2))
            if returns and(c.pc,c.sp)==returns[-1]:
                events.append(dict(kind='GetAreaMusic_return',phase=mode,bank=bank,PC=f'{pc:04X}',
                    A=c.a,X=c.x,Y=c.y,P=c.p,SP=c.sp,state=snap(c.memory)))
                returns.pop()
            assert c.memory[c.pc],hex(c.pc)
            c.step()
            after=c.memory[0x101]
            if before!=after:
                events.append(dict(kind='AreaMusicQueue_change',phase=mode,bank=bank,PC=f'{pc:04X}',
                    before=before,after=after))
        raise AssertionError(('instruction bound',name,mode,c.pc))
    class Foreground:
        def run(self,c,stop):return walk(c,stop)
    def nmi(m):
        nonlocal mode
        if not wanted:return normal(m)
        mode='NMI';before=snap(m)
        # Literal established fixture scheduler setup, explicitly not native phase.
        T.N.put(m,NmiDisable=0);c=T.N.NesMPU(memory=m,pc=0x5b00);c.sp,c.p=224,0x31
        smc=T.peek(m,0x15a,0x17b);c.nmi();walk(c,(0x5b00,224));assert T.peek(m,0x15a,0x17b)==smc
        tracked['NMI']=dict(before=before,after=snap(m),cycles=c.processorCycles)
        mode='Main';return c.processorCycles
    def step(m,pad,unused=None):
        nonlocal route,wanted,events,tracked,mode,addresses,stages
        route+=1
        if not addresses:addresses={**{k:T.W.address(m.bundle,k)for k in FIELDS},**EXTRA}
        before=snap(m);wanted=before['OperMode']==1 and(before['OperMode_Task']>=2 or
            before['OperMode_Task']==1 and before['ScreenRoutineTask']>=10)
        if not wanted:return ordinary(m,pad,unused)
        events=[];tracked={};mode='NMI'
        main,nmicost=ordinary(m,pad,Foreground());after=snap(m)
        assert tracked['NMI']['cycles']==nmicost
        rows.append(dict(route_Main=route,before=before,after=after,Main_cycles=main,
            NMI=tracked['NMI'],events=events))
        if before['OperMode_Task']==3:
            stages+=1
            if stages==2:raise Finished
        return main,nmicost
    with T.context(),patch.object(T.B,'main_step',step),patch.object(T.B.Profile,'normal_nmi',nmi):
        try:T.Q.P.start(raw,name)
        except Finished:pass
    prior=json.loads((ROOT/'build/split-isr-1215/receipt.json').read_bytes())[Exit.KEY]['observations'][name]
    first=[r for r in rows if r['before']['OperMode_Task']==3]
    assert [r['Main_cycles']for r in first]==prior['first_four_gameplay_source_Main'][:2]
    assert [r['NMI']['cycles']for r in first]==prior['first_four_source_NMI'][:2]
    return dict(passed=True,name=name,addresses=addresses,rows=rows,
        matched_existing_first_two_Main_and_NMI=True,
        scope='Unmodified source route; logical normal-NMI scheduler writes NmiDisable0. No physical phase, DMA/DMC stall or native cadence qualification.')


def history():
    p=ROOT/'build/global-lag-1214/dispatch.json';ledger=json.loads(p.read_bytes());rows={}
    a='45b6e440c7994d07471f546851ce4818fefcea2efeb2deb8ba475404fa951ad5'
    b='39dccdd2ea59f0f778763c632143f6584fe8a7d695c83890f673ba0ecc0e1af5'
    for name in ('SCROOGE MCDUCK','KIRBY','OCTOPUS','FF FIGHTER','HULK HOGAN','MARIO'):
        pair=[]
        for image in(a,b):
            r=ledger['lives_native_foot'][image][name];qm=r['receipt']['qm']
            pair.append(dict(image_SHA256=image,original_record_SHA256=H(json.dumps(r,separators=(',',':')).encode()),
                first_stage_frame=qm['first_stage_frame'],stage_Main_costs=qm['stage_Main_costs'],
                stage_phase=qm['controller_frame_phases']['stage'],image_SHA256s=[x['SHA256']for x in r['images']]))
        assert pair[0]['image_SHA256s']==pair[1]['image_SHA256s']
        rows[name]=pair
    note=json.loads((ROOT/'docs/qa/continuation-current.json').read_bytes())['current_revision_1215']['card_exit_trials']
    return dict(path=str(p.relative_to(ROOT)),rows=rows,continuation_note=note,
        scope='Retained historical native records only. They establish unchanged misses, not unchanged audio init/tick placement; no candidate audio-entry trace is present in the retained stage-bank profile namespace.')


def report(raw,q):
    import study_card_music_lead_1215 as Lead
    assert raw[Lead.AT:Lead.AT+len(Lead.OLD)]==Lead.OLD
    assert Lead.NEW[14:16]==bytes.fromhex('f025')and Lead.NEW[16:19]==bytes.fromhex('ad7107')
    assert Lead.NEW[30:33]==bytes.fromhex('4c9487')
    expected=(
        (102,0xbe42,'ad7107f003c904603860','Mode admits1..3; neither screen task nor game task is read'),
        (102,0xb890,'a9008d8073201eb88d1d732042be90034c1ebaad376fcd1d73d01ead7d72cd0260d016','Reset per-NMI mode, classify expected owner, check mode/tag/character'),
        (102,0xbbb8,'addf73f0034c90b8ad7107c901d016ad0201d011ad0101300cd007ad376fc90cf00d4c90b8ad376fc9f7d0034ca5be4c18bf','Scrooge native admission depends on variant, mode1, no event, non-silence area cue or retained owner'),
        (102,0xb99c,'ad376fcd1d73f009202cbaad1d738d376fad77072901f013ade572290f8de5728d2073a9018d3c6f4c0cbaad3c6ff00dad2073290f8de572a9008d3c6fad7f72f00ea9008de5728d20738d15404c0cbaad8072f00c202cbaad1d738d376f4c0cbaad8073c9fff008ad207309808d2073a9008d01018d02018d05018d04018d030160a9008de5728d20738d15404c0cba','Owner mismatch/request initializes; pause/silence suppresses playback; fresh initFF suppresses same-NMI play; otherwise status80 arms late tick'),
        (102,0xbad8,'a9008d8072a9ff8d807360','InitDone clears request and stores modeFF'),
        (102,0xbd60,'08488a489848babd06019d03012002bd907aad20731047babd0701c974d03fbd0801c9a5d038ad2073297f8d2073a9008d1f73ad0260c90df010906b4cc3bfa9058d807320e9fd4cb2bda9018d80732080fd','Late status hook requires current owner, status80 and exactA574 return ancestry; consumes80 before actual player bridge'),
        (126,0x8782,'ad1d074e79074a2e7907ee2507d003208b8dee730760','SecondarySetup skips queue after Sprite0 flag becomes nonzero; shared tail queues then advances mode'),
        (126,0x915b,'ad450148a9a68da17da9a68d165120e8dfad0260c909d00da9a28da17da9a28d165120f6cb688d155120bde760','ExpandedAudioUpdate mapsC38/dispatches/restores mapping with no lives phase predicate'),
        (3,0xb62c,'ad3607c901d005a90b8d74074c61b6ad7107d00aa9134c35b6a9fa2026b84c918760','CurrentTask11 palette increments screen task; Task12 gameplay tail jumps8791 to real area request'))
    spans=[]
    for bank,pc,text,meaning in expected:
        code=bytes.fromhex(text);at=16+bank*8192+(pc&8191);assert raw[at:at+len(code)]==code
        spans.append(dict(physical_PRG=bank,PC=f'{pc:04X}',end=f'{pc+len(code):04X}',
            bytes=len(code),SHA256=H(code),hex=text,meaning=meaning))
    sources=('src/reset.s','src/music_drivers/audio.s','src/expanded_audio.s','src/gradius_audio.s',
        'src/guest_audio.s','src/bill_native_rare.s','src/screen_render.s',
        'tools/audit/compose_kirby_smb3_host_1211.py','tools/audit/compose_scrooge_host_1212.py',
        'tools/audit/component_sunny_joint_host_1212.py','tools/audit/study_card_music_lead_1215.py',
        'tools/audit/study_stage_tokens_1215.py','tools/audit/study_stage_refill_1215.py',
        'tools/audit/study_stage_queue_1215.py','tools/audit/study_lives_early_music_1215.py',
        'tools/audit/profile_lives_exit_calls_1225.py','tools/audit/profile_ff_empty_cpu_v2_1110.py',
        'tools/audit/profile_sonic_empty_cpu_1110.py')
    causal={}
    for name,v in q['observations'].items():
        rows=v['rows'];cue=[e for r in rows for e in r['events']if e['kind']=='AreaMusicQueue_change'and e['after']]
        assert len(cue)==1 and cue[0]['phase']=='Main'and cue[0]['PC']=='BFA1'
        setup=next(r for r in rows if r['before']['OperMode_Task']==2)
        first=next(r for r in rows if r['before']['OperMode_Task']==3)
        setupheads=[e for e in setup['events']if e['kind']=='head']
        assert sum(e['label']=='JInitTrack'for e in setupheads)==1
        bridge=[e for e in setupheads if e['label']in('KirbyBridge','ScroogeBridge','ParodiusBridge')]
        assert len(bridge)==1 and setup['NMI']['after']['JMode']==255 and setup['NMI']['after']['XgAudioStatus']==0
        plays=[e for e in first['events']if e.get('label')in('KirbyBridge','ScroogeBridge','ParodiusBridge')]
        assert len(plays)==1 and not any(e.get('label')=='JInitTrack'for e in first['events'])
        ret=[e for r in rows for e in r['events']if e['kind']=='GetAreaMusic_return'];assert len(ret)==1
        assert not ret[0]['P']&2
        causal[name]=dict(queue_writer=cue[0],queue_return_Z=False,queue_return_A=ret[0]['A'],queue_return_P=ret[0]['P'],
            setup_NMI_route=setup['route_Main'],init_mode=bridge[0]['state']['JMode'],
            first_play_NMI_route=first['route_Main'],play_mode=plays[0]['state']['JMode'],
            before_setup_owner={k:setup['before'][k]for k in('XgAudioCharacter','RgAudioCharacter','RgAudioSilenced','RgAudioSong')})
    return dict(exact_installed_code_spans=spans,causal_trace=causal,
        source_bindings={p:H((ROOT/p).read_bytes())for p in sources},
        history_resolution='The retained continuation saysTask11 produced unchanged misses. All6 inspected39dccdd2 cohort entries reach stage1 physical frame earlier with unchangedmisses/screens. The trial source assumes GetAreaMusic returnsZset and usesBEQ B661 after the call. The actualAEC2 API returnsA1/P30/Zclear for all3 observedactors: that BEQ would fall through into relocatedTask12, advance mode in the sameTask11 Main and remove the interveningTask12 Main. Queue/init/gameplay would all advance together, preserving init-phase2/firsttick-phase3. This precisely explains a current-API counterexample and is consistent with the retained results; historical return/entry flags were not traced and are not relabelled as newly observed.',
        trial_flag_counterexample=dict(source='tools/audit/study_card_music_lead_1215.py',
            assumed_comment='The normal music call returns Z set.',call_PC='B637',branch_PC='B63A',
            branch_bytes='f025',taken_target='B661',actual_observed_return=dict(A=1,P=48,Z=False),
            false_branch_next='B63C relocatedTask12',gameplay_tail='B64A JMP8794 -> INC0773',
            consequence='Task11 queues AND advances mode; no interveningTask12-NMI slot is created. The unchanged-miss result does not disprove an earlier cue which actually retains that slot.'),
        opportunity='There is no phasegate preventing an earlier realcue. A Task11 cue with an explicitly proved continuation to IncSubtask, retaining the separateTask12 Main, would predict init inNMI164 and firstplay inNMI165 before SecondarySetup in this source cadence. The old trial fails that continuation predicate on actualcurrentreturns. This is a static scheduling consequence only; no changed schedule or replacementbranch was executed.',
        why_plain_preinit_fails='Kirby/Octopus are already owned but silenced during the lastcardtasks; Scrooge is still on its legacyowner. There is no phasepredicate to relax. Callinginit alone leaves later areaqueue request able to reinitialize, and retaining the oldTask12 cue after an earlycue would reinitialize again. The normalcue must have exactlyone owner/store.',
        timing_limit='Moving the realcue also advances the firstsongtick relative to gameplay unless another existing phase replaces it. The nativeplayers emit APU/DMC writes through their actual bridges; earlysilent precomputation plus delayed identicalpublication is not an established contract. Under the requirement to preserve originalsong/write timing, no safe scheduling change is established.',
        decision='Opportunity to move work exists at the cueproducer, but reject a safe/no-timing-change claim. Original cue timing, title/returnflags, warm/death/alternatecue ancestry, audio/APU/DMC chronology, IRQ/NMI mapper restoration and actualinputphase remain qualification gaps. No candidate, extra tick, borrowed storage or ROM change.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--report-only',action='store_true');p.add_argument('names',nargs='*');a=p.parse_args()
    names=a.names or['KIRBY','SCROOGE MCDUCK','OCTOPUS'];assert set(names)<=set(('KIRBY','SCROOGE MCDUCK','OCTOPUS'))
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==Exit.PIN
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());prior=outer[Exit.KEY]
    q=outer.get(KEY)or dict(passed=False,input_SHA256=Exit.PIN,source_SHA256=H(Path(__file__).read_bytes()),
        prior_profile_key=Exit.KEY,prior_profile_key_SHA256=H(json.dumps(prior,separators=(',',':')).encode()),
        observations={},historical=history(),source_only=True,ROM_modified=False,ROM_files=0,new_allocation=False,Mesen=False)
    if a.report_only:
        assert q['passed']and q['prior_profile_key_SHA256']==H(json.dumps(prior,separators=(',',':')).encode())
        q.setdefault('observer_source_SHA256',q['source_SHA256']);q['source_SHA256']=H(Path(__file__).read_bytes())
        q['report']=report(raw,q)
        with patch.object(Exit,'KEY',KEY):Exit.save(path,q)
        assert H(rom.read_bytes())==Exit.PIN
        print('PHASE_GATES_REPORT_COMPLETE',flush=True);return
    assert q['source_SHA256']==H(Path(__file__).read_bytes())
    with patch.object(Exit,'KEY',KEY):
        Exit.save(path,q)
        for name in names:
            if name not in q['observations']:
                # observe() must read the frozen six-actor namespace, not ours.
                with patch.object(Exit,'KEY','AEC2_lives_exit_source_calls_1225'):result=observe(raw,name)
                q['observations'][name]=result;Exit.save(path,q)
                print('PHASE_GATES',name,[(r['route_Main'],r['before']['OperMode_Task'],r['before']['ScreenRoutineTask'],r['NMI']['cycles'])for r in result['rows']],flush=True)
        q['passed']=set(q['observations'])==set(('KIRBY','SCROOGE MCDUCK','OCTOPUS'))
        assert H(rom.read_bytes())==Exit.PIN;Exit.save(path,q)
    print('PHASE_GATES_COMPLETE',q['passed'],flush=True)


if __name__=='__main__':main()
