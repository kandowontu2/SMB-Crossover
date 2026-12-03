"""Bind empty-proxy native controls to the verified c128 parent and source.

The record checks retain the side-route qualifier's exact pair, path, hash
and provenance requirements. The 53-byte change does not touch turtle
rendering or its previously qualified clipping paths; no new clipping run
is inferred here. This component has 25 private and 25 Downloads groups.
"""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path

import qualify_wwf_side_native_1203 as Parent

ROOT = Parent.ROOT
NAMES, OCCUPIED = Parent.NAMES, Parent.OCCUPIED
PARENT_QA = ROOT/'docs/qa/shared-wwf-side-current-native-1203.json'
PARENT_QA_SHA = '66f518c78a12155faa0c73f2c4355500034c0dc8130935097e507e5932f86620'
PARENT_SOURCE = ROOT/'docs/qa/shared-wwf-side-source-1203.json'
BASELINE = ROOT/'docs/qa/shared-wwf-side-downloads-native-1203.ndjson'
DOWNLOADS = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
ADAPTER = 'tools/audit/run_wwf_proxy_native_1203.py'
COMPONENT = 'tools/audit/compose_shared_wwf_proxy_current_1203.py'
H = lambda data: sha256(data).hexdigest()


def merge(bindings, incoming):
    for name, digest in incoming.items():
        assert name not in bindings or bindings[name] == digest, ('Conflicting source pin', name)
        assert H((ROOT/name).read_bytes()) == digest, ('Current source pin', name)
        bindings[name] = digest


def read(path, proof, proof_path, downloads=False):
    raw = path.read_bytes()
    assert raw.endswith(b'\n'), 'Incomplete final record'
    rows = [json.loads(line) for line in raw.splitlines()]
    bindings, cases, errors = {}, {}, []
    header = None
    ended, adapter = True, False
    for row in rows:
        kind = row['kind']
        if kind == 'adapter':
            assert ended and not adapter
            assert row['adapter'] == Path(ADAPTER).name
            merge(bindings, {ADAPTER: row['adapter_SHA256'], COMPONENT: row['component_SHA256']})
            adapter = True
        elif kind == 'begin':
            assert adapter and ended
            adapter, ended = False, False
            header, count, run_cases = row, 0, Counter()
            assert not row['baseline'] and row['Downloads'] == downloads
            assert row['phase'] in ('openings', 'occupied')
            assert row['characters'] and len(row['characters']) == len(set(row['characters']))
            allowed = NAMES if row['phase'] == 'openings' else OCCUPIED
            assert set(row['characters']) <= set(allowed)
            assert row['parent_SHA256'] == proof['candidate_SHA256' if downloads else 'parent_SHA256']
            assert row['image_SHA256'] == proof['candidate_SHA256']
            assert Path(row['proof']).resolve() == proof_path.resolve()
            assert row['proof_SHA256'] == H(proof_path.read_bytes())
            merge(bindings, row['sources'])
        elif kind == 'native_result':
            assert header and not ended and row['phase'] == header['phase']
            count += 1
            assert row['index'] == count
            receipt = row['receipt']
            assert H(json.dumps(receipt, sort_keys=True).encode()) == row['receipt_SHA256']
            assert row['passed'] and receipt['passed'] and not row['images'] and not row['outputs_written']
            name, digest = receipt['character'], row['ROM_SHA256']
            assert name in header['characters'] and digest == receipt['ROM_SHA256']
            key = digest, name
            run_cases[key] += 1
            assert run_cases[key] == 1, ('Duplicate native cohort', key)
            if digest != proof['candidate_SHA256']:
                assert not downloads and row['phase'] == 'occupied' and digest == proof['parent_SHA256']
                assert Path(row['launch_path']).resolve() == DOWNLOADS.resolve()
                continue
            expected = DOWNLOADS if downloads else ROOT/'build/smb2-flag-native-1113/candidate.nes'
            assert Path(row['launch_path']).resolve() == expected.resolve()
            label = row['phase']+'/'+name
            assert label not in cases
            cases[label] = row
        elif kind == 'end':
            assert header and not ended and row['phase'] == header['phase']
            assert row['native_results'] == count
            ended = True
            if row['passed']:
                images = {proof['candidate_SHA256']}
                if header['phase'] == 'occupied' and not downloads:
                    images.add(proof['parent_SHA256'])
                assert set(run_cases) == {(digest, name) for digest in images for name in header['characters']}
                assert count == len(images)*len(header['characters'])
            else:
                assert row['error'].startswith("CalledProcessError(1, ['powershell'")
                assert 'Get-CimInstance Win32_Process' in row['error']
                errors.append(row)
        else:
            raise AssertionError(('Unknown journal record', kind))
    expected = {'openings/'+n for n in NAMES} | {'occupied/'+n for n in OCCUPIED}
    assert set(cases) == expected and ended and not adapter
    assert rows[-1]['kind'] == 'end' and rows[-1]['passed']
    return cases, bindings, errors


def qualify(proof_path, private_path, downloads_path=None):
    proof = json.loads(proof_path.read_text())
    assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
    assert H(PARENT_QA.read_bytes()) == PARENT_QA_SHA
    parent_qa = json.loads(PARENT_QA.read_text())
    assert parent_qa['actual_Downloads_verified'] and proof['parent_SHA256'] == parent_qa['candidate_SHA256']
    baseline_proof = json.loads(PARENT_SOURCE.read_text())
    before, parent_journal_bindings, parent_errors = Parent.read(BASELINE, baseline_proof, PARENT_SOURCE, True)
    assert not parent_errors
    assert {x['name'] for x in parent_qa['checks'] if not x['name'].startswith('Downloads/')} >= set(before)
    for name, row in before.items():
        matching = next(x for x in parent_qa['checks'] if x['name'] == name)
        assert (row['receipt_SHA256'], row['script_SHA256']) == (matching['receipt_SHA256'], matching['script_SHA256'])
    private, current_bindings, errors = read(private_path, proof, proof_path)
    bindings = {}
    for group in (parent_qa['bindings'], proof['bindings'], parent_journal_bindings, current_bindings):
        merge(bindings, group)
    checks = [dict(name=n, passed=True, receipt_SHA256=r['receipt_SHA256'], script_SHA256=r['script_SHA256']) for n, r in private.items()]
    if downloads_path:
        actual, actual_bindings, actual_errors = read(downloads_path, proof, proof_path, True)
        merge(bindings, actual_bindings)
        for name, row in actual.items():
            assert (row['receipt_SHA256'], row['script_SHA256']) == (private[name]['receipt_SHA256'], private[name]['script_SHA256']), name
            checks.append(dict(name='Downloads/'+name, passed=True, receipt_SHA256=row['receipt_SHA256']))
        errors.extend(actual_errors)
    costs = []
    for name in NAMES:
        a, b = before['openings/'+name]['receipt'], private['openings/'+name]['receipt']
        costs.append(dict(character=name, lag_NMI=[a['native_lag_NMI'], b['native_lag_NMI']],
            cycles_saved_per_update={p: a['inclusive_Main_costs'][p]['cycles']/a['inclusive_Main_costs'][p]['calls']
                - b['inclusive_Main_costs'][p]['cycles']/b['inclusive_Main_costs'][p]['calls'] for p in ('idle', 'right')}))
    for path in (PARENT_QA, PARENT_SOURCE, BASELINE, proof_path, private_path, Path(__file__).resolve(), *((downloads_path,) if downloads_path else ())):
        merge(bindings, {path.resolve().relative_to(ROOT).as_posix(): H(path.read_bytes())})
    assert len(checks) == (50 if downloads_path else 25)
    return dict(passed=True, Mesen=True, source_CPU_only=False, private_qualification_complete=True,
        actual_Downloads_verified=bool(downloads_path), downloads_verification_pending=not bool(downloads_path),
        parent_SHA256=proof['parent_SHA256'], candidate_SHA256=proof['candidate_SHA256'],
        source_proof=proof_path.resolve().relative_to(ROOT).as_posix(), source_proof_SHA256=H(proof_path.read_bytes()),
        bindings=bindings, checks=checks, opening_cost_comparisons=costs, external_guard_interruptions=errors,
        scope='Sixteen Easy1-1 opening identities and nine natural-Goomba controls, private and actual Downloads. Parent c128 baseline reuses its verified actual receipts. No full-stage/all-roster/all-powerup/lag-free claim.',
        captures=0, videos=0, extra_ROM_files=0, releases=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proof', required=True, type=Path)
    parser.add_argument('--journal', required=True, type=Path)
    parser.add_argument('--downloads-journal', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    result = qualify(args.proof, args.journal, args.downloads_journal)
    args.out.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, SHA256=H(args.out.read_bytes()), checks=len(result['checks']), Downloads=result['actual_Downloads_verified'])), flush=True)
