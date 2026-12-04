"""Bind frame-cache native comparisons to exact source and Downloads bytes."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import compose_shared_ff_frame_cache_1203 as C
import qualify_wwf_proxy_native_1203 as Parse

ROOT = C.ROOT
NAMES = ('FF FIGHTER', 'FF WHITE MAGE', 'FF BLACK MAGE', 'FF THIEF',
         'MARIO', 'MINI MARIO', 'SAMUS ARAN', 'ROGUE DAWN')
OCCUPIED = NAMES[:4]
ADAPTER = 'tools/audit/run_shared_ff_frame_cache_native_1203.py'
COMPONENT = 'tools/audit/compose_shared_ff_frame_cache_1203.py'
PARENT_QA = ROOT / 'docs/qa/shared-routes-current-native-1203.json'
BASELINES = (
    ('openings', NAMES, ROOT / 'docs/qa/shared-ff-frame-cache-parent-openings-1203.ndjson',
     '7675904d1e7888f7a6a67109e651df6cbba40175e9d3c4abbebacdd9deb62b59'),
    ('occupied', OCCUPIED, ROOT / 'docs/qa/shared-ff-frame-cache-parent-enemies-1203.ndjson',
     'acb611f390cf5aac6d0a29c218623d81b813e89bfca2ac07f1db7d7cd521bd9e'))
H = lambda q: sha256(q).hexdigest()
merge = Parse.merge


def baseline(bindings):
    found = {}
    for phase, names, path, digest in BASELINES:
        blob = path.read_bytes()
        assert H(blob) == digest and blob.endswith(b'\n')
        rows = [json.loads(line) for line in blob.splitlines()]
        assert len(rows) == len(names) + 3
        adapter, begin = rows[:2]
        assert adapter['kind'] == 'adapter' and adapter['adapter'] == Path(ADAPTER).name
        merge(bindings, {ADAPTER: adapter['adapter_SHA256'], COMPONENT: adapter['component_SHA256']})
        assert begin['kind'] == 'begin' and begin['phase'] == phase
        assert begin['baseline'] and not begin['Downloads'] and begin['proof'] is None
        assert begin['parent_SHA256'] == begin['image_SHA256'] == C.PARENT
        assert tuple(begin['characters']) == names
        merge(bindings, begin['sources'])
        for i, row in enumerate(rows[2:-1], 1):
            assert row['kind'] == 'native_result' and row['phase'] == phase and row['index'] == i
            receipt = row['receipt']
            name = receipt['character']
            label = phase + '/' + name
            assert name in names and label not in found
            assert row['passed'] and receipt['passed'] and not row['images'] and not row['outputs_written']
            assert row['ROM_SHA256'] == receipt['ROM_SHA256'] == C.PARENT
            assert row['receipt_SHA256'] == H(json.dumps(receipt, sort_keys=True).encode())
            assert Path(row['launch_path']).resolve() == Parse.DOWNLOADS.resolve()
            found[label] = row
        end = rows[-1]
        assert end['kind'] == 'end' and end['phase'] == phase and end['passed']
        assert end['native_results'] == len(names)
        merge(bindings, {path.relative_to(ROOT).as_posix(): digest})
    assert set(found) == {'openings/' + n for n in NAMES} | {'occupied/' + n for n in OCCUPIED}
    return found


def qualify(proof_path, private_path, downloads_path=None):
    proof = json.loads(proof_path.read_text(encoding='utf-8'))
    assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
    assert proof['parent_SHA256'] == C.PARENT and proof['candidate_SHA256'] == C.CANDIDATE
    parent = json.loads(PARENT_QA.read_text(encoding='utf-8'))
    assert parent['passed'] and parent['actual_Downloads_verified'] and parent['candidate_SHA256'] == C.PARENT
    bindings = {}
    merge(bindings, parent['bindings'])
    merge(bindings, proof['bindings'])
    before = baseline(bindings)
    with ExitStack() as scopes:
        for name, value in dict(NAMES=NAMES, OCCUPIED=OCCUPIED, ADAPTER=ADAPTER, COMPONENT=COMPONENT).items():
            scopes.enter_context(patch.object(Parse, name, value))
        private, pins, errors = Parse.read(private_path, proof, proof_path)
        assert not errors
        merge(bindings, pins)
        checks = [dict(name=name, passed=True, receipt_SHA256=row['receipt_SHA256'],
                       script_SHA256=row['script_SHA256']) for name, row in private.items()]
        if downloads_path:
            actual, pins, errors = Parse.read(downloads_path, proof, proof_path, True)
            assert not errors
            merge(bindings, pins)
            for name, row in actual.items():
                assert (row['receipt_SHA256'], row['script_SHA256']) == (
                    private[name]['receipt_SHA256'], private[name]['script_SHA256']), name
                checks.append(dict(name='Downloads/' + name, passed=True, receipt_SHA256=row['receipt_SHA256']))
    costs = []
    for name in NAMES:
        a, b = before['openings/' + name]['receipt'], private['openings/' + name]['receipt']
        costs.append(dict(character=name, lag_NMI=[a['native_lag_NMI'], b['native_lag_NMI']],
            physical_frames=[a['inclusive_video_frames'], b['inclusive_video_frames']],
            cycles_saved_per_update={phase:
                a['inclusive_Main_costs'][phase]['cycles'] / a['inclusive_Main_costs'][phase]['calls'] -
                b['inclusive_Main_costs'][phase]['cycles'] / b['inclusive_Main_costs'][phase]['calls']
                for phase in ('idle', 'right')}))
    for path in (proof_path, private_path, PARENT_QA, Path(__file__), Path(Parse.__file__),
                 *((downloads_path,) if downloads_path else ())):
        merge(bindings, {path.resolve().relative_to(ROOT).as_posix(): H(path.read_bytes())})
    return dict(passed=True, Mesen=True, source_CPU_only=False, parent_SHA256=C.PARENT,
        candidate_SHA256=C.CANDIDATE, private_qualification_complete=True,
        actual_Downloads_verified=bool(downloads_path), downloads_verification_pending=not bool(downloads_path),
        source_receipt_SHA256=H(proof_path.read_bytes()), bindings=bindings, checks=checks,
        opening_cost_comparisons=costs, captures=0, videos=0, extra_ROM_files=0, backups=0, releases=0,
        scope='Eight Easy1-1 natural opening identities and four FF natural-Goomba controls; matching private and actual Downloads required for final. No full-stage, all-roster, all-powerup or lag-free claim.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proof', type=Path, required=True)
    parser.add_argument('--journal', type=Path, required=True)
    parser.add_argument('--downloads-journal', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.proof, args.journal, args.downloads_journal)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, SHA256=H(args.out.read_bytes()), checks=len(result['checks']),
                         Downloads=result['actual_Downloads_verified'], costs=result['opening_cost_comparisons'])), flush=True)
