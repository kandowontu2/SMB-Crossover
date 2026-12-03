"""Strict disjoint D6 movement and FF draw composition on delivered 696.

No runtime byte changes beyond the two frozen components; no qualification or
delivery claim. Keep all four independent parent/child pins intact.
"""
from hashlib import sha256
from pathlib import Path

import compose_shared_d6_movement_current_1203 as Movement
import compose_shared_ff_hot_draw_current_1203 as Draw

H = lambda b: sha256(b).hexdigest()
PARENT = Movement.PARENT
CANDIDATE = 'ddfd9faae3921f72f1f1027df7abc594b6fb17bbf05eb5c9d82404000567d4c0'
PINS = ((Movement, 'c36a8edc544244656ef2ea05e4880fa110906996fd15fa8a90a270e8f6022328'),
        (Draw, 'c675f629b1b722a4ed8c36237ea030dd7c094d2b1421a9eab660c2b0254928ad'))
TAG, START, END = Draw.TAG, Draw.START, Draw.END
SOURCE = Draw.SOURCE


def static_extents(raw):
    raw = bytes(raw)
    assert H(raw) == PARENT == Draw.PARENT
    for module, expected in PINS:
        assert H(Path(module.__file__).read_bytes()) == expected
    move, draw = Movement.static_extents(raw), Draw.static_extents(raw)
    spans = sorted((at, at + len(old)) for at, old, new in (*move, *draw))
    assert all(end <= start for (at, end), (start, stop) in zip(spans, spans[1:]))
    assert Movement.Scan.apply(Movement.compose(raw), draw) == Movement.Scan.apply(Draw.compose(raw), move)
    return (*move, *draw)


extents = static_extents


def compose(raw):
    raw = bytes(raw)
    image = Movement.Scan.apply(raw, static_extents(raw))
    assert len(image) == len(raw) == 2097168
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    image = bytes(image)
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    p = Draw.program()
    at = Draw.Prototype.off(TAG, START)
    movement_only = Movement.Scan.apply(image, ((at, p['old'], p['new']),), reverse=True)
    raw = Movement.inverse(movement_only)
    draw_only = Movement.Scan.apply(image, Movement.static_extents(raw), reverse=True)
    assert Draw.inverse(draw_only) == raw and compose(raw) == image
    if expected_parent is not None:
        assert H(raw) == (expected_parent if isinstance(expected_parent, str) else H(expected_parent))
    return raw


def describe(raw):
    image = compose(raw)
    assert inverse(image) == bytes(raw)
    return dict(parent_SHA256=H(raw), candidate_SHA256=H(image),
        movement_child=Movement.CANDIDATE, draw_child=Draw.CANDIDATE,
        disjoint_both_orders_and_both_inverses=True,
        extents=[dict(offset=at, bytes=len(old), old_SHA256=H(old), new_SHA256=H(new))
                 for at, old, new in static_extents(raw)],
        qualification_claimed=False, ROM_files=0)
