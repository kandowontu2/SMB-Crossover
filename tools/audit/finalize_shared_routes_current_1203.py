"""Consolidate immutable component proofs and the fresh joint Main checks.

No CPU replay, runtime edits, source-hash substitutions or qualification of
unfinished checkpoints. Every accepted checker snapshot and dependency must
still match. Emit one small generic-compatible source receipt.
"""
from hashlib import sha256
from pathlib import Path
import json
import os

import compose_shared_routes_current_1203 as C

ROOT = Path(__file__).resolve().parents[2]
MOVEMENT = ROOT / 'docs/qa/shared-d6-movement-current-source-1203.json'
DRAW = ROOT / 'docs/qa/shared-ff-hot-draw-checkpoint-1203.json'
JOINT = ROOT / 'docs/qa/shared-routes-current-main-1203.json'
PARENT = ROOT / 'docs/qa/shared-wwf-scan-current-native-1203.json'
OUT = ROOT / 'build/shared-routes-current-source-1203/receipt.json'
H = lambda b: sha256(b).hexdigest()
FF = ('FF_FIGHTER', 'FF_WHITE_MAGE', 'FF_BLACK_MAGE', 'FF_THIEF')
CONTROLS = ('RASH', 'ZITZ', 'BASS', 'ROLL', 'MARIO', 'MINI_MARIO', 'SONIC', 'PRINCE_PERSIA')


def pin(bindings, filename, digest):
    path = Path(filename)
    path = (path if path.is_absolute() else ROOT / path).resolve()
    key = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()
    assert isinstance(digest, str) and len(digest) == 64
    assert path.is_file() and H(path.read_bytes()) == digest, ('Changed dependency', key)
    assert key not in bindings or bindings[key] == digest, ('Conflicting dependency', key)
    bindings[key] = digest


def merge(value, bindings):
    if isinstance(value, list):
        for child in value:
            merge(child, bindings)
    elif isinstance(value, dict):
        for key, child in value.items():
            if key in ('bindings', 'source_SHA256', 'sources', 'current_bindings') and isinstance(child, dict):
                for filename, digest in child.items():
                    pin(bindings, filename, digest)
            else:
                merge(child, bindings)


def checker(stage):
    source = stage['executed_checker_source']
    digest = stage['executed_checker_SHA256']
    assert digest in stage['bindings'].values(), 'Executed checker must be an exact live source binding'
    assert stage['result']['passed']
    if H(source.encode()) == digest:
        return {}
    # The initial immutable frontend receipt saved read_text(), which applies
    # universal-newline decoding to its CRLF source. Bind this one exact raw
    # file and exact archived text; no historical code/AST substitution.
    assert digest == 'f31627a28498e53b41663d63910255217ad44de0768874d56a85b6b85ee63de4'
    assert H(source.encode()) == '2f0c057ce7dac16a66d4a80f5ac3c95ce7cbdeb55a374d45a10e466753e8c8f3'
    path = ROOT / 'tools/audit/check_shared_ff_hot_draw_frontend_1203.py'
    assert H(path.read_bytes()) == digest and path.read_text() == source
    return dict(raw_source_SHA256=digest, archived_read_text_SHA256=H(source.encode()),
                relation='Exact current raw source and its universal-newline read_text snapshot; no code change')


def draw_stages(data):
    assert data['component'] == 'ff-hot-draw-1203'
    assert data['parent_SHA256'] == C.Draw.Prototype.PARENT
    assert data['candidate_SHA256'] == C.Draw.Prototype.CANDIDATE
    stages = data['stages']
    required = {'frontend', 'prefix_admission', 'ingress', 'stack', 'stack_final'}
    required.update('Main_' + name for name in (*FF, *CONTROLS))
    required.update('Current696_Main_' + name for name in ('FF_FIGHTER', 'HULK_HOGAN', 'RASH', 'MINI_MARIO'))
    for prefix in ('callbacks_', 'ISR_prefix_', 'ISR_pending_'):
        required.update(prefix + name for name in FF)
    required.update('ISR_foreign_prefix_' + name for name in ('RASH', 'SONIC', 'PRINCE_PERSIA', 'HULK_HOGAN'))
    assert set(stages) == required
    cells, snapshot_bridges = set(), {}
    for name, stage in stages.items():
        bridge = checker(stage)
        if bridge:
            snapshot_bridges[name] = bridge
        result = stage['result']
        current = name.startswith('Current696_')
        assert result['parent_SHA256'] == (C.PARENT if current else data['parent_SHA256'])
        assert result['candidate_SHA256'] == (C.Draw.CANDIDATE if current else data['candidate_SHA256'])
        cells.update(result.get('retired_pending_union', ()))
        cells.update(result.get('retired_removed_Y_cell', ()))
        if name.startswith(('Main_', 'Current696_Main_')):
            assert result['pairs'] == 28
        elif name.startswith('callbacks_'):
            assert result['pairs'] == 282
        elif name.startswith('ISR_prefix_'):
            assert result['pairs'] == 78
        elif name.startswith('ISR_pending_'):
            assert result['pairs'] == 120
    assert stages['frontend']['result']['cases'] == 262144
    assert stages['prefix_admission']['result']['cases'] == 2304
    assert sum(stages['ISR_foreign_prefix_' + name]['result']['pairs']
               for name in ('RASH', 'SONIC', 'PRINCE_PERSIA', 'HULK_HOGAN')) == 354
    assert set(stages['stack_final']['result']['covered_retired_cells']) == cells
    return dict(accepted_stages=len(stages), frontend_cases=262144, admission_cases=2304,
                full_callback_pairs=1128, base_Main_pairs=336, current_Main_pairs=112,
                prefix_ISR_vectors=312, pending_SFC_ISR_vectors=480, foreign_ISR_vectors=354,
                observed_retired_cells=sorted(cells), checker_snapshot_bridges=snapshot_bridges,
                future_reader_scope='Initialized source-valid nonwrapped canonical SFC frames; original unread lists retained')


def finalize():
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    composition = C.describe(raw)
    parent, movement, draw, joint = (json.loads(path.read_text()) for path in (PARENT, MOVEMENT, DRAW, JOINT))
    assert parent['passed'] and parent['actual_Downloads_verified'] and parent['candidate_SHA256'] == C.PARENT
    assert movement['passed'] and movement['source_CPU_only'] and not movement['Mesen']
    assert movement['parent_SHA256'] == C.PARENT and movement['candidate_SHA256'] == C.Movement.CANDIDATE
    draw_summary = draw_stages(draw)
    assert joint['parent_SHA256'] == C.PARENT and joint['candidate_SHA256'] == C.CANDIDATE
    assert set(joint['stages']) == {'SONIC', 'FF FIGHTER', 'HULK HOGAN', 'MINI MARIO'}
    for stage in joint['stages'].values():
        checker(stage)
        assert stage['result']['pairs'] == 28
        assert stage['result']['parent_SHA256'] == C.PARENT and stage['result']['candidate_SHA256'] == C.CANDIDATE
    bindings = {}
    for value in (parent, movement, draw, joint):
        merge(value, bindings)
    for path in (PARENT, MOVEMENT, DRAW, JOINT, Path(__file__), Path(C.__file__)):
        pin(bindings, path, H(path.read_bytes()))
    result = dict(passed=True, source_CPU_only=True, Mesen=False, parent_SHA256=C.PARENT,
        candidate_SHA256=C.CANDIDATE, bindings=bindings, composition=composition,
        stages=dict(movement=dict(path=MOVEMENT.relative_to(ROOT).as_posix(), SHA256=H(MOVEMENT.read_bytes())),
                    draw=dict(path=DRAW.relative_to(ROOT).as_posix(), SHA256=H(DRAW.read_bytes()), **draw_summary),
                    joint=dict(path=JOINT.relative_to(ROOT).as_posix(), SHA256=H(JOINT.read_bytes()), Main_pairs=112)),
        native_qualification_pending=True, ROM_files=0, captures=0, videos=0,
        scope='Source CPU equivalence of the two disjoint routing edits on verified 696; no native cadence or lag-free claim')
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    print(json.dumps(dict(passed=True, SHA256=H(OUT.read_bytes()), bindings=len(bindings), draw=draw_summary)), flush=True)


if __name__ == '__main__':
    finalize()
