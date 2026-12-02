"""Validate one compact metadata native journal and write one aggregate receipt.

No emulator, ROM write or install. Source and result bindings are checked
against actual files. Whole-roster/stage/powerup completion is not inferred.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'docs/qa/shared-collision-metadata-source-1202.json'
SOURCE_SHA = '70b40cba45954659010af52d1c8008bcec4f70a1f2e24963dff5717e7ef839ea'
PARENT_QA = ROOT/'docs/qa/shared-empty-sfx-current-native-1202.json'
OPENINGS = ROOT/'docs/qa/audio-current-private-openings-1202.json'
BASELINES = ROOT/'docs/qa/shared-collision-metadata-parent-baselines-1202.ndjson'
NAMES = ('SONIC','SUPER SONIC','FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF',
    'HULK HOGAN','PRINCE PERSIA','DONKEY KONG JR','SHINOBI','GETSU FUMA','EXCITEBIKE',
    'BUB','MARIO','SAMUS ARAN','BASS','ROGUE DAWN','MINI MARIO','KIRBY','CHIP',
    'LITTLE MAC','MIKE JONES','SMB3 MARIO','VIC VIPER','LEONARDO','ROLL')
H = lambda data: sha256(data).hexdigest()


def read_journal(path, candidate, parent, downloads=False):
    raw = path.read_bytes()
    assert raw.endswith(b'\n'), 'An unfinished final journal line is not evidence'
    rows = [json.loads(line) for line in raw.splitlines()]
    header, selected, errors, sources = None, {}, [], {}
    for row in rows:
        if row['kind'] == 'begin':
            header = row
            assert header['image_SHA256'] == candidate
            assert header['Downloads'] == downloads and not header['baseline']
            assert header['parent_SHA256'] == (candidate if downloads else parent)
            assert header['proof_SHA256'] == SOURCE_SHA
            for name, digest in header['sources'].items():
                assert name not in sources or sources[name] == digest
                assert H((ROOT/name).read_bytes()) == digest, ('Native source changed', name)
                sources[name] = digest
        elif row['kind'] == 'native_result':
            assert header and row['phase'] == header['phase']
            if row['ROM_SHA256'] != candidate:
                continue  # Occupied private runner also records the unchanged parent.
            assert row['passed'] and row['receipt']['passed'], row
            launch = Path(row['launch_path']).resolve()
            expected_launch = (Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
                if downloads else ROOT/'build/smb2-flag-native-1113/candidate.nes')
            assert launch == expected_launch.resolve(), ('Actual launch context', launch)
            assert not row['images'] and row['outputs_written'] == 0
            assert row['receipt']['ROM_SHA256'] == candidate
            phase, receipt = row['phase'], row['receipt']
            if phase == 'prince':
                name = header['reused_Prince_tests'][row['index']-1]
            elif phase == 'sonic':
                name = receipt['form']
            else:
                name = receipt['character']
            key = phase+'/'+name
            assert key not in selected, ('Repeated candidate result needs explicit review', key)
            selected[key] = row
        elif row['kind'] == 'end' and not row['passed']:
            errors.append(row)
    expected = ({'openings/'+name for name in NAMES}
        | {'sonic/sonic','sonic/super'}
        | {'prince/'+name for name in ('walk-only-both','fourth-unarmed','floating-brick-right','floating-brick-left')}
        | {'occupied/MARIO','occupied/MINI MARIO'})
    assert set(selected) == expected, ('Native coverage', sorted(expected-set(selected)), sorted(set(selected)-expected))
    assert rows[-1]['kind'] == 'end' and rows[-1]['passed']
    for error in errors:
        assert error['error'].startswith("CalledProcessError(1, ['powershell'") and 'Get-CimInstance Win32_Process' in error['error'], ('Unresolved non-environment failure',error)
    return selected, errors, sources


def qualify(journal, downloads_journal=None):
    assert H(SOURCE.read_bytes()) == SOURCE_SHA
    proof = json.loads(SOURCE.read_text())
    assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
    candidate = proof['candidate_SHA256']
    private, errors, native_sources = read_journal(journal, candidate, proof['parent_SHA256'])
    bindings = json.loads(PARENT_QA.read_text())['bindings'] | proof['bindings'] | native_sources
    for path in (SOURCE,PARENT_QA,OPENINGS,BASELINES,journal,Path(__file__)):
        bindings[str(path.resolve().relative_to(ROOT)).replace('\\','/')] = H(path.read_bytes())
    assert all(H((ROOT/name).read_bytes()) == digest for name,digest in bindings.items())
    costs=[]
    for baseline in json.loads(OPENINGS.read_text())['openings']:
        name=baseline['character'];current=private['openings/'+name]['receipt']
        assert baseline['ROM']==proof['parent_SHA256']
        old=baseline['cadence']
        costs.append(dict(character=name,native_lag_NMI=[old['native_lag_NMI'],current['native_lag_NMI']],
            cycles_saved_per_update={phase:old['inclusive_Main_costs'][phase]['cycles']/old['inclusive_Main_costs'][phase]['calls']
                -current['inclusive_Main_costs'][phase]['cycles']/current['inclusive_Main_costs'][phase]['calls']
                for phase in ('idle','right')}))
    checks=[dict(name=key,passed=True,receipt_SHA256=row['receipt_SHA256'],script_SHA256=row['script_SHA256'])
        for key,row in private.items()]
    delivered=False
    if downloads_journal:
        actual, actual_errors, actual_sources = read_journal(downloads_journal,candidate,proof['parent_SHA256'],True)
        assert actual_sources == native_sources
        for key,row in actual.items():
            assert row['receipt_SHA256']==private[key]['receipt_SHA256'], ('Actual Downloads differs',key)
            assert row['script_SHA256']==private[key]['script_SHA256']
            checks.append(dict(name='Downloads/'+key,passed=True,receipt_SHA256=row['receipt_SHA256']))
        errors.extend(actual_errors)
        bindings[str(downloads_journal.resolve().relative_to(ROOT)).replace('\\','/')]=H(downloads_journal.read_bytes())
        delivered=True
    return dict(passed=True,Mesen=True,source_CPU_only=False,private_qualification_complete=True,
        actual_Downloads_verified=delivered,downloads_verification_pending=not delivered,
        parent_SHA256=proof['parent_SHA256'],candidate_SHA256=candidate,
        source_proof=str(SOURCE.relative_to(ROOT)).replace('\\','/'),source_proof_SHA256=SOURCE_SHA,
        bindings=bindings,checks=checks,opening_cost_comparisons=costs,
        external_guard_interruptions=errors,
        private_journal=str(journal.resolve().relative_to(ROOT)).replace('\\','/'),
        actual_Downloads_journal=str(downloads_journal.resolve().relative_to(ROOT)).replace('\\','/') if downloads_journal else None,
        scope='26 Easy1-1 openings (Vic32Main; Prince/Hogan96; others64), both Sonic forms through1-1/flag/castle and25grounded1-2returns, four Prince terrain routes and Mario/Mini natural-Goomba controls. No all101/full-powerup/full-campaign or lag-free claim.',
        captures=0,videos=0,extra_ROM_files=0,releases=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--journal',required=True,type=Path)
    parser.add_argument('--downloads-journal',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    result=qualify(args.journal,args.downloads_journal)
    args.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,SHA256=H(args.out.read_bytes()),checks=len(result['checks']),
        actual_Downloads_verified=result['actual_Downloads_verified'])),flush=True)
