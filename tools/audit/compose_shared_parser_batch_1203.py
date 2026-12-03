"""Exact current-image composition of the source-qualified parser proposal.

This module writes no files. Source qualification and native delivery are
separate: the candidate must be accompanied by its completed bound receipt.
"""
from hashlib import sha256
from pathlib import Path

import check_shared_parser_batch_1203 as Study
import compose_shared_parser_native_funding_1203 as Native

H = lambda value: sha256(value).hexdigest()
PARENT = 'a6bfa900428b902a968fe2dc504d8810395d9b3748f16d7fde3084b7715ae6e0'
CANDIDATE = '03dd6b0f985bfa6c2e34c7d07348e6df01b54120dd37ae79cd136aff1c954407'
SOURCES = {
    'check_shared_parser_batch_1203.py': '40b708bed947c88b0e5a2def9c2eb96172d2db15527ce16fa12e3980b519a1d6',
    'check_shared_inv_ammo_stack_funding_1203.py': '306889a0a14ca74aa368c00dec5778283e77d1b098bdfc169221f128315dceae',
    'check_shared_inv_ammo_funding_1203.py': 'dee8e4a2a419dee2a04cc6b10e7fdc4d77c32a48519159a5c1282f9fa687507d',
    'compose_shared_parser_native_funding_1203.py': '47ed2f0b6960610f0769450da6905a74d17362377d674705fcdb1ce3373eadcc',
}


def source_bindings():
    root = Path(__file__).parent
    for name, digest in SOURCES.items():
        assert H((root/name).read_bytes()) == digest, ('Parser runtime source binding', name)
    return {str(root/name): digest for name, digest in SOURCES.items()}


def static_extents(raw=None):
    source_bindings()
    rows = [(Native.off(bank, 0xE5CC), Native.OLD_BRIDGE,
             Native.NEW_BRIDGE+Native.CLEAR+b'\xea') for bank in (119, 120, 125, 127)]
    rows += [
        (Native.off(126, 0x908B), bytes.fromhex('20ddbf'), bytes.fromhex('20ebe5')),
        (Native.off(2, 0xBFDD), Native.CLEAR,
         bytes.fromhex('a9ae8d6c01a9ae8d6d01a9bb4c2cfe')+b'\xea\xea'),
        (Native.off(2, 0xA679), Native.OLD_FRONT, Native.front_program()[0]),
        (Native.off(2, 0xA6FC), bytes.fromhex('9041'), bytes.fromhex('908f')),
    ]
    old = Study.Funding.Previous.source_table()[:189]
    getter = Study.Funding.program()[0]
    worker = Study.worker()[0]
    assert len(getter) == 96 and len(worker) == 90
    rows.append((Native.off(59, 0xAE4E), old, getter+worker+old[len(getter)+len(worker):]))
    for pc in (0xA2DD, 0xA855):
        rows.append((Native.off(59, pc), bytes.fromhex('bd4eae'), bytes.fromhex('204eae')))
    assert all(len(old) == len(new) for at, old, new in rows)
    assert all(a+len(old) <= b or b+len(other) <= a
               for i, (a, old, new) in enumerate(rows) for b, other, z in rows[i+1:])
    if raw is not None:
        assert H(raw) == PARENT
        assert tuple(rows[:8]) == Native.extents(raw, parser=True)
    return tuple(rows)


def transform(raw, reverse=False):
    raw = bytes(raw)
    assert len(raw) == 2097168
    image = bytearray(raw)
    for at, old, new in static_extents():
        before, after = (new, old) if reverse else (old, new)
        assert raw[at:at+len(before)] == before, ('Exact parser local preimage', hex(at), reverse)
        image[at:at+len(after)] = after
    image = bytes(image)
    assert image[1048592:] == raw[1048592:], 'All CHR/private packets unchanged'
    return image


def compose(raw):
    assert H(raw) == PARENT
    image = transform(raw)
    assert H(image) == CANDIDATE
    assert image == Study.joint_prototype(raw)[0]
    assert transform(image, reverse=True) == raw
    return image


def inverse(image, expected_parent=None):
    raw = transform(image, reverse=True)
    assert transform(raw) == bytes(image)
    if expected_parent is not None:
        assert H(raw) == (H(expected_parent) if isinstance(expected_parent, bytes) else expected_parent)
    else:
        assert H(raw) == PARENT
    return raw
