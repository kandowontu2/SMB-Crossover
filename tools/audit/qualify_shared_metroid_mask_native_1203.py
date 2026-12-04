"""Bind four native controls to the exact selector source and installed parent."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import compose_shared_metroid_mask_selector_v2_1203 as C
import qualify_wwf_proxy_native_1203 as Parse

ROOT = C.ROOT
H = lambda raw: sha256(raw).hexdigest()
NAMES = ('ROGUE DAWN', 'SAMUS ARAN', 'MARIO', 'MINI MARIO')
ADAPTER = 'tools/audit/run_shared_metroid_mask_native_1203.py'
COMPONENT = 'tools/audit/compose_shared_metroid_mask_selector_v2_1203.py'
PARENT_QA = ROOT / 'docs/qa/shared-ff-frame-cache-native-1203.json'
PARENT_PROOF = ROOT / 'docs/qa/shared-ff-frame-cache-source-1203.json'
BASELINE = ROOT / 'docs/qa/shared-ff-frame-cache-downloads-native-1203.ndjson'


def settings(names, occupied, adapter, component):
    scope = ExitStack()
    for name, value in dict(NAMES=names, OCCUPIED=occupied, ADAPTER=adapter, COMPONENT=component).items():
        scope.enter_context(patch.object(Parse, name, value))
    return scope


def qualify(proof_path, private_path, downloads_path=None):
    parent = json.loads(PARENT_QA.read_bytes())
    assert H(PARENT_QA.read_bytes()) == 'f1c0e803d404ae243941e171d54094c1774ab04c4389c12c047901016207a84a'
    assert parent['passed'] and parent['actual_Downloads_verified']
    assert parent['candidate_SHA256'] == C.PARENT
    previous_source = json.loads(PARENT_PROOF.read_bytes())
    assert previous_source['passed'] and previous_source['candidate_SHA256'] == C.PARENT
    bindings = {}
    Parse.merge(bindings, parent['bindings'])
    with settings(('FF FIGHTER', 'FF WHITE MAGE', 'FF BLACK MAGE', 'FF THIEF',
                   'MARIO', 'MINI MARIO', 'SAMUS ARAN', 'ROGUE DAWN'),
                  ('FF FIGHTER', 'FF WHITE MAGE', 'FF BLACK MAGE', 'FF THIEF'),
                  'tools/audit/run_shared_ff_frame_cache_native_1203.py',
                  'tools/audit/compose_shared_ff_frame_cache_1203.py'):
        before, pins, errors = Parse.read(BASELINE, previous_source, PARENT_PROOF, True)
        assert not errors
        Parse.merge(bindings, pins)
    parent_checks = {r['name']: r for r in parent['checks']}
    for name, row in before.items():
        assert row['receipt_SHA256'] == parent_checks['Downloads/' + name]['receipt_SHA256']
        assert (row['receipt_SHA256'], row['script_SHA256']) == (
            parent_checks[name]['receipt_SHA256'], parent_checks[name]['script_SHA256'])

    proof = json.loads(proof_path.read_bytes())
    assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
    assert proof['parent_SHA256'] == C.PARENT and proof['candidate_SHA256'] == C.CANDIDATE
    Parse.merge(bindings, proof['bindings'])
    with settings(NAMES, (), ADAPTER, COMPONENT):
        private, pins, errors = Parse.read(private_path, proof, proof_path)
        assert not errors
        Parse.merge(bindings, pins)
        checks = [dict(name=name, passed=True, receipt_SHA256=r['receipt_SHA256'],
                       script_SHA256=r['script_SHA256']) for name, r in private.items()]
        if downloads_path:
            actual, pins, errors = Parse.read(downloads_path, proof, proof_path, True)
            assert not errors
            Parse.merge(bindings, pins)
            for name, row in actual.items():
                assert (row['receipt_SHA256'], row['script_SHA256']) == (
                    private[name]['receipt_SHA256'], private[name]['script_SHA256']), name
                checks.append(dict(name='Downloads/' + name, passed=True,
                                   receipt_SHA256=row['receipt_SHA256']))
    costs = []
    for name in NAMES:
        a, b = before['openings/' + name]['receipt'], private['openings/' + name]['receipt']
        costs.append(dict(character=name, lag_NMI=[a['native_lag_NMI'], b['native_lag_NMI']],
            physical_frames=[a['inclusive_video_frames'], b['inclusive_video_frames']],
            cycles_saved_per_update={phase:
                a['inclusive_Main_costs'][phase]['cycles'] / a['inclusive_Main_costs'][phase]['calls'] -
                b['inclusive_Main_costs'][phase]['cycles'] / b['inclusive_Main_costs'][phase]['calls']
                for phase in ('idle', 'right')}))
    for path in (PARENT_QA, PARENT_PROOF, BASELINE, proof_path, private_path,
                 Path(__file__), Path(Parse.__file__), *((downloads_path,) if downloads_path else ())):
        Parse.merge(bindings, {path.resolve().relative_to(ROOT).as_posix(): H(path.read_bytes())})
    assert len(checks) == (8 if downloads_path else 4)
    return dict(passed=True, Mesen=True, source_CPU_only=False,
        private_qualification_complete=True, actual_Downloads_verified=bool(downloads_path),
        downloads_verification_pending=not bool(downloads_path), parent_SHA256=C.PARENT,
        candidate_SHA256=C.CANDIDATE, source_receipt_SHA256=H(proof_path.read_bytes()),
        bindings=bindings, checks=checks, opening_cost_comparisons=costs,
        captures=0, videos=0, extra_ROM_files=0, backups=0, releases=0,
        scope='Four Easy 1-1 natural idle/walk openings: Rogue Dawn, Samus, Mario, Mini Mario. '
              'No native full-stage, weapon, all-roster, visual or lag-free claim.')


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
