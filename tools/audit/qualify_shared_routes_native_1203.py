"""Bind the joint routing candidate to parent, private and Downloads checks."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import compose_shared_routes_current_1203 as C
import qualify_wwf_scan_native_1203 as Prior

ROOT = Path(__file__).resolve().parents[2]
NAMES = ('SONIC', 'SUPER SONIC', 'PRINCE PERSIA', 'DONKEY KONG JR', 'BUB', 'EXCITEBIKE', 'GETSU FUMA',
         'FF FIGHTER', 'FF WHITE MAGE', 'FF BLACK MAGE', 'FF THIEF', 'RASH', 'ZITZ', 'HULK HOGAN',
         'MARIO', 'MINI MARIO', 'BASS', 'RYU HAYABUSA', 'THOMAS', 'CHIP', 'LEONARDO', 'LITTLE MAC')
OCCUPIED = ('FF FIGHTER', 'FF WHITE MAGE', 'FF BLACK MAGE', 'FF THIEF', 'MARIO', 'MINI MARIO',
            'BASS', 'HULK HOGAN')
BASELINE = ROOT / 'docs/qa/shared-routes-parent-baselines-1203.ndjson'
PARENT_QA = ROOT / 'docs/qa/shared-wwf-scan-current-native-1203.json'
ADAPTER = 'tools/audit/run_shared_routes_native_1203.py'
COMPONENT = 'tools/audit/compose_shared_routes_current_1203.py'
ATTEMPT = ROOT / 'docs/qa/shared-routes-private-unsupported-control-1203.ndjson'
ATTEMPT_SHA = '014964fcb6a83375e5e8aee3bfe21ebce2c52e8df5a494689027176f5ba4cfca'
H = lambda b: sha256(b).hexdigest()


def baseline(bindings):
    """Retain 17 valid runs before the controller-name lookup failed.

    The explicit failed-end record is limited to that prelaunch KeyError. It cannot excuse
    a failed emulator result, partial JSON line or unfinished later batch.
    """
    blob = BASELINE.read_bytes()
    assert blob.endswith(b'\n')
    rows = [json.loads(line) for line in blob.splitlines()]
    found, active, adapter, aborts, batches = {}, None, None, 0, 0
    for row in rows:
        kind = row['kind']
        if kind == 'adapter':
            assert active is None and adapter is None and batches < 2
            assert row['adapter'] == Path(ADAPTER).name
            Prior.merge(bindings, {ADAPTER: row['adapter_SHA256'], COMPONENT: row['component_SHA256']})
            adapter = row
        elif kind == 'begin':
            assert adapter is not None and active is None
            batches += 1
            assert row['baseline'] and not row['Downloads'] and row['phase'] == 'openings'
            assert row['proof'] is None and row['proof_SHA256'] is None
            assert row['parent_SHA256'] == row['image_SHA256'] == C.PARENT
            attempted = tuple('RYU' if name == 'RYU HAYABUSA' else name for name in NAMES)
            assert tuple(row['characters']) == (attempted if batches == 1 else NAMES[17:])
            Prior.merge(bindings, row['sources'])
            active = dict(begin=row, count=0)
        elif kind == 'native_result':
            assert active is not None and row['phase'] == 'openings'
            active['count'] += 1
            assert row['index'] == active['count']
            receipt = row['receipt']; name = receipt['character']
            assert name in NAMES and name in active['begin']['characters'] and name not in found
            assert row['passed'] and receipt['passed'] and not row['images'] and not row['outputs_written']
            assert row['ROM_SHA256'] == receipt['ROM_SHA256'] == C.PARENT
            assert row['receipt_SHA256'] == H(json.dumps(receipt, sort_keys=True).encode())
            assert Path(row['launch_path']).resolve() == Prior.Parse.DOWNLOADS.resolve()
            found[name] = row
        elif kind == 'end':
            assert active is not None and row['phase'] == 'openings'
            assert row['native_results'] == active['count']
            if row['passed']:
                assert batches == 2 and active['count'] == 5
                assert active['count'] == len(active['begin']['characters'])
            else:
                attempted = tuple('RYU' if name == 'RYU HAYABUSA' else name for name in NAMES)
                assert batches == 1 and aborts == 0 and active['count'] == 17
                assert tuple(active['begin']['characters']) == attempted
                assert row['error'] == "KeyError('RYU')" and set(found) == set(NAMES[:17])
                aborts += 1
            active = adapter = None
        else:
            raise AssertionError(('Unexpected baseline row', kind))
    assert active is None and adapter is None and set(found) == set(NAMES) and batches == 2 and aborts == 1
    return found


def qualify(proof_path, private_path, downloads_path=None):
    patches = dict(C=C, NAMES=NAMES, OCCUPIED=OCCUPIED, BASELINE=BASELINE,
                   PARENT_QA=PARENT_QA, ADAPTER=ADAPTER, COMPONENT=COMPONENT)
    with ExitStack() as context, patch.object(Prior.Baseline, 'baseline', baseline):
        for name, value in patches.items():
            context.enter_context(patch.object(Prior, name, value))
        result = Prior.qualify(proof_path, private_path, downloads_path)
    attempted = ATTEMPT.read_bytes()
    assert H(attempted) == ATTEMPT_SHA
    lines = attempted.splitlines(keepends=True)
    prefix = b''.join(lines[:25])
    opening = [json.loads(line) for line in lines[:25]]
    assert opening[0]['kind'] == 'adapter' and opening[1]['kind'] == 'begin'
    assert tuple(opening[1]['characters']) == NAMES and opening[1]['phase'] == 'openings'
    assert opening[-1]['kind'] == 'end' and opening[-1]['passed'] and opening[-1]['native_results'] == 22
    assert all(row['kind'] == 'native_result' and row['passed'] for row in opening[2:-1])
    assert private_path.read_bytes().startswith(prefix), 'Reuse only the complete passed batch byte-for-byte'
    failures = [json.loads(line) for line in lines if json.loads(line)['kind'] == 'native_result' and not json.loads(line)['passed']]
    assert len(failures) == 1 and failures[0]['phase'] == 'occupied'
    assert failures[0]['ROM_SHA256'] == C.PARENT and failures[0]['receipt']['character'] == 'SONIC'
    assert 'The authored Goomba stays visible and out of contact' in failures[0]['receipt']['reason']
    result['bindings'][ATTEMPT.relative_to(ROOT).as_posix()] = ATTEMPT_SHA
    result['reused_complete_opening_batch'] = dict(source=ATTEMPT.relative_to(ROOT).as_posix(),
        SHA256=ATTEMPT_SHA, bytes=len(prefix), prefix_SHA256=H(prefix), native_results=22,
        scope='Exact complete passed batch retained before an unsupported Sonic parent-control failure; no result edited')
    result['excluded_enemy_controls'] = dict(Sonic='Generic authored-Goomba controller fails on unchanged parent before candidate execution',
        Prince='Covered by opening tests; excluded from this generic enemy-control scope')
    result['scope'] = ('Twenty-two Easy 1-1 natural opening identities and eight natural-Goomba controls per candidate context. '
                       'Private and actual Downloads must match exactly. No full-stage, all-roster, all-powerup or lag-free claim.')
    result['bindings'][Path(__file__).relative_to(ROOT).as_posix()] = H(Path(__file__).read_bytes())
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proof', type=Path, required=True)
    parser.add_argument('--journal', type=Path, required=True)
    parser.add_argument('--downloads-journal', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.proof, args.journal, args.downloads_journal)
    args.out.parent.mkdir(exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, SHA256=H(args.out.read_bytes()), checks=len(result['checks']))))
