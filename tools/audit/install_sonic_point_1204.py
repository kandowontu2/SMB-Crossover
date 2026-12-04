"""Replace the nightly directly, then replay its actual Downloads context.

No backup files or releases. Failed verification restores the parent held in
memory. Every candidate controller/result must equal the private native run.
"""
from pathlib import Path
from unittest.mock import patch
import json
import sys

import run_sonic_point_native_1204 as N

C, ROOT = N.C, N.ROOT
SOURCE = ROOT / 'docs/qa/sonic-point-source-1204.json'
PRIVATE = ROOT / 'docs/qa/sonic-point-private-native-1204.json'
SOURCE_SHA = 'b0a30f529e8a92ad6a324f05af2eb92527bf5cef971ae79a618be6950d231183'
PRIVATE_SHA = '018c0139178a8326c26b240468ec55acb75c1ab426290c27fcd73b97bd587f86'


def main():
    assert C.H(SOURCE.read_bytes()) == SOURCE_SHA
    assert C.H(PRIVATE.read_bytes()) == PRIVATE_SHA
    proof, private = json.loads(SOURCE.read_bytes()), json.loads(PRIVATE.read_bytes())
    assert proof['passed'] and proof['source_qualified'] and proof['qualification_complete']
    assert proof['candidate_SHA256'] == C.CANDIDATE
    assert private['passed'] and private['mode'] == 'candidate'
    for name, digest in proof['bindings'].items():
        path = Path(name)
        path = path if path.is_absolute() else ROOT / path
        assert C.H(path.read_bytes()) == digest, ('Source dependency changed', path)
    raw = C.ROM.read_bytes()
    assert C.H(raw) == C.PARENT
    image = C.compose(raw)
    assert C.H(image) == C.CANDIDATE and C.inverse(image) == raw
    target = N.SHARED / 'candidate.nes'
    assert set(N.SHARED.iterdir()) == {target} and target.read_bytes() == raw
    guard = N.check(C.ROM)
    assert not guard['matching_patch_files']
    report = dict(passed=False, installed=False, no_backups=True, no_releases=True,
        parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE,
        source_proof=dict(path=SOURCE.relative_to(ROOT).as_posix(), SHA256=SOURCE_SHA),
        private_proof=dict(path=PRIVATE.relative_to(ROOT).as_posix(), SHA256=PRIVATE_SHA),
        pre_patch_guard=guard, captures=0, installer_SHA256=C.H(Path(__file__).read_bytes()),
        scope='Qualified stateless Sonic query; five actual Downloads controller/results must match private. Native saves346cycles/update for Sonic/Super, sampledlag remains64/96. Broader character/lag/powerup goals remain unfinished.')
    try:
        C.ROM.write_bytes(image)
        target.write_bytes(image)
        assert C.ROM.read_bytes() == target.read_bytes() == image
        report['post_patch_guard'] = N.check(C.ROM)
        assert not report['post_patch_guard']['matching_patch_files']
        report['installed'] = True
        with patch.object(sys, 'argv', [N.__file__, '--mode', 'downloads']):
            N.main()
        actual = json.loads(N.OUT.read_bytes())
        report['actual_native'] = actual
        assert actual['passed'] and actual['mode'] == 'downloads'
        assert [row['name'] for row in actual['cases']] == [row['name'] for row in private['cases']]
        for a, b in zip(actual['cases'], private['cases']):
            assert a['result']['receipt_SHA256'] == b['result']['receipt_SHA256'], ('Actual replay result', a['name'])
            assert a['result']['script_SHA256'] == b['result']['script_SHA256'], ('Actual controller bytes', a['name'])
        assert C.ROM.read_bytes() == target.read_bytes() == image
        report['final_patch_guard'] = N.check(C.ROM)
        assert not report['final_patch_guard']['matching_patch_files']
        report['passed'] = True
    except BaseException as error:
        report['failure'] = repr(error)
        if N.OUT.exists():
            report.setdefault('actual_native', json.loads(N.OUT.read_bytes()))
        C.ROM.write_bytes(raw)
        target.write_bytes(raw)
        report['installed'] = False
        assert N.check(C.ROM) == guard
        raise
    finally:
        N.OUT.write_text(json.dumps(report, separators=(',', ':')) + '\n')
        assert set(N.SHARED.iterdir()) == {target, N.OUT}
        print('SONIC_POINT_DELIVERY ' + json.dumps(dict(passed=report['passed'],
            installed=report['installed'], SHA256=C.H(N.OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
