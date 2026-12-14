"""Repack Mega Man body pages while retaining their shared buster prefix.

Replace mega_music_repack_1214.build with this function. Input must be the
pre-Mega parent; other independent graphics repacks may already be present.
"""
from pathlib import Path
from hashlib import sha256
import json
import mega_music_repack_1214 as M
from screen_music_suffixes_1214 import source, record

ROOT, ROM, CHR = M.ROOT, M.ROM, M.CHR
OUT = ROOT / 'build/mega-buster-fix-1214/proof.json'
RECEIPT = ROOT / 'docs/qa/mega-buster-fix-1214.json'
H = lambda value: sha256(value).hexdigest()


def partition(sets):
    pending = set(sets)
    groups = []
    while pending:
        images, group = set(), []
        while pending:
            fits = [bank for bank in pending if len(images | sets[bank]) <= 19]
            if not fits:
                break
            bank = max(fits, key=lambda b: (len(images & sets[b]), len(sets[b]), -b))
            images |= sets[bank]
            group.append(bank)
            pending.remove(bank)
        groups.append(group)
    assert len(groups) == 13
    return groups


def build(raw, *, parent_sha=None):
    if parent_sha is not None:
        assert H(raw) == parent_sha
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    banks, rows, linked = M.linked(raw)
    map_at = 16 + 127 * 8192 + 0xe36
    legacy = raw[map_at:map_at + 256]
    assert list(legacy[64:89]) == list(range(53, 78))
    logical = tuple(i for i in range(64, 89) if i != 73)
    prefix_at = CHR + 53 * 1024
    prefix = [raw[prefix_at + i * 32:prefix_at + (i + 1) * 32] for i in range(13)]
    assert len(set(prefix)) == 13
    art = (ROOT / 'chr/characters/crossover-megaman-mmc5.chr').read_bytes()
    for page in M.ACTIVE:
        at = CHR + page * 1024
        assert raw[at:at + 1024] == art[(page - 53) * 1024:(page - 52) * 1024]
        assert raw[at:at + 416] == b''.join(prefix)
    maps = []
    for bank in M.MIRRORS:
        at = 16 + bank * 8192 + 0xe36
        assert raw[at:at + 256] == legacy
        maps.append(at)
    assert M.positions(raw, legacy) == maps
    assert all([i for i, p in enumerate(legacy) if p == page] == [page + 11] for page in M.ACTIVE)
    # Every legal basic/medium/full-power body-window projectile is linked
    # separately from the 68 body poses and is deliberately left literal.
    text = source('megaman_metasprites.inc')
    buster = []
    used = set()
    for number in range(1, 6):
        index = M.ID + 68 + number - 1
        left = raw[linked['left_low'] + index] | raw[linked['left_high'] + index] << 8
        for side in ('Left', 'Right'):
            data = record(text, f'MmMM_BULLET_{number}{side}')
            pc = left + (raw[linked['right_delta'] + index] if side == 'Right' else 0)
            at = 16 + 12 * 8192 + pc - 0xc000
            assert raw[at:at + len(data)] == data
            assert len(data) == data[0] + 1 and not data[0] % 4
            assert all((tile >> 6) + 4 * (tile & 1) == 0 for tile in data[1::4])
            used.update(data[1::4])
            buster.append((number, side, at, data))
    assert used == set(range(0, 26, 2))
    sets = {}
    for bank in logical:
        images = set()
        for _, b, _, _, data in rows:
            if b != bank:
                continue
            for tile in data[1::4]:
                if (tile >> 6) + 4 * (tile & 1):
                    continue
                at = CHR + legacy[bank] * 1024 + (tile & 62) * 16
                images.add(raw[at:at + 32])
        sets[bank] = images - set(prefix)
    groups = partition(sets)
    keep = list(M.ACTIVE[:len(groups)])
    freed = [page for page in M.ACTIVE if page not in keep]
    out = bytearray(raw)
    destinations, slots, packed = {}, {}, []
    for group, page in zip(groups, keep):
        patterns = list(prefix)
        for bank in group:
            destinations[bank] = page
            for _, b, _, _, data in rows:
                if b != bank:
                    continue
                for tile in data[1::4]:
                    if (tile >> 6) + 4 * (tile & 1):
                        continue
                    at = CHR + legacy[bank] * 1024 + (tile & 62) * 16
                    image = raw[at:at + 32]
                    if image not in patterns:
                        patterns.append(image)
                    slots[bank, tile & 62] = 2 * patterns.index(image)
        assert len(patterns) <= 32
        at = CHR + page * 1024
        out[at:at + 1024] = b''.join(patterns).ljust(1024, b'\0')
        packed.append(dict(page=page, logical_banks=group, patterns=len(patterns),
                           unused_tail=(1024 - len(patterns) * 32)))
    changed = set()
    for _, bank, _, at, data in rows:
        if bank not in destinations:
            continue
        for offset in range(1, len(data), 4):
            tile = data[offset]
            if (tile >> 6) + 4 * (tile & 1):
                continue
            out[at + offset] = slots[bank, tile & 62]
            changed.add(at + offset)
    for at in maps:
        for bank, page in destinations.items():
            out[at + bank] = page
    for page in freed:
        at = CHR + page * 1024
        out[at:at + 1024] = bytes(1024)
    body_parts = 0
    for _, bank, _, at, data in rows:
        assert out[at] == data[0]
        for offset in range(1, len(data), 4):
            tile, new = data[offset], out[at + offset]
            assert out[at + offset + 1:at + offset + 4] == data[offset + 1:offset + 4]
            if bank not in destinations or (tile >> 6) + 4 * (tile & 1):
                assert tile == new
                continue
            old = CHR + legacy[bank] * 1024 + (tile & 62) * 16
            new_at = CHR + out[map_at + bank] * 1024 + (new & 62) * 16
            assert raw[old:old + 32] == out[new_at:new_at + 32]
            body_parts += 1
    for page in keep:
        assert out[CHR + page * 1024:CHR + page * 1024 + 416] == b''.join(prefix)
    for _, _, at, data in buster:
        assert out[at:at + len(data)] == data
    for page in (62, 91, 117, 118, 119, 244, 245, 246):
        at = CHR + page * 1024
        assert out[at:at + 1024] == raw[at:at + 1024]
    allowed = changed | {at + bank for at in maps for bank in destinations}
    assert all(i in allowed for i, (a, b) in enumerate(zip(raw[:CHR], out[:CHR])) if a != b)
    assert all((i - CHR) // 1024 in M.ACTIVE for i in range(CHR, len(raw)) if raw[i] != out[i])
    result = bytes(out)
    return result, dict(passed=True, parent=H(raw), candidate=H(result),
                        groups=packed, keep_pages=keep, freed_pages=freed, freed_bytes=len(freed) * 1024,
                        buster_tiles=sorted(used), buster_patterns=13, buster_prefix_bytes=416,
                        buster_records=len(buster), body_records=len(rows), body_parts=body_parts,
                        remapped_cells=len(changed), linked=linked, map_offsets=maps,
                        prefix_hash=H(b''.join(prefix)), source_recipe_SHA256=H(Path(__file__).read_bytes()),
                        dependency_SHA256=H(Path(M.__file__).read_bytes()),
                        scope='Replacement original-body repack preserving all13 shared buster patterns at literal slots00..18 on every keeper. All68 body poses/both facings and linked bullet1..5 bytes/pixels preserved. No new CHR window, code, RAM or projectile behavior. No Mesen/full runtime qualification.')


if __name__ == '__main__':
    _, report = build(ROM.read_bytes())
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, indent=2) + '\n')
    RECEIPT.write_bytes(OUT.read_bytes())
    print(report['freed_pages'], report['body_parts'], report['groups'], flush=True)
