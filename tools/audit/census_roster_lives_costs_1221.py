"""Resumable101-identity cost census; root launches only after4e79 delivery.

Use run_bounded_build_v1.py and its --resume for subsequent batches. At most
ten unrecorded names run per invocation. Failures stay recorded; later batches
continue the other names. No PNG or ROM output is created.
"""
from pathlib import Path
from hashlib import sha256
from statistics import mean,median
from math import ceil
import argparse,json,os,shutil,sys,time

ROOT=Path(__file__).resolve().parents[2]
OUTPUT=ROOT/'build/roster-lives-costs-1221'
EXPECTED='4e79253b3d3657802ebf28557367d51d177be6270c4dae2c5e7a1e5ee125d3d7'
H=lambda b:sha256(b).hexdigest()
J=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'))


def stats(values):
    values=list(values or [])
    if not values:return dict(count=0)
    if not all(isinstance(v,(int,float))and v>=0 for v in values):return dict(count=len(values),invalid_values=True)
    ordered=sorted(values)
    return dict(count=len(values),minimum=min(values),median=median(values),mean=mean(values),
                p95_nearest_rank=ordered[ceil(.95*len(ordered))-1],maximum=max(values))


def dependencies():
    paths={Path(__file__).resolve()}
    for module in tuple(sys.modules.values()):
        value=getattr(module,'__file__',None)
        if not value:continue
        path=Path(value).resolve()
        if path.is_file()and(path.is_relative_to(ROOT)or'py65'in path.parts):paths.add(path)
    for n in('tools/playthroughs/ff_full_stage_stdout_1110_v5.lua','tools/audit/music_test_regression_native_v1.lua'):paths.add(ROOT/n)
    return read_dependencies(paths)


def file_hash(path):
    digest=sha256()
    with Path(path).open('rb')as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def read_dependencies(paths):
    result={}
    for path in sorted(set(map(Path,paths)),key=str):
        path=path.resolve()
        if path.is_file():result[path.relative_to(ROOT).as_posix()if path.is_relative_to(ROOT)else str(path)]=file_hash(path)
    return result


class ReadInputs:
    """Read-only audit of actual Python file opens during setup/Lua generation."""
    def __init__(self):
        self.active=None;sys.addaudithook(self.audit)
    def audit(self,event,args):
        if self.active is None or event!='open':return
        name,mode,flags=args
        readable=('r'in mode or '+'in mode)if isinstance(mode,str)else flags&3!=getattr(os,'O_WRONLY',1)
        if readable and isinstance(name,(str,bytes,os.PathLike)):
            self.active.add(os.path.abspath(os.fsdecode(name)))
    def begin(self):
        assert self.active is None;self.active=set()
    def end(self):
        paths=self.active;self.active=None;return paths


def merge_dependencies(q,found,where):
    """Known inputs cannot change; newly lazy inputs receive explicit origin."""
    union=q.setdefault('dependencies',{});origins=q.setdefault('dependency_provenance',{});added=[]
    check_dependencies(union)
    for name,digest in found.items():
        if name in union:
            if union[name]!=digest:raise RuntimeError('Census dependency changed: '+name)
        else:
            union[name]=digest;origins[name]=dict(first_seen=where);added.append(name)
    return added


def check_dependencies(bound):
    for n,h in bound.items():
        p=Path(n);p=p if p.is_absolute()else ROOT/p
        if file_hash(p)!=h:raise RuntimeError('Census dependency changed: '+n)


def observe(name,row,response,Lives):
    receipt=response.get('receipt')or {};qm=receipt.get('qm')or {};images=response.get('images')or [];errors=[]
    def require(v,why):
        if not v:errors.append(why)
    require(response.get('passed')is True and receipt.get('passed')is True,'Native runner/receipt failed')
    require(response.get('capture_watchdog')is True and response.get('shared_Mesen_queue')is True,'Missing existing queue/watchdog witness')
    require(response.get('outputs_written')==0,'Native helper produced an unexpected output')
    require(receipt.get('script_RAM_writes')==0,'Missing zero script-RAM-write witness')
    require(len(images)==2 and all(i.get('SHA256')for i in images),'Expected exactly two image hashes')
    menu=qm.get('menu_name_tiles')or [];lives=qm.get('lives')or {};top=lives.get('top_name_row')or []
    exact=bool(menu)and Lives.name_glyphs(menu)==Lives.name_glyphs(top[:18])
    require(exact,'Lives name differs from actual canonical menu')
    try:stage=Lives.stage_display_contract(name,row,menu,qm.get('stage_top_name_row')or [],qm.get('stage_hud_values')or {})
    except Exception as e:stage=dict(passed=False,error=repr(e)[:600])
    require(stage.get('passed')is True,'Stage canonical-name/native-HUD contract failed')
    main=qm.get('stage_Main_costs')or [];nmi=qm.get('stage_NMI_costs')or []
    require(len(main)>=16 and bool(nmi),'Missing sixteen Main completions or stage NMI samples')
    ms,ns=stats(main),stats(nmi);require(not ms.get('invalid_values')and not ns.get('invalid_values'),'Invalid inclusive cycle sample')
    require(qm.get('confirm_to_lives_frames')is not None and qm.get('lives_to_stage_frames')is not None,'Missing constructor/card interval')
    phases=qm.get('controller_frame_phases')or {}
    for phase,v in phases.items():
        f,m=v.get('frames'),v.get('input_free_frames');require(isinstance(f,int)and isinstance(m,int)and 0<=m<=f,'Invalid phase input counts: '+phase)
    require(bool(phases.get('stage',{}).get('frames')),'Missing stage input-poll interval')
    durations={k:qm.get(k)for k in('confirm_frame','confirm_cycle','confirm_to_lives_frames','first_hardware_visible_frame','first_stage_frame','first_stage_cycle','lives_to_stage_frames')}
    durations['settled_lives_capture_frame']=lives.get('frame')
    for label,end,begin in(
        ('confirm_to_first_hardware_WORLD_frames',qm.get('first_hardware_visible_frame'),qm.get('confirm_frame')),
        ('visible_WORLD_to_stage_frames',qm.get('first_stage_frame'),qm.get('first_hardware_visible_frame')),
        ('confirm_to_lives_entry_elapsed_cycles',(qm.get('lives_entry')or {}).get('cycle'),qm.get('confirm_cycle')),
        ('confirm_to_stage_elapsed_cycles',qm.get('first_stage_cycle'),qm.get('confirm_cycle'))):
        durations[label]=end-begin if end is not None and begin is not None else None
    return dict(passed=not errors,errors=errors,native_reason=receipt.get('reason'),image_count=len(images),image_hashes=[i.get('SHA256')for i in images[:2]],
        PNG_files_retained=0,script_RAM_writes=receipt.get('script_RAM_writes'),
        names=dict(menu_tiles=menu,lives_tiles=top,stage_tiles=qm.get('stage_top_name_row'),lives_matches_actual_canonical_menu=exact,stage_contract=stage),
        durations=durations,phase_input=phases,stage_inclusive_cycles=dict(Main=ms,NMI=ns),
        maximum_observed_NMI_since_lives_entry=qm.get('max_observed_NMI_cycles'),loading_constructor_points=qm.get('loading_constructors')or [],
        loading_PC_page_frame_samples=qm.get('loading_PC_pages')or {},
        execution={k:response.get(k)for k in('ROM_SHA256','script_SHA256','emulator_SHA256','seconds','returncode',
            'receipt_SHA256','capture_watchdog','shared_Mesen_queue','outputs_written')})


def run(out,expected,max_cases):
    began=time.monotonic();out=out.resolve()
    assert out==OUTPUT.resolve(),'Use the one approved census output root'
    assert expected==EXPECTED and 1<=max_cases<=10
    out.mkdir(parents=True,exist_ok=True)
    path=out/'receipt.json';q=json.loads(path.read_bytes())if path.exists()else dict(cases={})
    assert q.get('schema')in(None,'roster-lives-costs-1221/v2'),'Do not remap earlier census results'
    def save():
        q['attempted_cases']=len(q['cases']);q['passed_cases']=sum(c.get('passed')is True for c in q['cases'].values())
        q['complete']=q['attempted_cases']==101;q['passed']=q['complete']and q['passed_cases']==101
        path.write_text(json.dumps(q,indent=2)+'\n')
    script=target=idle=prior_candidate=None;queue_owned=False
    try:
        installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=installed.read_bytes()
        if H(raw)!=expected:raise RuntimeError('Installed ROM is not the requested delivered4e79 image')
        emulator=Path(os.environ.get('MESEN')or shutil.which('Mesen')or'C:/mesen2/Mesen.exe').resolve()
        setup_pin=dict(expected_ROM_SHA256=expected,source_SHA256=file_hash(__file__),python=sys.version,
                       emulator_path=str(emulator),emulator_SHA256=file_hash(emulator))
        if q.get('setup_pin')and q['setup_pin']!=setup_pin:raise RuntimeError('Global census source/ROM/emulator pin changed')
        check_dependencies(q.get('dependencies',{}))
        q.update(schema='roster-lives-costs-1221/v2',setup_pin=setup_pin,setup_status='loading roster/common inputs');save()
        print('ROSTER_CENSUS_SETUP',len(q['cases']),'recorded; no Lua batch precomputation',flush=True)
        reads=ReadInputs();reads.begin()
        try:
            import capture_lives_native_1214 as Lives
            import probe_jay_stage_control_1215 as Extended
            roster=Lives.T.Q.R.PREV.roster(raw)
        finally:setup_reads=reads.end()
        T=Lives.T;assert T.B.ROM.resolve()==installed.resolve()
        assert len(roster)==101 and len(set(roster))==101
        setup_inputs=read_dependencies(setup_reads);found=dependencies();found.update(setup_inputs)
        merge_dependencies(q,found,'setup after '+str(len(q['cases']))+' recorded cases')
        if file_hash(__file__)!=setup_pin['source_SHA256']:raise RuntimeError('Census source changed during setup')
        binding=dict(expected_ROM_SHA256=expected,roster_SHA256=H(J(roster).encode()),roster_names=list(roster),
                     emulator_path=str(emulator),emulator_SHA256=setup_pin['emulator_SHA256'],python=sys.version)
        if q.get('binding')and q['binding']!=binding:
            changed=[k for k,v in binding.items()if q['binding'].get(k)!=v]
            raise RuntimeError('Census binding changed; refusing mixed results: '+','.join(changed))
        assert set(q['cases'])<=set(roster),'Receipt contains an unknown identity'
        q.update(binding=binding,setup_status='ready',setup_read_inputs=setup_inputs,ROM_outputs=0,PNG_files_retained=0,
            purpose='Constructor and initial-stage cost characterization; no new cosmetic review or claim that every bug is absent.',
            measurement_scope='Existing Extended transition/settled/foot observer: at least24 physical stage frames and16 Main completions. Main/NMI cycles are inclusive overlapping observations; never add them or label their sum exclusive. Constructor/card elapsed intervals include interrupts, DMA and intentional timer holds. confirm_to_lives_frames ends at the settled8-visible-frame capture. No empty-enemy condition asserted.',
            resume_policy='Failures remain recorded; resumed batches select unrecorded names. Known dependency hashes cannot change. Newly lazy inputs extend the union with explicit setup/case provenance. Expected/actual Lua hashes are per attempted case only. No prior result relabelled.',
            input_closure='Read-only Python open audit during roster/import setup and each pending Lua generation, plus loaded workspace/py65 modules and common Lua assets. Actual direct Lua/data/cache reads are hashed without copies. Native ROM, emitted Lua and emulator are separately pinned.')
        q.pop('batch_failure',None);save()
        script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
        idle=script.read_bytes();prior_candidate=target.read_bytes()
        if not idle.startswith(b'-- Shared Mesen queue idle.')or prior_candidate!=raw:raise RuntimeError('Root Mesen queue is not idle on installed bytes')
        T.B.Native.require_free_workspace(ROOT,installed,allow_interactive=True)
        pending=[n for n in roster if n not in q['cases']][:max_cases];attempted=[];native_began=None
        for name in pending:
            # The batch clock begins at first native attempt. Separately leave
            #180s+45s for an owned run/cleanup inside the wrapper's600s cap.
            if native_began is not None and time.monotonic()-native_began>300:break
            if time.monotonic()+225>began+600:break
            case=dict(name=name,roster=roster[name],passed=False,native_attempted=False)
            try:
                check_dependencies(q['dependencies'])
                if script.read_bytes()!=idle:raise RuntimeError('Root controller is no longer idle')
                generation=time.monotonic();reads.begin()
                try:lua=Extended.controller(raw,roster[name],transition=True,settled=True,foot=True).encode('utf8')
                finally:direct_reads=reads.end()
                inputs=read_dependencies(direct_reads);found=dependencies();found.update(inputs)
                case['expected_Lua_SHA256']=H(lua);case['generation_seconds']=round(time.monotonic()-generation,3)
                plan=q.get('pending_case')or {}
                if plan.get('name')==name and plan.get('expected_Lua_SHA256')!=H(lua):raise RuntimeError('Previously pending Lua hash changed')
                case['direct_read_inputs']=inputs
                case['dependency_additions']=merge_dependencies(q,found,'case '+name+' Lua generation')
                q['pending_case']=dict(name=name,expected_Lua_SHA256=H(lua),native_attempted=False);save()
                if time.monotonic()+225>began+600:
                    q['deferred_case']=name;save();break
                if installed.read_bytes()!=raw or target.read_bytes()!=prior_candidate:raise RuntimeError('ROM/queue bytes changed')
                if file_hash(emulator)!=binding['emulator_SHA256']:raise RuntimeError('Mesen executable changed')
                T.B.Native.require_free_workspace(ROOT,installed,allow_interactive=True)
                queue_owned=True;script.write_bytes(lua)
                if native_began is None:
                    native_began=time.monotonic();q['setup_seconds']=round(native_began-began,3)
                case['native_attempted']=True;attempted.append(name)
                q['pending_case']['native_attempted']=True;save()
                response=T.B.Native.run(script,installed,T.B.SHARED/'capture',expected,180)
                case['actual_Lua_SHA256']=response.get('script_SHA256')
                case['execution']={k:response.get(k)for k in('ROM_SHA256','script_SHA256','emulator_SHA256','seconds','returncode',
                    'receipt_SHA256','capture_watchdog','shared_Mesen_queue','outputs_written')}
                script.write_bytes(idle);target.write_bytes(prior_candidate);queue_owned=False
                case.update(observe(name,roster[name],response,Lives))
                for field,want in(('script_SHA256',H(lua)),('ROM_SHA256',expected),('emulator_SHA256',binding['emulator_SHA256'])):
                    if response.get(field)!=want:case['errors'].append('Executed '+field+' changed');case['passed']=False
                case['dependency_additions']+=merge_dependencies(q,dependencies(),'case '+name+' native/helper imports')
                check_dependencies(q['dependencies'])
                if installed.read_bytes()!=raw:case['errors'].append('Installed ROM changed');case['passed']=False
            except BaseException as e:
                case.update(passed=False,exception=dict(type=type(e).__name__,message=str(e)[:1200]))
                q['cases'][name]=case;q['last_batch']=attempted;save();raise
            finally:
                if queue_owned:
                    script.write_bytes(idle);target.write_bytes(prior_candidate);queue_owned=False
            q['cases'][name]=case;q['last_batch']=attempted;save()
            print('ROSTER_LIVES_COST',name,case['passed'],case['durations'].get('confirm_to_lives_frames'),case['stage_inclusive_cycles'],flush=True)
            assert case['passed'],(name,case['errors']) # Failed case is already persisted.
        q['last_batch']=attempted;q['remaining_names']=[n for n in roster if n not in q['cases']]
        q['native_batch_seconds']=round(time.monotonic()-native_began,3)if native_began is not None else 0
        q.pop('pending_case',None);save()
    except BaseException as e:
        q['batch_failure']=dict(type=type(e).__name__,message=str(e)[:1200]);save();raise
    finally:
        # Only a verified idle root queue is owned. No process is stopped and
        # the installed ROM is never written.
        if queue_owned:script.write_bytes(idle);target.write_bytes(prior_candidate)
    print('ROSTER_LIVES_CENSUS',q['attempted_cases'],q['passed_cases'],'of101',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=OUTPUT)
    p.add_argument('--expected-sha',default=EXPECTED);p.add_argument('--max-cases',type=int,choices=range(1,11),default=10)
    a=p.parse_args();run(a.output,a.expected_sha.lower(),a.max_cases)
