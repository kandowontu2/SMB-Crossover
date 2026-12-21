"""Compact report after101 frozen4e79 cases; never execute Mesen or edit cases.

Root runs through the bounded runner with --resume --max-files2 on the
existing census root. Optional Karnov follow-up stays separate evidence.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/roster-lives-costs-1221'
ROM='4e79253b3d3657802ebf28557367d51d177be6270c4dae2c5e7a1e5ee125d3d7'
OBSERVER='e6ad734b762ba748ea8c4336b6a0b45b30685de38b09794f558a62a9f283cde5'
OBSERVER_PATH='tools/audit/census_roster_lives_costs_1221.py'
PHASES={'before':'before_lives','loading':'loading_lives','card':'visible_lives','stage':'stage'}
H=lambda b:sha256(b).hexdigest()
J=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
C=lambda v:H(J(v).encode())


def phase(value):
    if value is None:return dict(status='missing',missed=None,frames=None,fraction=None)
    m,f=value.get('input_free_frames'),value.get('frames')
    if type(m)is not int or type(f)is not int or not 0<=m<=f:
        return dict(status='invalid',missed=None,frames=None,fraction=None)
    return dict(status='observed',missed=m,frames=f,fraction=m/f if f else None)


def followup_metadata(proof,path,digest):
    k=(proof.get('controls')or {}).get('KARNOV')or {}
    return dict(path=path,SHA256=digest,reported_passed=proof.get('passed'),
        reported_candidate_SHA256=proof.get('candidate_SHA256')or proof.get('image_SHA256'),
        reported_parent_SHA256=proof.get('parent_SHA256'),reported_KARNOV_control_passed=k.get('passed'),
        reported_KARNOV_display_passed=(k.get('display')or {}).get('passed'),
        scope='Separate follow-up only. Does not replace or remeasure the failed4e79 case.')


def build(census,path,digest):
    assert census['schema']=='roster-lives-costs-1221/v2'
    assert census['complete']is True and census['attempted_cases']==101 and len(census['cases'])==101
    pin,binding=census['setup_pin'],census['binding']
    assert pin['expected_ROM_SHA256']==binding['expected_ROM_SHA256']==ROM and pin['source_SHA256']==OBSERVER
    deps,provenance=census['dependencies'],census['dependency_provenance']
    assert deps[OBSERVER_PATH]==OBSERVER and set(deps)==set(provenance)
    names=binding['roster_names'];cases=census['cases']
    assert len(names)==101 and len(set(names))==101 and set(names)==set(cases)
    assert C({n:cases[n]['roster']for n in names})==binding['roster_SHA256']
    rows=[]
    for name in names:
        case=cases[name];assert case['name']==case['roster']['name']==name
        expected,actual=case.get('expected_Lua_SHA256'),case.get('actual_Lua_SHA256');execution=case.get('execution')or {}
        if execution.get('ROM_SHA256')is not None:assert execution['ROM_SHA256']==ROM,(name,'Mixed ROM')
        if execution.get('script_SHA256')is not None:assert execution['script_SHA256']==actual==expected,(name,'Lua mismatch')
        if execution.get('emulator_SHA256')is not None:assert execution['emulator_SHA256']==binding['emulator_SHA256']
        bound=bool(case.get('native_attempted')and expected and actual==expected==execution.get('script_SHA256')and execution.get('ROM_SHA256')==ROM)
        direct=case.get('direct_read_inputs')or {};added=case.get('dependency_additions')or []
        assert all(deps.get(n)==h for n,h in direct.items()),(name,'Direct input binding')
        assert all(n in provenance and('case '+name)in provenance[n]['first_seen']for n in added),(name,'Lazy provenance')
        checks=case.get('names')or {}
        names_pass=bool(bound and checks.get('lives_matches_actual_canonical_menu')is True and(checks.get('stage_contract')or {}).get('passed')is True)
        phases={label:phase((case.get('phase_input')or {}).get(source))for label,source in PHASES.items()}
        cycles=case.get('stage_inclusive_cycles')or {};duration=case.get('durations')or {}
        window=bool(bound and(cycles.get('Main')or {}).get('count',0)>=16 and phases['stage']['frames']and duration.get('confirm_to_lives_frames')is not None)
        rows.append(dict(name=name,names_check='PASS'if names_pass else'FAIL',case_passed=case.get('passed')is True,
            native_execution_bound=bound,performance_window_complete=window,
            confirm_to_card_frames=duration.get('confirm_to_lives_frames'),
            confirm_to_first_hardware_WORLD_frames=duration.get('confirm_to_first_hardware_WORLD_frames'),
            visible_WORLD_to_stage_frames=duration.get('visible_WORLD_to_stage_frames'),
            misses=phases,stage_inclusive_cycles=cycles,Lua_SHA256=actual,
            expected_Lua_SHA256=expected if actual!=expected else None,execution_receipt_SHA256=execution.get('receipt_SHA256'),
            source_case_canonical_SHA256=C(case),direct_inputs_canonical_SHA256=C(direct),direct_input_count=len(direct),
            lazy_dependencies=[dict(path=n,SHA256=deps[n],first_seen=provenance[n]['first_seen'])for n in added],
            errors=case.get('errors')or [],exception=case.get('exception')))
    eligible=[r for r in rows if r['performance_window_complete']]
    constructors=sorted(eligible,key=lambda r:(r['confirm_to_card_frames'],r['name']),reverse=True)[:15]
    ongoing=sorted((r for r in eligible if r['misses']['stage']['fraction']is not None),
        key=lambda r:(r['misses']['stage']['fraction'],r['misses']['stage']['missed'],r['name']),reverse=True)[:15]
    return dict(schema='roster-lives-costs-summary-1221/v1',summary_generated=True,
        input=dict(path=path,SHA256=digest,immutable_snapshot=True),measured_ROM_SHA256=ROM,
        observer=dict(path=OBSERVER_PATH,SHA256=OBSERVER),
        dependency_union=dict(count=len(deps),canonical_SHA256=C(deps),provenance_canonical_SHA256=C(provenance)),
        roster_SHA256=binding['roster_SHA256'],emulator_SHA256=binding['emulator_SHA256'],
        recorded_cases=101,native_execution_bound_cases=sum(r['native_execution_bound']for r in rows),
        name_checks_passed=sum(r['names_check']=='PASS'for r in rows),
        failed_names=[r['name']for r in rows if r['names_check']=='FAIL'],census_reported_passed=census.get('passed'),rows=rows,
        top_constructor_names=[r['name']for r in constructors],top_ongoing_miss_names=[r['name']for r in ongoing],
        ranking='Constructor: confirmation to settled card. Ongoing: stage frames without4016 poll divided by actual stage window; denominators retained.',
        scope='Performance belongs only to4e79. Confirmation-to-card ends at eighth-visible-frame settled capture; card includes intentional timer hold. Main/NMI cycle statistics are inclusive and may overlap: do not add or call them exclusive. Names use actual menu/lives and existing native-HUD contracts.',
        limitations='Initial observation only. No empty-enemy, all-bugs-absent, full1-1, zero-lag or later-nightly performance claim.',
        ROM_outputs=0,Mesen_runs=0,original_cases_rewritten=False)


def markdown(report):
    def cell(v):return 'N/A'if v is None else str(v).replace('|','\\|').replace('\n',' ')
    def miss(row,kind):
        p=row['misses'][kind]
        return f"{p['missed']}/{p['frames']}"if p['status']=='observed'else'N/A'
    by_name={r['name']:r for r in report['rows']}
    lines=['# Roster constructor and lives costs','',f"Performance measured on `{ROM}`.",'',
        f"Census: {report['recorded_cases']} recorded cases; {report['native_execution_bound_cases']} native executions bound; names {report['name_checks_passed']}/101 PASS.",
        f"Failed name contracts: {', '.join(report['failed_names'])or'none'}.",'',
        'Every miss cell is frames without a controller poll / observed frames. Stage denominators are the actual window, not an assumed 23 frames. N/A means missing or invalid evidence.',
        'Confirmation-to-card ends at the eighth visible-frame capture. Card time includes the intentional timer hold. Main and NMI cycle statistics are inclusive, may overlap, and must not be added or described as exclusive CPU costs.',
        'No empty-enemy condition, absence of every bug, full 1-1 clearance, zero lag, or performance on a later nightly is established.','',
        f"Input: `{report['input']['path']}`; SHA256 `{report['input']['SHA256']}`.",
        f"Observer SHA256 `{OBSERVER}`. Full per-case Lua/receipt/input bindings and inclusive statistics are in the companion JSON.",'']
    installed=report.get('installed_at_summary')or {}
    if installed.get('SHA256'):
        lines.extend([f"Installed bytes when summarized: `{installed['SHA256']}`. These measurements remain scoped to 4e79; no retest of those installed bytes is inferred.",''])
    follow=report.get('KARNOV_followup')
    if follow:
        lines.extend(['## Separate Karnov follow-up','',
            f"Receipt `{follow['path']}`, SHA256 `{follow['SHA256']}`.",
            f"Reported image `{follow.get('reported_candidate_SHA256')}`; reported pass `{follow.get('reported_passed')}`.",
            'This annotation does not replace the original 4e79 Karnov row or change any performance ranking.',''])
    lines.extend(['## Largest confirmation-to-card intervals','',
        '| Name | Frames | Miss before | Miss loading |','|---|---:|---:|---:|'])
    for n in report['top_constructor_names']:
        r=by_name[n];lines.append(f"| {cell(n)} | {cell(r['confirm_to_card_frames'])} | {miss(r,'before')} | {miss(r,'loading')} |")
    lines.extend(['','## Largest observed stage input-poll miss fractions','',
        '| Name | Miss stage / window | Main median cycles | Main max cycles | NMI max cycles |',
        '|---|---:|---:|---:|---:|'])
    for n in report['top_ongoing_miss_names']:
        r=by_name[n];s=r['stage_inclusive_cycles'];m=s.get('Main')or {};v=s.get('NMI')or {}
        lines.append(f"| {cell(n)} | {miss(r,'stage')} | {cell(m.get('median'))} | {cell(m.get('maximum'))} | {cell(v.get('maximum'))} |")
    lines.extend(['','## All 101 census records','',
        '| Name | Names | Confirm to card frames | Miss before | Miss loading | Miss card | Miss stage / window |',
        '|---|---|---:|---:|---:|---:|---:|'])
    for r in report['rows']:
        lines.append(f"| {cell(r['name'])} | {r['names_check']} | {cell(r['confirm_to_card_frames'])} | {miss(r,'before')} | {miss(r,'loading')} | {miss(r,'card')} | {miss(r,'stage')} |")
    return '\n'.join(lines)+'\n'


def run(source,output,followup=None):
    source,output=source.resolve(),output.resolve()
    assert output==OUT.resolve() and source==(OUT/'receipt.json').resolve(),'Use the existing census root only'
    blob=source.read_bytes();digest=H(blob);census=json.loads(blob)
    report=build(census,source.relative_to(ROOT).as_posix(),digest)
    assert H((ROOT/OBSERVER_PATH).read_bytes())==OBSERVER,'Frozen observer changed'
    report['summarizer_SHA256']=H(Path(__file__).read_bytes())
    if followup:
        followup=followup.resolve();data=followup.read_bytes()
        label=followup.relative_to(ROOT).as_posix()if followup.is_relative_to(ROOT)else str(followup)
        report['KARNOV_followup']=followup_metadata(json.loads(data),label,H(data))
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    report['installed_at_summary']=dict(path=str(installed),SHA256=H(installed.read_bytes())if installed.exists()else None,
                                      performance_retested=False)
    target=output/'summary.json'
    if target.exists():assert json.loads(target.read_bytes())['input']['SHA256']==digest,'Immutable census snapshot changed'
    data=(json.dumps(report,indent=2,allow_nan=False)+'\n').encode();text=markdown(report).encode()
    assert len(data)<256000 and len(text)<64000,'Summary is no longer compact'
    assert source.read_bytes()==blob,'Census changed during summarization'
    # The only build output is the second aggregate file; no cache or copy of
    # the full census is made. Both retained QA formats use this same binding.
    target.write_bytes(data)
    (ROOT/'docs/qa/roster-lives-costs-1221.json').write_bytes(data)
    (ROOT/'docs/qa/roster-lives-costs-1221.md').write_bytes(text)
    assert source.read_bytes()==blob,'Immutable census changed'
    print('ROSTER_COST_SUMMARY',report['recorded_cases'],report['name_checks_passed'],digest,
          'JSONbytes',len(data),'MDbytes',len(text),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=OUT/'receipt.json')
    p.add_argument('--output',type=Path,default=OUT);p.add_argument('--karnov-followup',type=Path)
    a=p.parse_args();run(a.input,a.output,a.karnov_followup)
