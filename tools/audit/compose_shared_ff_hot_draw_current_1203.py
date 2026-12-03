"""Strict in-memory FF draw composition on the delivered 696 build.

Keep the frozen frontend prototype's parent pin. Prove its single owned edit
commutes with the delivered WWF scan and retain both independent inverses.
This composer makes no source or native qualification claim.
"""
from hashlib import sha256
from pathlib import Path

import compose_shared_ff_hot_draw_1203 as Prototype
import compose_shared_wwf_scan_current_1203 as Scan

H = lambda b: sha256(b).hexdigest()
PARENT = Scan.CANDIDATE
CANDIDATE = '030e1b9da774b9b468a93bc3aa5afe2c3aab533ad04ad5051cbb5fccd496047e'
PROTOTYPE_SHA256 = '7f036c024b7b7c7f56b63dcedbc1a5aa645f628139c3a0f55afdd26b0a4ad851'
SCAN_SHA256 = '8c15ae0d974321614bde2035f62f55ec844279447c026f6ecf90eea22099e925'
TAG, START, END = Prototype.TAG, Prototype.START, Prototype.END
program = Prototype.program
SOURCE = Prototype.SOURCE


def static_extents(raw):
    raw = bytes(raw)
    assert H(raw) == PARENT
    assert H(Path(Prototype.__file__).read_bytes()) == PROTOTYPE_SHA256
    assert H(Path(Scan.__file__).read_bytes()) == SCAN_SHA256
    base = Scan.inverse(raw, expected_parent=Prototype.PARENT)
    edits = Prototype.static_extents(base)
    scan_edits = Scan.static_extents(base)
    assert len(edits) == 1 and len(edits[0][1]) == 118
    spans = sorted((at, at + len(old)) for at, old, new in (*edits, *scan_edits))
    assert all(end <= start for (at, end), (start, stop) in zip(spans, spans[1:]))
    hot = Prototype.compose(base)
    assert Scan.apply(raw, edits) == Scan.apply(hot, scan_edits)
    return edits


extents = static_extents


def compose(raw):
    raw = bytes(raw)
    image = Scan.apply(raw, static_extents(raw))
    assert len(image) == len(raw) == 2097168
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    image = bytes(image)
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    p = program()
    at = Prototype.off(TAG, START)
    raw = Scan.apply(image, ((at, p['old'], p['new']),), reverse=True)
    assert H(raw) == PARENT and compose(raw) == image
    base = Scan.inverse(raw, expected_parent=Prototype.PARENT)
    assert Prototype.inverse(Scan.apply(image, Scan.static_extents(base), reverse=True)) == base
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent, str) else H(expected_parent))
    return raw


def describe(raw):
    image = compose(raw)
    assert inverse(image) == bytes(raw)
    return dict(parent_SHA256=H(raw), candidate_SHA256=H(image),
                prototype_parent=Prototype.PARENT, prototype_child=Prototype.CANDIDATE,
                complete_disjoint_edits_commute=True, both_inverse_orders_verified=True,
                extents=[dict(offset=at, bytes=len(old), old_SHA256=H(old), new_SHA256=H(new))
                         for at, old, new in static_extents(raw)],
                qualification_claimed=False, ROM_files=0)
