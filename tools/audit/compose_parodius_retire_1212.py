"""Retire the old C38 Parodius pre-envelope on exact adb520b5.

Root owns A102 BE60, E43 and all lifecycle bodies. This module changes only
the raw18 resident's A-bank immediate and JMP target. Its other branches and
the C38 family gates stay literal. No ROM, emulator or artifact writer.
"""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
H = lambda data: sha256(data).hexdigest()
PARENT = 'adb520b5d99a540b62c74d88ce2cded9d393bcd6cca1bf1e423296bb7b2d9d8b'
off = lambda bank, pc: 16 + bank * 8192 + (pc & 8191)
OLD = bytes.fromhex('ad0260c912d008a9aa8d15514c30bd4cfe99eaeaeaeaea')
NEW = bytes.fromhex('ad0260c912d008a9e68d15514c60be4cfe99eaeaeaeaea')
HOST_ENTRY = 0xbe60


def plan(raw):
    raw = bytes(raw)
    assert H(raw) == PARENT
    at = off(38, 0xdfe8)
    assert raw[at:at+23] == OLD
    return (
        dict(bank=38, PC=0xdff0, offset=off(38, 0xdff0), before=b'\xaa', after=b'\xe6',
             role='Raw18 resident maps new A102 host instead of retired A42 pre-envelope'),
        dict(bank=38, PC=0xdff4, offset=off(38, 0xdff4), before=bytes.fromhex('4c30bd'), after=bytes.fromhex('4c60be'),
             role='Raw18 resident enters root-owned JPaPre BE60; original lower-bank caller frame retained'),
    )


def apply(raw):
    out = bytearray(raw)
    for row in plan(raw):
        at = row['offset']; assert out[at:at+len(row['before'])] == row['before']
        out[at:at+len(row['after'])] = row['after']
    at = off(38, 0xdfe8); assert out[at:at+23] == NEW
    assert sum(x != y for x, y in zip(raw, out)) == 3
    return bytes(out)


compose = apply


def inverse(image):
    image = bytes(image); out = bytearray(image)
    for pc, before, after in ((0xdff0, b'\xaa', b'\xe6'), (0xdff4, bytes.fromhex('4c30bd'), bytes.fromhex('4c60be'))):
        at = off(38, pc); assert image[at:at+len(after)] == after; out[at:at+len(before)] = before
    raw = bytes(out)
    assert H(raw) == PARENT and apply(raw) == image
    return raw
