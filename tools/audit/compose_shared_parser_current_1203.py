"""Exact parser proposal mounted on the delivered FF-body descendant.

No writer or permissive parent fallback. The parser and FF deltas must be
disjoint and yield byte-identical results in both composition orders.
Qualification belongs to the completed current-parent source/native receipts.
"""
from hashlib import sha256
from pathlib import Path

import compose_shared_parser_batch_1203 as Parser
import compose_shared_ff_body_decode_1203 as FF

H = lambda b: sha256(b).hexdigest()
PARENT = 'bd1a355db91d080870f31685ba5391e953784792b4ad38e82ad733d810a4ddd6'
CANDIDATE = '701c113fd0238b54e9607d5da9fa7aae7a9f29cb8b9f8aafc82115cd8e58b94f'


def sources():
    for module, digest in ((Parser, '993289099ef76d1443ea7afb60b152859d138614e47bc2f8354163a1419f3871'),
        (FF, '49a03a192e501d770efc132aadeb28c61e3a6ad6f90818fbab4c132238847490')):
        assert H(Path(module.__file__).read_bytes()) == digest
    assert PARENT == FF.CANDIDATE and Parser.PARENT == FF.PARENT


def static_extents(raw=None):
    sources()
    rows = Parser.static_extents()
    if raw is not None:
        assert H(raw) == PARENT
        base = FF.inverse(raw)
        assert all(a+len(old) <= b or b+len(before) <= a
            for a, old, new in rows for b, before, after in FF.extents(base))
        for at, old, new in rows:
            assert raw[at:at+len(old)] == old
    return rows


def extents(raw):
    return static_extents(raw)


def compose(raw):
    raw = bytes(raw)
    assert H(raw) == PARENT
    static_extents(raw)
    base = FF.inverse(raw)
    parser = Parser.compose(base)
    other = bytearray(parser)
    for at, old, new in FF.extents(base):
        assert other[at:at+len(old)] == old
        other[at:at+len(new)] = new
    image = Parser.transform(raw)
    assert image == bytes(other) and H(image) == CANDIDATE
    assert Parser.transform(image, reverse=True) == raw
    assert image[FF.PACKET:FF.PACKET+8192] == raw[FF.PACKET:FF.PACKET+8192]
    assert FF.cookie(image) == FF.cookie(raw)
    return image


def inverse(image, expected_parent=None):
    sources()
    image = bytes(image)
    assert H(image) == CANDIDATE
    raw = Parser.transform(image, reverse=True)
    assert H(raw) == PARENT and compose(raw) == image
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent, str) else H(expected_parent))
    return raw
