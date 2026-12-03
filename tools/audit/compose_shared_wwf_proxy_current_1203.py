"""Strict current-image publication binding for the frozen proxy prototype.

Qualification is supplied by separate exact-image source/native receipts.
No file writer, installer, emulator, mutable prototype flag or new lease.
"""
from hashlib import sha256
from pathlib import Path

import compose_shared_wwf_proxy_empty_1203 as Prototype

PARENT='c128a0ec84de03bb905fc331fbf585c06bc3b1025743c0b056226c3cb7c1143f'
CANDIDATE='daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'
PROTOTYPE_SHA256='4f553862e7629fc8ac38b9e437241c0da7c29be2f088ba92c3697187a7cd16c8'
H=lambda data:sha256(data).hexdigest()


def static_extents(raw=None):
    assert H(Path(Prototype.__file__).read_bytes())==PROTOTYPE_SHA256
    assert Prototype.PARENT==PARENT
    if raw is not None:assert H(raw)==PARENT
    rows=Prototype.static_extents(raw)
    assert len(rows)==1 and rows[0][0]==Prototype.off(0xE0,0xAEC2)
    assert len(rows[0][1])==len(rows[0][2])==53
    return rows


def extents(raw):
    return static_extents(raw)


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    static_extents(raw);image=Prototype.compose(raw)
    assert H(image)==CANDIDATE and Prototype.inverse(image,expected_parent=PARENT)==raw
    assert image[Prototype.off(0xE0,0xAEF7):Prototype.off(0xE0,0xB02A)]==raw[Prototype.off(0xE0,0xAEF7):Prototype.off(0xE0,0xB02A)]
    assert image[1048592:]==raw[1048592:]
    return image


def inverse(image,expected_parent=None):
    image=bytes(image);assert H(image)==CANDIDATE
    static_extents();raw=Prototype.inverse(image,expected_parent=PARENT)
    assert compose(raw)==image
    if expected_parent is not None:
        assert H(raw)==(expected_parent if isinstance(expected_parent,str) else H(expected_parent))
    return raw
