"""Bind the scoped WWF-side native results to source proof and real launch paths."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import qualify_wwf_side_clips_1203 as Clips

ROOT=Path(__file__).resolve().parents[2]
BASELINE=ROOT/'docs/qa/shared-wwf-side-parent-baselines-1203.ndjson'
PARENT_QA=ROOT/'docs/qa/shared-parser-current-native-1203.json'
NAMES=('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE',
    'ANDRE THE GIANT','LEONARDO','RAPHAEL','MICHELANGELO','DONATELLO',
    'MARIO','MINI MARIO','BASS','SONIC','FF FIGHTER','PRINCE PERSIA')
OCCUPIED=NAMES[:6]+NAMES[10:13]
H=lambda data:sha256(data).hexdigest()


def read(path,proof,proof_path,downloads=False):
    raw=path.read_bytes();assert raw.endswith(b'\n'),'Incomplete final record'
    rows=[json.loads(line)for line in raw.splitlines()]
    header=None;cases={};bindings={};errors=[];adapter=False;ended=True;count=0;seen=set();run_cases=set()
    for row in rows:
        if row['kind']=='adapter':
            assert ended
            name=row['adapter'];assert name=='run_wwf_side_native_1203.py'
            bindings['tools/audit/'+name]=row['adapter_SHA256']
            assert H((ROOT/'tools/audit'/name).read_bytes())==row['adapter_SHA256']
            assert H((ROOT/'tools/audit/compose_shared_wwf_side_current_1203.py').read_bytes())==row['component_SHA256']
            adapter=True
        elif row['kind']=='begin':
            assert adapter and ended
            adapter=False;ended=False;count=0;seen=set();run_cases=set()
            header=row;assert not row['baseline']and row['Downloads']==downloads
            assert row['phase']in('openings','occupied')and len(row['characters'])==len(set(row['characters']))
            assert row['parent_SHA256']==(proof['candidate_SHA256']if downloads else proof['parent_SHA256'])
            assert row['image_SHA256']==proof['candidate_SHA256']
            assert Path(row['proof']).resolve()==proof_path.resolve()
            assert row['proof_SHA256']==H(proof_path.read_bytes())
            for name,digest in row['sources'].items():
                assert name not in bindings or bindings[name]==digest
                assert H((ROOT/name).read_bytes())==digest
                bindings[name]=digest
        elif row['kind']=='native_result':
            assert header and not ended and row['phase']==header['phase']
            count+=1;assert row['index']==count
            assert H(json.dumps(row['receipt'],sort_keys=True).encode())==row['receipt_SHA256'],'Receipt content/hash mismatch'
            assert row['passed']and row['receipt']['passed']and not row['images']and not row['outputs_written']
            assert row['receipt']['character']in header['characters'];seen.add(row['receipt']['character'])
            assert row['receipt']['ROM_SHA256']==row['ROM_SHA256']
            run_key=(row['ROM_SHA256'],row['receipt']['character'])
            assert run_key not in run_cases,('Duplicate native cohort',run_key)
            run_cases.add(run_key)
            if row['ROM_SHA256']!=proof['candidate_SHA256']:
                assert not downloads and row['phase']=='occupied'and row['ROM_SHA256']==proof['parent_SHA256']
                assert Path(row['launch_path']).resolve()==Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').resolve()
                continue
            expected=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')if downloads else ROOT/'build/smb2-flag-native-1113/candidate.nes'
            assert Path(row['launch_path']).resolve()==expected.resolve()
            key=row['phase']+'/'+row['receipt']['character'];assert key not in cases,key
            cases[key]=row
        elif row['kind']=='end':
            assert header and not ended and row['phase']==header['phase']and row['native_results']==count
            ended=True
            if row['passed']:
                assert seen==set(header['characters'])
                assert count==len(header['characters'])*(2 if header['phase']=='occupied'and not downloads else 1)
                images={proof['candidate_SHA256']}
                if header['phase']=='occupied'and not downloads:images.add(proof['parent_SHA256'])
                assert run_cases=={(digest,name)for digest in images for name in header['characters']}
            else:
                assert 'Get-CimInstance Win32_Process'in row['error']and row['error'].startswith("CalledProcessError(1, ['powershell'")
                errors.append(row)
        else:
            raise AssertionError(('Unknown native journal record',row['kind']))
    expected={'openings/'+n for n in NAMES}|{'occupied/'+n for n in OCCUPIED}
    assert set(cases)==expected,sorted(expected-set(cases))
    assert rows[-1]['kind']=='end'and rows[-1]['passed']
    return cases,bindings,errors


def baseline_receipts(parent):
    rows=[json.loads(line)for line in BASELINE.read_bytes().splitlines()]
    assert len(rows)==len(NAMES)+3 and rows[0]['kind']=='adapter'and rows[1]['kind']=='begin'
    header=rows[1]
    assert header['baseline']and not header['Downloads']and header['phase']=='openings'
    assert header['parent_SHA256']==header['image_SHA256']==parent
    assert tuple(header['characters'])==NAMES
    before={}
    for index,row in enumerate(rows[2:-1],1):
        assert row['kind']=='native_result'and row['phase']=='openings'and row['index']==index
        assert row['passed']and row['receipt']['passed']and not row['images']and not row['outputs_written']
        assert row['ROM_SHA256']==row['receipt']['ROM_SHA256']==parent
        assert H(json.dumps(row['receipt'],sort_keys=True).encode())==row['receipt_SHA256']
        assert Path(row['launch_path']).resolve()==Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').resolve()
        name=row['receipt']['character'];assert name in NAMES and name not in before
        before[name]=row['receipt']
    assert rows[-1]['kind']=='end'and rows[-1]['phase']=='openings'and rows[-1]['passed']and rows[-1]['native_results']==len(NAMES)
    assert set(before)==set(NAMES)
    return before


def baseline_bindings():
    rows=[json.loads(line)for line in BASELINE.read_bytes().splitlines()]
    adapter,header=rows[:2]
    assert adapter['kind']=='adapter'and header['kind']=='begin'
    assert adapter['adapter']=='run_wwf_side_parent_baseline_1203.py'
    result=dict(header['sources'])
    result['tools/audit/'+adapter['adapter']]=adapter['adapter_SHA256']
    component='tools/audit/compose_shared_parser_current_1203.py'
    assert result[component]==adapter['component_SHA256']
    assert all(H((ROOT/name).read_bytes())==digest for name,digest in result.items())
    return result


def qualify(proof_path,private_path,private_clips_path,downloads_path=None,downloads_clips_path=None):
    proof=json.loads(proof_path.read_text());assert proof['passed']and proof['source_CPU_only']and not proof['Mesen']
    private,bindings,errors=read(private_path,proof,proof_path)
    source_bindings=proof.get('bindings',proof.get('source_SHA256'))
    assert source_bindings
    journal_bindings=bindings;bindings={}
    for source in(json.loads(PARENT_QA.read_text())['bindings'],source_bindings,journal_bindings):
        for name,digest in source.items():
            assert name not in bindings or bindings[name]==digest,('Conflicting source binding',name)
            bindings[name]=digest
    before=baseline_receipts(proof['parent_SHA256'])
    for name,digest in baseline_bindings().items():
        assert name not in bindings or bindings[name]==digest
        bindings[name]=digest
    costs=[]
    for name in NAMES:
        a=before[name];b=private['openings/'+name]['receipt']
        assert a['ROM_SHA256']==proof['parent_SHA256']
        costs.append(dict(character=name,lag_NMI=[a['native_lag_NMI'],b['native_lag_NMI']],
            cycles_saved_per_update={p:a['inclusive_Main_costs'][p]['cycles']/a['inclusive_Main_costs'][p]['calls']
                -b['inclusive_Main_costs'][p]['cycles']/b['inclusive_Main_costs'][p]['calls']for p in('idle','right')}))
    checks=[dict(name=n,passed=True,receipt_SHA256=r['receipt_SHA256'],script_SHA256=r['script_SHA256'])for n,r in private.items()]
    if downloads_path:
        actual,actual_bindings,actual_errors=read(downloads_path,proof,proof_path,True)
        assert all(bindings.get(k)==v for k,v in actual_bindings.items())
        for name,row in actual.items():
            assert(row['receipt_SHA256'],row['script_SHA256'])==(private[name]['receipt_SHA256'],private[name]['script_SHA256']),name
            checks.append(dict(name='Downloads/'+name,passed=True,receipt_SHA256=row['receipt_SHA256']))
        errors.extend(actual_errors)
    assert bool(downloads_path) == bool(downloads_clips_path)
    clip_checks,clip_bindings,clip_costs=Clips.qualify(proof,proof_path,private_clips_path,downloads_clips_path)
    for name,digest in clip_bindings.items():
        assert name not in bindings or bindings[name]==digest
        bindings[name]=digest
    checks.extend(clip_checks)
    for path in(proof_path,private_path,BASELINE,PARENT_QA,Path(__file__),*((downloads_path,)if downloads_path else())):
        bindings[str(path.resolve().relative_to(ROOT)).replace('\\','/')]=H(path.read_bytes())
    assert all(H((ROOT/name).read_bytes())==digest for name,digest in bindings.items())
    return dict(passed=True,Mesen=True,source_CPU_only=False,private_qualification_complete=True,
        actual_Downloads_verified=bool(downloads_path),downloads_verification_pending=not bool(downloads_path),
        parent_SHA256=proof['parent_SHA256'],candidate_SHA256=proof['candidate_SHA256'],
        source_proof=str(proof_path.resolve().relative_to(ROOT)).replace('\\','/'),source_proof_SHA256=H(proof_path.read_bytes()),
        bindings=bindings,checks=checks,opening_cost_comparisons=costs,external_guard_interruptions=errors,
        turtle_clipping_comparisons=clip_costs,
        scope='Sixteen Easy1-1 natural opening identities, nine natural-Goomba controls across all six wrestlers plus Mario/Mini/Bass, and four controller-only turtle weapon clipping controls with mapped primary-Legacy witnesses. No full1-1/all101/all-powerup/lag-free claim.',
        captures=0,videos=0,extra_ROM_files=0,releases=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proof',required=True,type=Path)
    parser.add_argument('--journal',required=True,type=Path)
    parser.add_argument('--downloads-journal',type=Path)
    parser.add_argument('--clips-journal',required=True,type=Path)
    parser.add_argument('--downloads-clips-journal',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args();result=qualify(args.proof,args.journal,args.clips_journal,args.downloads_journal,args.downloads_clips_journal)
    args.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,SHA256=H(args.out.read_bytes()),checks=len(result['checks']),Downloads=result['actual_Downloads_verified'])),flush=True)
