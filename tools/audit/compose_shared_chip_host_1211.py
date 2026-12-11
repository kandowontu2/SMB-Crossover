"""Memory-only source-funded Chip/Dale mount on the exact current music bridge.

This is a candidate constructor, not native approval or a ROM writer. The
frozen codec representation, decoder PCs, original data and E aliases stay
literal outside the exact source-owned extents below.
"""
from functools import lru_cache

import study_shared_chip_host_adapter_1204 as Old

ROOT, H, off = Old.ROOT, Old.H, Old.C.off
PARENT = Old.PARENT
CANDIDATE = 'fc3f7830a867d282544731180348d62869ad7f2e86d11384cb9442ee32c47e9d'
QUALIFIED = False


@lru_cache(None)
def program():
    return Old.program()


@lru_cache(None)
def plan():
    raw = Old.parent()
    assert H(raw) == PARENT
    p = program(); funding = Old.funding_program()
    rows = []
    def add(bank, pc, data, role):
        at = off(bank, pc); data = bytes(data)
        before = raw[at:at+len(data)]
        assert len(before) == len(data)
        rows.append(dict(bank=bank, PC=pc, offset=at, before=before,
                         after=data, role=role))
    add(38, 0xc854, funding['new_first_JSR'], 'first family call guard')
    assert raw[off(38, 0xc854):off(38, 0xc854)+3] == funding['original_first_JSR']
    for segment in ('LOAD', 'DECIDE', 'FORWARD'):
        at = funding['segments'][segment][0] if 'segments' in funding else {
            'LOAD':0xc9c6, 'DECIDE':0xca74, 'FORWARD':0xcab5}[segment]
        add(38, at, funding['images'][segment], 'retired codec tail '+segment)
    assert raw[off(38, 0xcbdf):off(38, 0xcbdf)+3] == bytes.fromhex('4c79bd')
    add(38, 0xcbdf, bytes.fromhex('4c76a1'), 'shared original Mike entry relay')
    add(115, 0xa176, p['host']['images']['ENTRY'], 'Chip entry in retired music hole')
    add(101, 0xddc7, p['host']['images']['HOST'], 'Chip host in retired music hole')
    for name, data in p['core']['images'].items():
        old = next(k for k,v in Old.Chip.SEGMENTS.items() if v == name)
        pc = Old.Chip.Core.LAYOUT[old][0]
        add(100 if pc < 0xc000 else 101, pc, data, 'original driver actual callbacks '+name)
    occupied = set()
    for row in rows:
        extent = set(range(row['offset'], row['offset']+len(row['after'])))
        assert not occupied & extent, row['role']
        occupied |= extent
    return tuple(rows)


def compose(raw):
    raw = bytes(raw); assert H(raw) == PARENT
    image = bytearray(raw)
    for row in plan():
        at = row['offset']; assert image[at:at+len(row['before'])] == row['before']
        image[at:at+len(row['after'])] = row['after']
    image = bytes(image)
    if CANDIDATE is not None: assert H(image) == CANDIDATE
    return image


def inverse(image):
    image = bytes(image); raw = bytearray(image)
    for row in plan():
        at = row['offset']; assert raw[at:at+len(row['after'])] == row['after']
        raw[at:at+len(row['before'])] = row['before']
    raw = bytes(raw); assert H(raw) == PARENT
    return raw


def describe(raw):
    image = compose(raw); assert inverse(image) == bytes(raw)
    return dict(parent_SHA256=PARENT, candidate_SHA256=H(image),
        source_only=True, ROM_files=0, Mesen=False, native_qualified=False,
        extents=[dict(role=r['role'],bank=r['bank'],PC=r['PC'],offset=r['offset'],
                      bytes=len(r['after']),before_SHA256=H(r['before']),
                      after_SHA256=H(r['after'])) for r in plan()],
        changed_bytes=sum(a!=b for a,b in zip(raw,image)), inverse_exact=True,
        old_E_aliases_header_CHR_literal=all(raw[off(b,0xe000):off(b,0xe000)+8192]
            ==image[off(b,0xe000):off(b,0xe000)+8192] for b in (119,120,125,127))
            and raw[:16]==image[:16] and raw[16+128*8192:]==image[16+128*8192:])
