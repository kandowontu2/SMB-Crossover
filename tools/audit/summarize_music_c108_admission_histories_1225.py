"""Bind finite real producer results and current old-owner retirement bytes."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import qualify_music_c108_nonadmitted_1225 as Store

ROOT=Path(__file__).resolve().parents[2];H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_typed_admission_practical_histories_1225'
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
INPUTS=['Music_C108_actual_producer_histories_1225','Music_C108_actual_option_histories_1225','Music_C108_actual_pending_HUD_history_1225']


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    path=output/'receipt.json';d=json.loads(path.read_bytes());compact=lambda v:json.dumps(v,separators=(',',':')).encode()
    frozen={k:H(compact(v))for k,v in d.items()if k!=KEY};rows=[];bindings={}
    for key in INPUTS:
        item=d[key];assert item['current_ROM_SHA256']==PIN and not item['observed_admitted_profile_counterexamples']
        assert all(s['complete']and not s['unavailable']for s in item['stages'].values())
        assert not item['failures']
        bindings[key]=dict(SHA256=H(compact(item)),source_SHA256=item['source_SHA256'])
        for stage,record in item['stages'].items():
            for row in record['rows']:
                assert row['assembly_gate_tuple_admits']and row['publisher_profile_ok']
                rows.append(dict(key=key,stage=stage,history=row['history'],target=row['target'],
                    outlines=row['actual_original_finalpublisher']['outlines'],cheats=row['actual_original_finalpublisher']['cheats'],
                    old_Rg=row['prior_owner']['RgAudioCharacter'],publisher_Rg=row['actual_original_finalpublisher']['RgAudioCharacter']))
    assert len(rows)==22
    settings={(r['outlines'],r['cheats'])for r in rows};assert settings=={(0,0),(1,0),(0,16),(1,16)}
    p=d[INPUTS[2]];assert p['available']and len(p['stages']['gameplay']['rows'])==2
    pending_rows=p['stages']['gameplay']['rows']
    assert all(r['prior_owner']['upper']=='008d01'and r['prior_owner']['queue_offset']==42 and r['title']['upper']=='000101'and r['actual_original_finalpublisher']['upper']=='000001'for r in pending_rows)
    # Exact current branch: any oldRg25 underMode0 is retired, before the
    # normal menu's native audio remainder. This is not the stalev9 source.
    def span(bank,pc,hex):
        wanted=bytes.fromhex(hex);a=16+bank*8192+(pc&8191);actual=raw[a:a+len(wanted)];assert actual==wanted
        return dict(physical_PRG=bank,PC=pc,hex=actual.hex(),SHA256=H(actual))
    owner=span(82,0xdeca,'ad7d72c919d03dad0773c908f00cad7107f007ad0260c919f02aad450148a9bf8d4501200fdf')
    retire=span(82,0xdef0,'8d6a01a9588d6c01a9be8d6d01a9ca205a01a9ff8dda72202edf688d450160')
    retired=span(74,0xbe58,'08488a489848ad7d72c919d00d20f9bba9008d896fa9ff8d7d724c36bc')
    q=dict(schema='music-c108-typed-admission-practical-histories-1225/v1',passed=True,source_only=True,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),current_control_ROM_SHA256=PIN,
        eventual_candidate='6aa38b43e3d6f4b0ab0a14ee8f5a3636d306a1ed37664dda0ddd5f0907514a67',candidate_CPU_executions=0,
        input_keys=bindings,cases=22,rows=rows,observed_admitted_profile_counterexamples=[],
        profile='modes80,00x11; upper00/00;Wide1;HUDactive0;SSactive0;73ED0 at genuine original finalpublisher aftercommittedJay99/Steve100.',
        finite_settings=[dict(outlines_off=a,full_power_enabled=bool(b&16),cheat_byte=b)for a,b in sorted(settings)],
        genuine_pending_HUD=dict(producer='Passive authentic completedPentarouMain Mode1/task3/core8, capturedbefore itsnextnormalNMI. No pending/dirty/cache/mode writes.',
            original_upper='008D01',queue_bytes=42,first_Mode0_cleanup='Actual116:CD10 writes73ED=1,CD15 writesHUDactive0; titleUpper000101. Later actualselected-menu modesclear/body publication givesUpper000001 andmode80/zero11.',
            all_pending_history_targets_profile_exact=True),
        old_audio_owner=dict(current_Mode0_retirement_guard=owner,current_retire_descriptor=retire,current_public_retirement=retired,
            actual_history='SMB2MarioGameplay oldRg25 -> firstrealMode0titleNMI old-owner manualroute ->RgFF; bothJay/SteveLoad/publisher seeRgFF. Pentarou18→FF, Rogue0→0.',
            static_reason='Current82:DED8 LDAOperMode/BEQDEE4 retiresoldRg25 evenifselectedraw16. CA:BE6F unconditionallystoresFF afterexistingBBF9retirement onoldRg25. FiveforegroundSMCoperandsaretemporarilyusedandsaved/restored bycurrent82:DF0F/DF2E; thisisnotano-writeclaim.',
            timing_scope='PublicTerminateGame/titlefixture, notcontroller-earnedGameOver. Observedold-owner NMI mayalso publisholdCHR whenReload1; it isnot anadmittedReload0counterexample.'),
        already_excluded=dict(previous_special_modes='GenuinepriorKamikaze/Celeste/Sonic/SuperSonic menusallreachordinaryJay/Steveprofile; no84/85leafNMIcoverage inferred.',
            HUD_pending='CapturedgenuinependingHUDisconsumed/cancelledduringtitle beforelateradmittedStart; no generic no-writeclaim forunbounded73ED.',
            power='Realserialfull-power toggle isretainedatactualpre-publisher withoutchangingmodeprofile; gameplaypowerinitialization isafterthemusicload.',
            rendering='EveryactualLoad entryhadMirror1E/Disable0/queue0/Reload0; later7751blankperiodicbehavior isqualifiedseparately bycandidateobserver.'),
        missing_safety_vs_runtime_gate='No definitecounterexample wasfoundinthisfinite initializedmatrix. Exactpublisherprofilechecks arediagnostic/runtimequalification predicates, notnewassemblyadmissionchecks. No mask waswidened andnoROMbytechanged.',
        remaining='Allpossiblelegitimatetitle/gameplayhistoriesareNOTclaimedclosed. Source-onlypublicTerminateGame isexplicit. ExistingstrictcandidateNMI/profile/SMC/upper/public-return andnativequalificationgates remainrequired; thisreceipt doesnotpromotethe22controls intoarbitrarytuples orproduction.')
    with patch.object(Store,'KEY',KEY):Store.save(path,q)
    after=json.loads(path.read_bytes());assert {k:H(compact(v))for k,v in after.items()if k!=KEY}==frozen
    print('ADMISSION_PRACTICAL_HISTORIES',len(rows),H(compact(q)),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
