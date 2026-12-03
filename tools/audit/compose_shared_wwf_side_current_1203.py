"""Strict publication API for the unchanged source-tested side prototype.

The prototype's UNQUALIFIED annotation and executed source remain frozen.
Completed source/native receipts supply qualification; this API adds only
exact parent/candidate and dependency pins, with no file writer.
"""
from hashlib import sha256
from pathlib import Path

import compose_shared_wwf_side_forward_1203 as Prototype

PARENT = '701c113fd0238b54e9607d5da9fa7aae7a9f29cb8b9f8aafc82115cd8e58b94f'
CANDIDATE = 'c128a0ec84de03bb905fc331fbf585c06bc3b1025743c0b056226c3cb7c1143f'
PROTOTYPE_SHA256 = '1cd96577ef8dd466a2ef51799338bdd2096bb7d13ad548a55aff89b0680727ec'
H = lambda data: sha256(data).hexdigest()


def static_extents(raw=None):
    assert H(Path(Prototype.__file__).read_bytes()) == PROTOTYPE_SHA256
    assert Prototype.PARENT == PARENT
    if raw is not None:
        assert H(raw) == PARENT
    return Prototype.static_extents(raw)


def extents(raw):
    return static_extents(raw)


def compose(raw):
    raw = bytes(raw)
    assert H(raw) == PARENT
    static_extents(raw)
    image = Prototype.compose(raw)
    assert H(image) == CANDIDATE
    assert Prototype.inverse(image, expected_parent=PARENT) == raw
    assert image[1048592:] == raw[1048592:]
    return image


def inverse(image, expected_parent=None):
    image = bytes(image)
    assert H(image) == CANDIDATE
    static_extents()
    raw = Prototype.inverse(image, expected_parent=PARENT)
    assert compose(raw) == image
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent, str) else H(expected_parent))
    return raw
