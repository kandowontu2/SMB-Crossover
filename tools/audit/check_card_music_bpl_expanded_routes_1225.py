"""Perpath Scrooge/Kirby/Octopus proof before shifted-audio comparisons.

Frozen Mario receipts, plan and first counterexamples are retained. Fixtures
stay in memory; no otheractor/title route, ROM output or native execution.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,traceback
import audit_card_music_dispatch_transport_1225 as Batch

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_card_music_BPL_expanded_routes_1225'
BATCH_SHA='10a5f0c8bff213447a650e810c72ec1f8fcb7a628f39a3c359d6fcc224bd1883'
H=lambda b:sha256(b).hexdigest()
T,Route,Y=Batch.T,Batch.Route,Batch.Y
CASES={'SCROOGE MCDUCK':dict(raw=12,tag=0xf7,etag=0xab,bridge=(43,0xf6ce),init=12,play=13),
    'KIRBY':dict(raw=13,tag=0xf2,etag=0xed,bridge=(109,0xfd80),init=0,play=1),
    'OCTOPUS':dict(raw=18,tag=0xf0,etag=0xab,bridge=(43,0xf6b5),init=8,play=9)}


class Runner(Batch.Runner):
    def __init__(self,m,label,name):
        super().__init__(m,label);self.name=name;self.spec=CASES[name];self.host=[]
    def step(self):
        bank,pc=Y.point(self.c)
        if(bank,pc)in((102,0xba2c),(102,0xbad8),self.spec['bridge'])or self.name=='KIRBY'and(bank,pc)==(110,0xfd80):
            self.host.append(dict(phase=self.phase,point=(bank,pc),
                kind='init'if(bank,pc)==(102,0xba2c)else'initdone'if(bank,pc)==(102,0xbad8)else'bridge',
                JMode=self.m[0x7380],JParam=self.m[0x731f],ExpectedTag=self.m[0x731d],
                owner=self.m[0x6f37],raw_owner=self.m[0x727d],request=self.m[0x7280],
                AreaMusicQueue=self.m[0x101],SelectedCharacter=self.m[0x6002]))
        super().step()


def case(raw,candidate,name):
    old,route,phases=Route.capture(raw,name);new,nroute,nphases=Route.capture(candidate,name)
    assert route==nroute and phases==nphases
    assert not any(Route.differences(Route.snapshot(old),Route.snapshot(new)).values())
    runners=[Runner(old,'baseline',name),Runner(new,'candidate',name)]
    get,put=T.AuditBus.__getitem__,T.AuditBus.__setitem__
    def read(m,i):
        value=get(m,i)
        for r in runners:
            r.cov.access(m,i,'read')
            if m is r.m and r.in_step:r.ptr.bus_read(i)
        return value
    def write(m,i,v):
        for r in runners:
            r.cov.access(m,i,'write');n=len(r.cov.maps);r.cov.mapping(m,i,v)
            if len(r.cov.maps)>n:r.cov.maps[-1]['instruction_head']=r.head
            if m is r.m:
                r.write(i,v)
                if r.in_step and r.head and r.head['kind']=='hardware-NMI':r.ptr.hardware_write(i)
        return put(m,i,v)
    pending=[];admission=None;reference=None;stop=None
    def admit():
        for r in runners:
            assert not r.cov.violations and r.ptr.dead and not r.ptr.consumer
            assert len(r.y_proofs)==2 and not r.p.active
            assert all(p['complete_overwrite']['after_point']==(126,0x8303)and not p['first_semantic_consumer']for p in r.y_proofs)
            q=[x for x in r.queue_events if x['value']]
            expected='Main-Task12'if r.label=='baseline'else'Main-Task11'
            assert len(q)==1 and q[0]['phase']==expected and q[0]['value']==1
            assert q[0]['writer']['physical_PRG']==8 and q[0]['writer']['PC']=='BFA1'
            inits=[x for x in r.host if x['kind']=='init'];assert len(inits)==1
            initphase='NMI-before-Setup'if r.label=='baseline'else'NMI-before-Task12'
            assert inits[0]['phase']==initphase and inits[0]['ExpectedTag']==r.spec['tag']
            assert inits[0]['raw_owner']==r.spec['raw']and inits[0]['SelectedCharacter']==r.spec['raw']
            bridges=[x for x in r.host if x['kind']=='bridge']
            initial=[x for x in bridges if x['JMode']==r.spec['init']];assert len(initial)==1 and initial[0]['phase']==initphase
            plays=[x for x in bridges if x['JMode']==r.spec['play']]
            if r.label=='baseline':assert not plays
            else:assert len(plays)==1 and plays[0]['phase']=='NMI-before-Setup'
            initrow=next(p[0 if r.label=='baseline'else 1]for p in pending if p[0]['phase']==initphase)
            native=initrow['snapshot']['native']
            assert native[0x6f37]==r.spec['tag']and native[0x727d]==r.spec['raw']
            assert native[0x7380]==255 and native[0x7280]==0 and native[0x7320]==0
            assert initrow['snapshot']['maps'][3]==r.spec['etag']
        return dict(passed=True,gate='Both actual paths prove Y/pointer retirement, expected one-cue/init ownership and no highWRAM access BEFORE state/audio comparisons.',
            Y_boundaries_per_image=2,typed_pointer_roles='OwnTask12target3B/3C; soleownedJMP09; overwrittenat8A14 from87A0=3887 with no residue.')
    try:
        with patch.object(T.AuditBus,'__getitem__',read),patch.object(T.AuditBus,'__setitem__',write):
            for task in('Task10','Task11','Task12'):
                pending.append([r.nmi(task)for r in runners]);pending.append([r.main(task)for r in runners])
                for r in runners:r.idle(task)
            pending.append([r.nmi('Setup')for r in runners])
            prefix=[]
            for r in runners:
                r.begin('Main-Setup-prefix');r.until(lambda:r.ptr.dead is not None);prefix.append(r.record(Y.regs(r.c)))
            pending.append(prefix);admission=admit()
            # Only after the equivalent path proofs, finish this same Setup
            # invocation and observe its genuine stage-task transition.
            pending.append([r.main('Setup')for r in runners])
            for r in runners:r.idle('Setup')
            # The untouched reference alone needs its next naturally scheduled
            # NMI to supply the shifted firsttick oracle. No Main is added.
            reference=runners[0].nmi('FirstTick-reference')
    except Batch.Prior.Stop as s:stop=s.args[0]
    except AssertionError as s:stop=dict(kind='Perpath admission/invariant failed',reason=str(s),source_traceback=traceback.format_exc(limit=3))
    rows=[];start=None;audio=None
    def packed_record(x):return{k:v for k,v in x.items()if k not in('snapshot','last_writer')}
    if stop is None:
        assert admission and admission['passed']
        for pair in pending:
            a,b=pair;d=Route.differences(a['snapshot'],b['snapshot']);native=[];unexpected=[]
            for item in d['native']:
                address=int(item['address'],16);owners=[x['last_writer'].get(address)for x in pair]
                expected=address in range(7,11)or address in(0x101,0x7ff4,0x7ff5,0x7ff6)or 0x17b<=address<=0x100+min(a['registers'][4],b['registers'][4])or any(x and x['owner']=='audio'for x in owners)
                native.append(dict(**item,last_writers=owners,typed_dispatch_relation=address in range(7,11)))
                if not expected:unexpected.append(native[-1])
            # Early native audio ownership can intentionally switch E before
            # the baseline acquisition. Admit only this exact typed relation.
            early_E=False;unexplained_other=dict(d['other'])
            if set(d['other'])<=set(('maps','banks'))and d['other']and a['phase']in('NMI-before-Task12','Main-Task12'):
                maps=[x['snapshot']['maps']for x in pair];banks=[x['snapshot']['banks']for x in pair]
                early_E=all(maps[0][i]==maps[1][i]and banks[0][i]==banks[1][i]for i in range(3))and maps[1][3]==CASES[name]['etag']and banks[1][3]==(CASES[name]['etag']&127)
                if early_E:unexplained_other={}
            rows.append(dict(phase=a['phase'],raw_native_deltas=native,WRAM_deltas=d['WRAM'],VRAM_deltas=d['VRAM'],other_deltas=d['other'],
                typed_early_E_audio_owner_relation=early_E,
                records=[packed_record(x)for x in pair],complete_state_hashes=[Route.digest(x['snapshot'])for x in pair]))
            if unexpected or d['WRAM']or d['VRAM']or unexplained_other:
                stop=dict(kind='Unexpected nonaudio state delta',phase=a['phase'],native=unexpected,WRAM=d['WRAM'],VRAM=d['VRAM'],other=unexplained_other);break
            if a['phase'].startswith('Main-'):
                if any(a['registers'][i]!=b['registers'][i]for i in(0,1,3,4,5)):
                    stop=dict(kind='Unexpected nonY public return',phase=a['phase'],registers=[a['registers'],b['registers']]);break
                if'after'in a:assert a['before']==b['before']and a['after']==b['after']
        if stop is None:
            setup=next(p for p in pending if p[0]['phase']=='Main-Setup')
            assert all(r.count==4 for r in runners)
            assert setup[0]['after']==setup[1]['after']and setup[0]['after']['OperMode_Task']==3
            start=dict(route_Main=route+3,completed_Mains_per_image=4,stage_task_entry=setup[0]['after'],
                matched=True,physical_start_frame=None,
                scope='Actual sourceMain task3 publication, FrameCounter/scene/entry tuple exact. No gameplayMain/Y176-ready or physicalvideo startframe is inferred.')
            bridge=[x for x in runners[0].host if x['kind']=='bridge'and x['JMode']==CASES[name]['play']]
            assert len(bridge)==1 and bridge[0]['phase']=='NMI-before-FirstTick-reference'
            values=lambda x:[(r['address'],r['value'])for r in x['APU_writes']if r['address']!='4016']
            byphase={p[0]['phase']:p for p in pending}
            initbase,initmoved=byphase['NMI-before-Setup'][0],byphase['NMI-before-Task12'][1]
            playbase,playmoved=reference,byphase['NMI-before-Setup'][1]
            audio=dict(init=dict(baseline_phase=initbase['phase'],candidate_phase=initmoved['phase'],ordered_exact=values(initbase)==values(initmoved),
                baseline_values=values(initbase),candidate_values=values(initmoved)),
                firsttick=dict(baseline_phase=playbase['phase'],candidate_phase=playmoved['phase'],ordered_exact=values(playbase)==values(playmoved),
                    baseline_values=values(playbase),candidate_values=values(playmoved)),
                excluded_only_from_derived_audio='4016 controllerstrobe; retained in raw inheritedIO/APU_write field',
                actual_AudioUpdate_per_NMI=1,baseline_NMIs=5,candidate_NMIs=4,
                baseline_extra='Only the unchanged reference nextNMI supplies firsttick oracle; no extra candidate tick or added Main.',
                scope='Ordered source audio register packets only. No waveform/native physical timing claim.')
            if not audio['init']['ordered_exact']or not audio['firsttick']['ordered_exact']:
                stop=dict(kind='Derived oneNMI-shift audio packet mismatch',audio=audio)
    result=[]
    for r in runners:
        result.append(dict(label=r.label,Main_completions=r.count,Y_proofs=r.y_proofs,
            pointer_origin=dict(dispatches=r.ptr.dispatches,events=r.ptr.events,authorized_own_dispatch=r.ptr.authorized_jump,
                complete_overwrite=r.ptr.dead,first_semantic_consumer=r.ptr.consumer),host_events=r.host,
            queue_writes=r.queue_events,audio_calls=r.audio_calls,final_state=Route.Exit.state(r.m),
            coverage=dict(initial_PRG_tags=r.initial_tags,initial_6000_bank=0,high_WRAM_maps=0,high_WRAM_accesses=0,
                mapper_writes=r.cov.maps,counts=[dict(phase=p,kind=k,bank=b,count=n)for(p,k,b),n in sorted(r.cov.accesses.items())],
                violations=r.cov.violations,scope='Map/access exclusion4..7 under bound initializedmode3/6000bank0 contract; no8bankcontents comparison.')))
        assert not r.cov.violations
    return dict(passed=stop is None,name=name,admission=admission,first_unexpected=stop,
        raw_comparison_rows=rows,runners=result,stage_task_entry=start,derived_audio_shift=audio,
        baseline_firsttick_reference=packed_record(reference)if reference else None,
        native_fields_repaired=False,registers_repaired=False,same_CPU_and_stack=True,
        scope='Initialized ordinary source path only. Lag/catchup/arbitraryISR, fulltitle/otheractor, DMC/DMA/raster/native cadence remain unqualified.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('names',nargs='*');a=p.parse_args()
    assert H(Path(Batch.__file__).read_bytes())==BATCH_SHA
    assert H(Path(Y.__file__).read_bytes())==Batch.Prior.EXPECTED_Y_SHA
    assert H(Path(Route.Plan.__file__).read_bytes())==Route.PLAN_SHA
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==Route.Plan.PIN
    candidate=Route.Plan.apply(raw,Route.Plan.local_records(raw));assert H(candidate)==Route.CANDIDATE
    names=a.names or list(CASES);assert set(names)<=set(CASES)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.get(KEY)or dict(passed=False,
        input_SHA256=Route.Plan.PIN,candidate_SHA256=Route.CANDIDATE,source_SHA256=H(Path(__file__).read_bytes()),
        Mario_batch_source_SHA256=BATCH_SHA,source_only=True,ROM_files=0,Mesen=False,new_allocation=False,rows={})
    assert q['source_SHA256']==H(Path(__file__).read_bytes())
    with patch.object(Route.Plan,'KEY',KEY):
        for name in names:
            if name in q['rows']:continue
            r=case(raw,candidate,name);q['rows'][name]=r;Route.Plan.save(path,q)
            print('EXPANDED_BPL_ROUTE',name,r['passed'],r['first_unexpected'],flush=True)
            if not r['passed']:q['stopped_on_first_unexpected']=True;break
        q['passed']=set(q['rows'])==set(CASES)and all(r['passed']for r in q['rows'].values())
        assert H(rom.read_bytes())==Route.Plan.PIN;Route.Plan.save(path,q)
    print('EXPANDED_BPL_COMPLETE',q['passed'],list(q['rows']),flush=True)


if __name__=='__main__':main()
