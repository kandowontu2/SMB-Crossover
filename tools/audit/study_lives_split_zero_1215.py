"""Split the 222 low bytes evenly, retaining the 45-byte reset envelope."""
from unittest.mock import patch
import sys
import compose_lives_reset_only_1215 as parent

reset = parent.reset


def program():
    code, _ = reset.Old.assemble('''lda #0
 tax
 iny
High:
 dey
 sta $0700,y
 bne High
Pages:
 sta $0300,x
 sta $0400,x
 sta $0500,x
 sta $0600,x
 inx
 bne Pages
 ldy #74
Across:
 sta $00ec,y
 dey
 bpl Across
 ldx #110
Low:
 sta $00,x
 sta $6f,x
 dex
 bpl Low
 cpx #255
 rts''', 0xe410)
    assert len(code) <= 45, code.hex()
    return code.ljust(45, b'\xea')


def compose(raw):
    with patch.object(reset, 'program', program):
        return parent.compose(raw)


def inverse(raw):
    with patch.object(reset, 'program', program):
        return parent.inverse(raw)


def compare(raw, image, complete=False):
    import json
    from pathlib import Path
    from check_lives_reset_comparison_1215 import read
    from check_lives_phase_cost_1215 import PHASES
    from capture_lives_native_1214 import T
    groups = json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())['lives_native_foot']
    base, trial = map(reset.Old.C.H, (raw, image))
    names = groups[trial].keys() & groups[base].keys()
    assert names
    if complete:
        assert len(names) == 101 and names == set(T.Q.R.PREV.roster(raw))
    rows, changed = {}, []
    for name in sorted(names):
        a, b = (read(groups[key][name], key) for key in (base, trial))
        if a['images'] != b['images']:
            changed.append(name)
        rows[name] = a['frames'], b['frames']
    print('Paired', len(rows), 'image differences', changed)
    for i, phase in enumerate(PHASES):
        diffs = {name: b[i]-a[i] for name, (a, b) in rows.items()}
        print(phase, 'misses', [sum(pair[index][i] for pair in rows.values()) for index in (0,1)],
              'improved', sum(v < 0 for v in diffs.values()),
              'worse', {k:v for k,v in diffs.items() if v > 0})
    print('Clean', [sum(not any(pair[index]) for pair in rows.values()) for index in (0,1)])
    assert not changed


if __name__ == '__main__':
    raw = reset.Old.C.Lives.ROM.read_bytes()
    image = compose(raw)
    assert inverse(image) == raw
    savings = set()
    for y in range(256):
        base, grouped = reset.test(y)
        with patch.object(reset, 'program', program):
            expected, actual = reset.test(y)
        assert expected == base and actual < grouped
        savings.add(grouped - actual)
    assert savings == set(range(557, 1068, 2))
    print(reset.Old.C.H(image), min(savings), max(savings), program().hex())
    if '--compare' in sys.argv or '--full' in sys.argv:
        compare(raw, image, '--full' in sys.argv)
