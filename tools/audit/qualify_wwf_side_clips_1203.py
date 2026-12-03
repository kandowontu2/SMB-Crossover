"""Bind the four controller-only turtle clipping controls, including failures."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT/'docs/qa/shared-wwf-side-tmnt-clip-parent-1203.ndjson'
NAMES = ('LEONARDO', 'RAPHAEL', 'MICHELANGELO', 'DONATELLO')
H = lambda data: sha256(data).hexdigest()
DOWNLOADS = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')


def read(path, parent, candidate, proof_path=None, downloads=False, baseline=False):
    raw = path.read_bytes()
    assert raw.endswith(b'\n')
    rows = [json.loads(line) for line in raw.splitlines()]
    assert rows[0]['kind'] == 'tmnt_clip_begin'
    header = rows[0]
    assert header['baseline'] == baseline and header['Downloads'] == downloads
    assert tuple(header['characters']) == NAMES
    assert header['parent_SHA256'] == (candidate if downloads else parent)
    assert header['image_SHA256'] == (parent if baseline else candidate)
    if proof_path is None:
        assert baseline and header['proof'] is None and header['proof_SHA256'] is None
    else:
        assert Path(header['proof']).resolve() == proof_path.resolve()
        assert header['proof_SHA256'] == H(proof_path.read_bytes())
    bindings = dict(header['sources'])
    for name, digest in bindings.items():
        assert H((ROOT/name).read_bytes()) == digest
    cases = {}
    for index, row in enumerate(rows[1:-1], 1):
        assert row['kind'] == 'tmnt_clip_result' and row['index'] == index
        assert row['passed'] and row['receipt']['passed']
        assert row['outputs_written'] == row['images'] == 0
        receipt = row['receipt']
        assert H(json.dumps(receipt, sort_keys=True).encode()) == row['receipt_SHA256']
        assert row['ROM_SHA256'] == receipt['ROM_SHA256'] == (parent if baseline else candidate)
        expected_path = DOWNLOADS if baseline or downloads else ROOT/'build/smb2-flag-native-1113/candidate.nes'
        assert Path(row['launch_path']).resolve() == expected_path.resolve()
        name = receipt['character']
        assert name in NAMES and name not in cases
        assert receipt['controller_only'] and not receipt['script_RAM_writes']
        assert receipt['primary_Legacy_calls'] > 0 and receipt['measured_Main'] == 64
        assert [p['name'] for p in receipt['phases']] == ['Left32', 'LeftAttack12', 'Release4', 'RightAttack16']
        cases[name] = row
    assert set(cases) == set(NAMES)
    assert rows[-1] == {k: rows[-1][k] for k in ('kind', 'UTC', 'passed', 'native_results')}
    assert rows[-1]['kind'] == 'tmnt_clip_end' and rows[-1]['passed'] and rows[-1]['native_results'] == 4
    bindings[path.resolve().relative_to(ROOT).as_posix()] = H(raw)
    return cases, bindings


def qualify(proof, proof_path, private_path, downloads_path=None):
    parent, candidate = proof['parent_SHA256'], proof['candidate_SHA256']
    before, bindings = read(BASELINE, parent, candidate, baseline=True)
    private, pb = read(private_path, parent, candidate, proof_path)
    # Compare the same controller-driven gameplay endpoints. Timing/cost totals
    # remain measurements, rather than substitutes for these state checks.
    fields = ('x', 'y', 'raw', 'cycle', 'power', 'lives', 'engine', 'enemies', 'ticks')
    for name in NAMES:
        prior, trial = before[name]['receipt'], private[name]['receipt']
        assert prior['primary_Legacy_calls'] == trial['primary_Legacy_calls'], name
        for a, b in zip(prior['phases'], trial['phases'], strict=True):
            assert a['name'] == b['name']
            for edge in ('before', 'after'):
                assert {k: a[edge][k] for k in fields} == {k: b[edge][k] for k in fields}, (name, a['name'], edge)
        assert {k: prior['terminal'][k] for k in fields} == {k: trial['terminal'][k] for k in fields}, name
    for name, digest in pb.items():
        assert name not in bindings or bindings[name] == digest
        bindings[name] = digest
    checks = [dict(name='tmnt_clip/'+name, passed=True,
        receipt_SHA256=row['receipt_SHA256'], script_SHA256=row['script_SHA256'])
        for name, row in private.items()]
    if downloads_path:
        actual, ab = read(downloads_path, parent, candidate, proof_path, downloads=True)
        for name, digest in ab.items():
            assert name not in bindings or bindings[name] == digest
            bindings[name] = digest
        for name, row in actual.items():
            assert (row['receipt_SHA256'], row['script_SHA256']) == (
                private[name]['receipt_SHA256'], private[name]['script_SHA256'])
            checks.append(dict(name='Downloads/tmnt_clip/'+name, passed=True,
                receipt_SHA256=row['receipt_SHA256'], script_SHA256=row['script_SHA256']))
    for path in (Path(__file__).resolve(), ROOT/'tools/audit/run_wwf_side_parent_baseline_1203.py'):
        bindings[path.relative_to(ROOT).as_posix()] = H(path.read_bytes())
    costs = [dict(character=name,
        primary_Legacy_calls=[before[name]['receipt']['primary_Legacy_calls'], private[name]['receipt']['primary_Legacy_calls']],
        lag_NMI=[before[name]['receipt']['native_lag_NMI'], private[name]['receipt']['native_lag_NMI']]) for name in NAMES]
    return checks, bindings, costs
