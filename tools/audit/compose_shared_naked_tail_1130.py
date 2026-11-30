"""Collapse qualified naked SFC tail frames; keep every owning handler.

The fixed helper consumes only the current SFC's $016D return word. Its saved
bank and genuine caller return remain live. This is not a general near-tail
adapter. CF:B8B5 (Karnov detached SP) and BE:AE21 (mixed ancestry) stay original.
"""
from hashlib import sha256

import compose_shared_dmc_funding_1130 as Funding
import check_shared_tail_residency_1130 as Residency

PARENT = '0b731bb8ac16c3b1bc1eaadc618cb4f58e6b0c9d9e18ef22f6f8d211dd586cdf'
CANDIDATE = 'fadbd4009988dfbefb6677a97a05ee20c134a91e887c7afb6c3b36541fa06866'
ORIGIN = 0xFE2C
WORKER = bytes.fromhex('8d620168684c6101')
SITES = tuple(s for s in Residency.SITES if s[:2] != (0xCF, 0xB8B5))
EXCLUDED = {
    'CF:B8B5': 'Karnov stores its live detached SP; retaining original ancestry.',
    'BE:AE21': 'Both genuine near returns and naked SFC returns reach this tail.',
}


def H(raw):
    return sha256(raw).hexdigest()


def off(tag, pc):
    return Funding.off(tag & 127, pc)


def static_extents(raw=None):
    """Owned tail layer only; the separately qualified funding is a dependency."""
    extents = [(off(tag, ORIGIN), b'\xff' * 8, WORKER)
               for tag in Funding.ALIASES]
    for tag, pc, old in SITES:
        new = ORIGIN + (3 if old == 0x15D else 0)
        extents.append((off(tag, pc), bytes((0x4C, old & 255, old >> 8)),
                        bytes((0x4C, new & 255, new >> 8))))
    assert len(SITES) == 48 and len(extents) == 52
    return extents


def transform(raw, *, reverse=False):
    """Apply/remove the tail layer on a canonically funded image."""
    out = bytearray(raw)
    for at, old, new in static_extents():
        before, after = (new, old) if reverse else (old, new)
        assert raw[at:at+len(before)] == before, ('tail preimage', at, reverse)
        out[at:at+len(before)] = after
    # The funding prefix is live and shared; FE34..FE40 belongs to NMI routing.
    for tag in Funding.ALIASES:
        at = off(tag, Funding.START)
        assert raw[at:at+len(Funding.PREFIX)] == Funding.PREFIX
    return bytes(out)


def compose(raw):
    image = transform(Funding.compose(raw))
    if H(raw) == PARENT:
        assert H(image) == CANDIDATE
    return image


def inverse(image, expected_parent=None):
    raw = Funding.inverse(transform(image, reverse=True))
    assert compose(raw) == image
    if expected_parent is not None:
        assert raw == expected_parent
    return raw


def describe():
    return dict(parent_SHA256=PARENT, candidate_SHA256=CANDIDATE,
                sites=[[f'{tag:02X}', f'{pc:04X}', f'{old:04X}']
                       for tag, pc, old in SITES],
                fixed_aliases=list(Funding.ALIASES), worker=WORKER.hex(),
                worker_range=['FE2C', 'FE34'], excluded=EXCLUDED,
                saved_cycles_per_tail=20, no_new_RAM=True)
