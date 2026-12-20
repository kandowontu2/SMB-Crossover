"""Rebase the source-only cooperative experiment onto the installed UI/music."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import study_jay_lives_pending_1215 as pending
import compose_jay_steve_byte_group_1215 as packet

H = lambda b: sha256(b).hexdigest()
PARENT = 'a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
HOOKS = (29278, 29283, 29288, 1034074, 1034079, 1034084)


def ranges():
    p = packet.P
    return [(p.CHR+n*1024, p.CHR+(n+1)*1024) for n in p.PAGES]+[
        (p.CHR+p.WAVE*1024+192, p.CHR+(p.WAVE+1)*1024),
        *((a, a+16) for a in p.COOKIE_SITES[:2]), (888642, 888848),
        *((a, a+1) for a in HOOKS)]


@lru_cache(None)
def reference():
    base = pending.Inputs.current()
    image, info = pending.prototype(base, quotas=(225, 98))
    spans = ranges()
    assert all(any(lo <= i < hi for lo, hi in spans) for i, (a, b) in enumerate(zip(base, image)) if a != b)
    return base, image, info


def compose(raw):
    assert H(raw) == PARENT
    base, trial, info = reference()
    decoded = packet.Codec.decode(packet.P.carrier(raw)[1024:9787], 10855)
    assert decoded == info['decoded']
    for at in HOOKS:
        assert raw[at] == base[at]
    assert raw[888642:888848] == base[888642:888848]
    image = bytearray(raw)
    for lo, hi in ranges():
        image[lo:hi] = trial[lo:hi]
    return bytes(image)


if __name__ == '__main__':
    raw = pending.Inputs.S.T.ROM.read_bytes()
    image = compose(raw)
    _, _, info = reference()
    for name in ('JAY MCCRAY', 'STEVE HERMANN'):
        result = pending.early(image, name, expected=info['decoded'])
        print(name, H(image), result['cycles'], result['slow'], flush=True)
