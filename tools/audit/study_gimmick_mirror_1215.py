"""Private test of prefetch during the combined reset and earlier music cue."""
from unittest.mock import patch
import pack_gimmick_lives_1215 as pack
import study_lives_mirror_palette_1215 as parent

BASE = '8579d21526d486ba4ee6729acfeb5d131f5af156d5c6559622f617fcee7fbc28'
CHILD = '8b6c0f7e0001582690fff68de276f6f6f7ef82c173873ee17dd6527584b02c1c'


def compose(raw):
    base = parent.compose(raw)
    assert pack.P.H(base) == BASE
    banks, _ = pack.P.prototype(base)
    data = pack.layout(b''.join(banks), pack.ORDER)
    stream = b''.join(pack.P.G.F.encode(data[i:i+8192]) for i in (0,8192))
    assert len(stream) == 10936
    image = pack.store(base, stream, 10933)
    assert pack.P.H(image) == CHILD
    return image


def inverse(image):
    assert pack.P.H(image) == CHILD
    with patch.multiple(pack, BASE=BASE, CANDIDATE=CHILD):
        base = pack.inverse(image)
    assert pack.P.H(base) == BASE
    return parent.inverse(base)
