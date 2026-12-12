"""Conditional Scrooge C49 core and five-score journal on exact87fc96a9.

Only authenticated local source is read. No game bytes are embedded here.
This module owns core/data only; DW retirement, gates and E/host dispatch
are separate components and are mandatory admission prerequisites.
"""
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import json
import re

import component_scrooge_native_1212 as Frozen
import compose_parodius_core_1212 as Pa
import compose_pit_core_1212 as Pit
import compose_shared_parodius_music_v5_1204 as Old
import relocate_darkwing_original_music_1211 as Dw

ROOT, H, off = Frozen.ROOT, Frozen.H, Pa.off
ROM = Pa.ROM
PARENT = '87fc96a965f63c8fa6df511476916fa3cf354eb1c9970e527a1c2d2401cd7bf0'
AUTHORITY = ROOT / 'docs/qa/scrooge-native-music-1212.json'
AUTHORITY_SHA = 'b4e25d0821a3aeb17805c8da8aeb0e4e8dc0d87f7da13c0ee4f0804e8edcf430'
OUT = ROOT / 'build/scrooge-core-1212/receipt.json'
START, END, CORE_BANK = 0xc044, 0xc915, 49
SPLIT_BLOCK, SPLIT_INDEX = 0x9a00, 70
FROZEN_POOL = Frozen.pool
HELPERS = ((42, 0xbcb9, 0xbd7a), (103, 0xb812, 0xb958))
RESERVED = ((51, 0xac3f, 0xaccf), (51, 0xb400, 0xb54c), (43, 0xf6ce, 0xf700))


@lru_cache(None)
def authority():
    data = AUTHORITY.read_bytes()
    assert H(data) == AUTHORITY_SHA
    q = json.loads(data)
    assert q['passed'] and q['component']['passed'] and q['phase_independent_identity']['first_five_distinct']
    for path, digest in q['bindings'].items():
        assert H((ROOT / path).read_bytes()) == digest, path
    return q


def pool():
    free = FROZEN_POOL()
    pit = Pit.program()
    cuts = [(off(46, Pit.SLOTS[name][0]), off(46, Pit.SLOTS[name][0]) + len(blob))
            for name, blob in pit['images'].items()]
    cuts += [(off(bank, lo), off(bank, hi)) for bank, lo, hi in RESERVED]
    free = Pa.Native.subtract(free, cuts)
    free += [(off(bank, lo), off(bank, hi)) for bank, lo, hi in HELPERS]
    free += [(off(CORE_BANK, START), off(CORE_BANK, END))]
    return sorted(free)


def assemble(source):
    with patch.object(Frozen, 'START', START):
        p = Frozen.assemble(source)
    assert len(p['images']['SC_CORE']) <= END - START
    return p


@lru_cache(None)
def program():
    q = authority()
    # Reuse the frozen source compiler, not its obsolete placement. Its
    # intermediate maps are replaced in full before this program is returned.
    intermediate_pool = FROZEN_POOL() + [(off(CORE_BANK, START), off(CORE_BANK, END))]
    with patch.object(Frozen, 'START', START), patch.object(Frozen, 'CORE_BANK', CORE_BANK), \
         patch.object(Frozen, 'authority', authority), patch.object(Frozen, 'pool', lambda: intermediate_pool):
        initial = Frozen.program.__wrapped__()
    source = initial['source']
    original = Frozen.original()
    data = original[16 + 3 * 16384:16 + 4 * 16384]
    needle = ' ora $741b\n tax\n lda ScBlockBank,x'
    assert source.count(needle) == 1
    index = (SPLIT_BLOCK - 0x8900) // 64
    source = source.replace(needle, ''' ora $741b
 tax
 cpx #$%02x
 bne ScLookupReady
 lda $741a
 and #$20
 beq ScLookupReady
 ldx #$%02x
ScLookupReady:
 lda ScBlockBank,x''' % (index, SPLIT_INDEX))
    for name in ('Bank', 'Lo', 'Hi'):
        source, count = re.subn(r'(ScBlock%s:\n)\.byte [^\n]+' % name,
            lambda m: m[1] + '.byte ' + ','.join('0' for _ in range(72)), source)
        assert count == 1
    p = assemble(source)
    size = len(p['images']['SC_CORE'])
    free = Pa.Native.subtract(pool(), [(off(CORE_BANK, START), off(CORE_BANK, START) + size)])
    wanted = set()
    for lo, hi in q['first_five']['indirect_read_ranges']:
        wanted.update(range(lo, hi))
    wanted.difference_update(range(0x87bb, 0x87cf))
    pieces = []
    for block in sorted({at & ~63 for at in wanted}):
        used = [at for at in wanted if block <= at < block + 64]
        lo, hi = min(used), max(used) + 1
        if block == SPLIT_BLOCK:
            assert (lo, hi) == (block, block + 64)
            pieces += [(block, lo, block + 32, (block - 0x8900) // 64),
                       (block, block + 32, hi, SPLIT_INDEX)]
        else:
            pieces.append((block, lo, hi, (block - 0x8900) // 64))
    maps = [[0] * 72 for _ in range(3)]
    placements = []
    for block, lo, hi, table_index in sorted(pieces, key=lambda r: (-(r[2] - r[1]), r[1])):
        length = hi - lo
        fits = [(end - begin - length, i, begin) for i, (begin, end) in enumerate(free) if end - begin >= length]
        assert fits, ('Conditional fragmented pool cannot fit score', hex(lo), length, size)
        _, i, at = min(fits)
        begin, end = free[i]
        assert (at - 16) // 8192 == (at + length - 1 - 16) // 8192
        bank, pc = (at - 16) // 8192, 0xa000 + ((at - 16) & 8191)
        pointer = pc - (lo - block)
        maps[0][table_index], maps[1][table_index], maps[2][table_index] = bank | 0x80, pointer & 255, pointer >> 8
        placements.append(dict(bank=bank, PC=pc, offset=at, source=[lo, hi], virtual_block=block,
                               table_index=table_index, data=data[lo - 0x8000:hi - 0x8000], role='Scrooge original score'))
        free[i] = (at + length, end)
    for name, values in zip(('Bank', 'Lo', 'Hi'), maps):
        old = 'ScBlock%s:\n.byte %s' % (name, ','.join('0' for _ in range(72)))
        assert source.count(old) == 1
        source = source.replace(old, 'ScBlock%s:\n.byte %s' % (name, ','.join('$%02x' % value for value in values)))
    p = assemble(source)
    assert len(p['images']['SC_CORE']) == size
    fragments = [dict(bank=CORE_BANK, PC=START, offset=off(CORE_BANK, START),
                      data=p['images']['SC_CORE'], role='Scrooge C49 core')]
    for row in sorted(placements, key=lambda r: r['offset']):
        if fragments[-1]['role'] == row['role'] and fragments[-1]['bank'] == row['bank'] and \
           fragments[-1]['offset'] + len(fragments[-1]['data']) == row['offset']:
            fragments[-1]['data'] += row['data']
        else:
            fragments.append({k: row[k] for k in ('bank', 'PC', 'offset', 'data', 'role')})
    fragments.sort(key=lambda r: r['offset'])
    assert all(a['offset'] + len(a['data']) <= b['offset'] for a, b in zip(fragments, fragments[1:]))
    for row in fragments:
        for bank, lo, hi in RESERVED:
            assert max(row['offset'], off(bank, lo)) >= min(row['offset'] + len(row['data']), off(bank, hi))
    p.update(source=source, assembly=source, fragments=tuple(fragments), score=placements,
             bank=CORE_BANK, PC=START, free=free, private_ZP=0x7400,
             private_RAM=[0x7400, 0x74ee], paused=0x7420, modes=dict(InitTrack=12, Play=13),
             API_requests=(0, 1, 2, 3, 4), existing_E_writer=0xf641,
             admission_pending=True, authority_SHA256=AUTHORITY_SHA)
    p['symbols'].update(JMode=0x7380, JParam=0x731f, ScPaused=0x7420,
                        ScPrivateEngine=0x7400, OM23WriteApu=0xf641)
    p['instructions'] = [dict(row, bank=CORE_BANK) for row in p['instructions']]
    p['sources'] = dict(core=source)
    return p


@lru_cache(None)
def helper_preimages():
    old = Old.V3.program()
    return ((42, 0xbcb9, bytes(old['universal']['images']['OM24_UNIVERSAL_AUDIO'])),
            (103, 0xb812, bytes(old['helpers']['images']['OM24_PRE'])))


def preimage(bank, pc, n):
    at = off(bank, pc)
    if bank == 49 and off(49, START) <= at < at + n <= off(49, END):
        source, original, payload, spec = Dw.original()
        return bytes(payload[(pc & 8191):(pc & 8191) + n])
    for tag, lo, blob in helper_preimages():
        a = off(tag, lo)
        if a <= at < at + n <= a + len(blob):
            return blob[at - a:at - a + n]
    return Pa.preimage(bank, pc, n)


@lru_cache(None)
def rows():
    result = []
    for r in program()['fragments']:
        before = preimage(r['bank'], r['PC'], len(r['data']))
        result.append(dict(bank=r['bank'], PC=r['PC'], offset=r['offset'], before=before,
                           after=bytes(r['data']), role=r['role']))
    return tuple(result)


def plan(raw):
    raw = bytes(raw)
    assert H(raw) == PARENT
    result = rows()
    for r in result:
        assert raw[r['offset']:r['offset'] + len(r['before'])] == r['before'], ('Exact87fc preimage', r['bank'], hex(r['PC']))
    return result


def compose(raw):
    image = bytearray(raw)
    for r in plan(raw):
        image[r['offset']:r['offset'] + len(r['after'])] = r['after']
    return bytes(image)


def inverse(image):
    image = bytes(image)
    raw = bytearray(image)
    for r in rows():
        at = r['offset']
        assert image[at:at + len(r['after'])] == r['after']
        raw[at:at + len(r['before'])] = r['before']
    raw = bytes(raw)
    assert H(raw) == PARENT and compose(raw) == image
    return raw


def parent():
    raw = ROM.read_bytes()
    return raw if H(raw) == PARENT else inverse(raw)


if __name__ == '__main__':
    p = program()
    raw = parent()
    image = compose(raw)
    assert inverse(image) == raw
    print(json.dumps(dict(core_bytes=len(p['images']['SC_CORE']), score_bytes=sum(len(r['data']) for r in p['score']),
        native_init=p['symbols']['ScNativeInitTrack'], native_play=p['symbols']['ScNativePlay'],
        core_end=START + len(p['images']['SC_CORE']), candidate_SHA256=H(image), admitted=False), separators=(',', ':')), flush=True)
