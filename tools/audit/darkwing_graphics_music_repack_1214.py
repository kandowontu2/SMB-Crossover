"""Pack linked Darkwing body poses; preserve each displayed 8x16 part."""
from pathlib import Path
from hashlib import sha256
import json
from screen_music_suffixes_1214 import source, values, number, record
from special_music_repack_1214 import unique, positions
from parodius_music_repack_1214 import reserved, canonical, flip

ROOT = Path(__file__).resolve().parents[2]
ROM = Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
CHR = 1048592
OUT = ROOT / 'build/darkwing-graphics-music-repack-1214/proof.json'
RECEIPT = ROOT / 'docs/qa/darkwing-graphics-music-repack-1214.json'
H = lambda value: sha256(value).hexdigest()


def analyze(raw):
    text = source('darkwing_art.inc')
    art = (ROOT / 'chr/characters/darkwing.chr').read_bytes()
    assert len(art) == 28 * 1024
    pages = list(map(number, values(text, 'DwPoseBankLo')))
    assert len(pages) == 71
    table = unique(raw, bytes(pages))
    bank = (table - 16) // 8192
    ptr = table - 4 * len(pages)
    rows = []
    forbidden, reservation = reserved()
    forbidden.add(300)  # Retain the prior generic-tail audit's exclusion.
    for i, low in enumerate(pages):
        page = 256 + low
        expected_page = art[(page - 276) * 1024:(page - 275) * 1024]
        body = raw[CHR + page * 1024:CHR + (page + 1) * 1024]
        assert body == expected_page, ('Occupied or unbound Darkwing page', page)
        records = []
        for side, bias in (('L', 0), ('R', 2 * len(pages))):
            name = values(text, 'DwPose' + side + 'Lo')[i][1:]
            pc = raw[ptr + bias + i] | raw[ptr + bias + len(pages) + i] << 8
            assert 0xc000 <= pc < 0xe000
            at = 16 + bank * 8192 + pc - 0xc000
            data = record(text, name)
            assert raw[at:at + len(data)] == data, (i, side, name, hex(pc))
            assert len(data) == 1 + data[0] and not data[0] % 4
            for offset in range(1, len(data), 4):
                tile = data[offset]
                assert not tile & 1 and tile < 64, (i, side, tile)
            records.append((side, name, at, data))
        patterns = {canonical(body[data[offset] * 16:data[offset] * 16 + 32])[0]
                    for _, _, _, data in records for offset in range(1, len(data), 4)}
        rows.append(dict(index=i, page=page, records=records, patterns=patterns,
                         table_cell=table + i))
    return dict(table=table, bank=bank, rows=rows, forbidden=forbidden,
                reservation=reservation, art=art)


def pack(rows):
    pending = sorted(range(len(rows)), key=lambda i: (-len(rows[i]['patterns']), i))
    result = []
    while pending:
        patterns, group = set(), []
        while pending:
            fits = [i for i in pending if len(patterns | rows[i]['patterns']) <= 32]
            if not fits:
                break
            chosen = max(fits, key=lambda i: (len(patterns & rows[i]['patterns']), len(rows[i]['patterns']), -i))
            patterns |= rows[chosen]['patterns']
            group.append(chosen)
            pending.remove(chosen)
        result.append((patterns, group))
    return result


def displayed(pattern, attr):
    # Decode from raw planes independently of canonical()/flip().
    return bytes(((pattern[(row // 8) * 16 + row % 8] >> bit) & 1)
                 | (((pattern[(row // 8) * 16 + row % 8 + 8] >> bit) & 1) << 1)
                 for y in range(16) for row in [15 - y if attr & 128 else y]
                 for bit in (range(8) if attr & 64 else range(7, -1, -1)))


def build(raw, *, parent_sha=None):
    if parent_sha is not None:
        assert H(raw) == parent_sha
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    p = analyze(raw)
    rows = [r for r in p['rows'] if r['page'] not in p['forbidden']]
    pools = pack(rows)
    original_pages = sorted({r['page'] for r in rows})
    assert len(original_pages) == 23 and len(pools) == 19
    targets = original_pages[:len(pools)]
    freed = original_pages[len(pools):]
    out = bytearray(raw)
    patched = {}
    table_cells = set()
    groups = []
    for page, (patterns, indexes) in zip(targets, pools):
        patterns = sorted(patterns)
        at = CHR + page * 1024
        out[at:at + 1024] = b''.join(patterns).ljust(1024, b'\0')
        for i in indexes:
            row = rows[i]
            out[row['table_cell']] = page - 256
            table_cells.add(row['table_cell'])
            for side, name, at, data in row['records']:
                for offset in range(1, len(data), 4):
                    tile = data[offset]
                    base = CHR + row['page'] * 1024 + tile * 16
                    image, flags = canonical(raw[base:base + 32])
                    pair = 2 * patterns.index(image), data[offset + 1] ^ flags
                    if at + offset in patched:
                        assert patched[at + offset] == pair
                    patched[at + offset] = pair
                    out[at + offset:at + offset + 2] = bytes(pair)
        groups.append(dict(page=page, patterns=len(patterns), poses=[rows[i]['index'] for i in indexes]))
    for page in freed:
        at = CHR + page * 1024
        out[at:at + 1024] = bytes(1024)
    parts = records = 0
    for row in p['rows']:
        page = 256 + out[row['table_cell']]
        for side, name, at, data in row['records']:
            assert out[at] == data[0]
            records += 1
            for offset in range(1, len(data), 4):
                before, after = data[offset], out[at + offset]
                oldattr, newattr = data[offset + 1], out[at + offset + 1]
                assert not after & 1 and after < 64
                assert oldattr & 63 == newattr & 63
                assert out[at + offset + 2:at + offset + 4] == data[offset + 2:offset + 4]
                old_at = CHR + row['page'] * 1024 + before * 16
                new_at = CHR + page * 1024 + after * 16
                assert displayed(raw[old_at:old_at + 32], oldattr) == displayed(out[new_at:new_at + 32], newattr), (row['index'], side, offset)
                parts += 1
    # Bind every live bank/pointer reader to the actual linked metadata.
    base = 0xc000 + (p['table'] - 16) % 8192
    readers = {}
    for name, offset in (('Chr', 0), ('LLo', -284), ('LHi', -213), ('RLo', -142), ('RHi', -71)):
        pc = base + offset
        found = positions(raw, bytes((0xbd, pc & 255, pc >> 8)), 16 + 67 * 8192, 16 + 68 * 8192)
        assert len(found) == 1, (name, found)
        readers[name] = found[0]
    publish = positions(raw, bytes.fromhex('ad086ba201a000'), 16 + 67 * 8192, 16 + 68 * 8192)
    assert len(publish) == 1, publish
    allowed = table_cells | set(patched) | {a + 1 for a in patched}
    assert all(i in allowed for i, (a, b) in enumerate(zip(raw[:CHR], out[:CHR])) if a != b)
    assert all((i - CHR) // 1024 in original_pages for i in range(CHR, len(raw)) if raw[i] != out[i])
    for page in p['forbidden']:
        at = CHR + page * 1024
        assert out[at:at + 1024] == raw[at:at + 1024]
    result = bytes(out)
    return result, dict(passed=True, parent=H(raw), candidate=H(result),
                        freed_pages=freed, freed_bytes=len(freed) * 1024,
                        target_pages=targets, groups=groups,
                        records=records, sprite_parts=parts, modified_parts=len(patched),
                        table=p['table'], metadata_readers=readers, body_publisher=publish[0],
                        reserved_literal=sorted(p['forbidden']), reservation=p['reservation'],
                        source_recipe_SHA256=H(Path(__file__).read_bytes()), source_art_SHA256=H(p['art']),
                        scope='Static linked Darkwing body/pointer/page records; independently decoded complete displayed 8x16 parts. Pose order, palettes, priority, coordinates and record lengths unchanged; H/V attributes compensate exact pattern reflections. All weapons, reserved pages and page300 literal. No Mesen/full runtime qualification.')


def main():
    raw = ROM.read_bytes()
    _, report = build(raw)
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, indent=2) + '\n')
    RECEIPT.write_bytes(OUT.read_bytes())
    print(report, flush=True)


if __name__ == '__main__':
    main()
