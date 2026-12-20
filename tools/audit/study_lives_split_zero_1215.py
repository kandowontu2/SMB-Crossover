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


def compare(raw, image):
    import json
    from pathlib import Path
    from check_lives_reset_comparison_1215 import read
    groups = json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())['lives_native_foot']
    base, trial = map(reset.Old.C.H, (raw, image))
    names = groups[trial].keys() & groups[base].keys()
    assert names
    for name in sorted(names):
        a, b = (read(groups[key][name], key) for key in (base, trial))
        print(name, a['frames'], b['frames'], 'same images', a['images'] == b['images'])
        assert a['images'] == b['images']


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
    if '--compare' in sys.argv:
        compare(raw, image)
