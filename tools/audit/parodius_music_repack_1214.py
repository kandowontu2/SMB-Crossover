"""Rebind linked Parodius 8x16 patterns without writing a cartridge."""
from pathlib import Path
from hashlib import sha256
import json
from screen_music_suffixes_1214 import source, values, number, record
from special_music_repack_1214 import positions, unique

ROOT = Path(__file__).resolve().parents[2]
ROM = Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
CHR = 1048592
OUT = ROOT / 'build/parodius-music-repack-1214/proof.json'
RECEIPT = ROOT / 'docs/qa/parodius-music-repack-1214.json'
H = lambda value: sha256(value).hexdigest()


def physical(bank, pc):
    assert 0 <= bank < 128 and 0xc000 <= pc < 0xe000, (bank, hex(pc))
    return 16 + bank * 8192 + pc - 0xc000


def original_aliases():
    data = (ROOT / 'chr/characters/parodius.chr').read_bytes()
    assert len(data) == 192 * 1024 and H(data) == 'a65cea50ae03ac7e79f56b07c375b891f0baad3f37b537a19e8c9f8ced15d2ef'
    unique_pages = []
    aliases = {}
    for p in range(192):
        page = data[p * 1024:(p + 1) * 1024]
        if page not in unique_pages:
            unique_pages.append(page)
        aliases[832 + p] = 832 + unique_pages.index(page)
    assert len(unique_pages) == 36
    return data, aliases


def reserved():
    dispatch = ROOT / 'docs/qa/silius-dispatch-1214.json'
    q = json.loads(dispatch.read_bytes())
    result = set(range(743, 756))
    for _, parts in q['stats']['directory'].values():
        result.update(p for p, _ in parts)
    return result, dict(path=str(dispatch.relative_to(ROOT)), hash=H(dispatch.read_bytes()))


def analyze(raw):
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    text = source('parodius_art.inc')
    art, aliases = original_aliases()
    selectors = {}
    expected = bytearray()
    for role in ('Body', 'Special', 'Pickup'):
        lo = list(map(number, values(text, 'PnPool' + role + 'Lo')))
        hi = list(map(number, values(text, 'PnPool' + role + 'Hi')))
        assert len(lo) == len(hi) == 18
        pages = [aliases[a + b * 256] for a, b in zip(lo, hi)]
        if role == 'Special':
            # The installed compact layout already routes the empty final
            # weapon page to the native blank page. Preserve that grant.
            assert pages[17] == 846 and not any(art[(210 - 64) * 1024:(211 - 64) * 1024])
            assert not any(raw[CHR + 21 * 1024:CHR + 22 * 1024])
            pages[17] = 21
        selectors[role] = pages
        expected.extend(p & 255 for p in pages)
        expected.extend(p >> 8 for p in pages)
    table = unique(raw, expected)
    pointer = table - 90
    banks = raw[pointer:pointer + 18]
    pool_lo = raw[pointer + 18:pointer + 36]
    pool_hi = raw[pointer + 36:pointer + 54]
    high_lo = raw[pointer + 54:pointer + 72]
    high_hi = raw[pointer + 72:pointer + 90]
    linked = []
    used = {}
    for pool in range(18):
        names = values(text, f'PnPool{pool}Lo')
        assert [p[1:] for p in names] == [p[1:] for p in values(text, f'PnPool{pool}Hi')]
        lo = physical(banks[pool], pool_lo[pool] | pool_hi[pool] << 8)
        high = physical(banks[pool], high_lo[pool] | high_hi[pool] << 8)
        for index, label in enumerate(names):
            pc = raw[lo + index] | raw[high + index] << 8
            at = physical(banks[pool], pc)
            expected_record = record(text, label[1:])
            assert raw[at:at + len(expected_record)] == expected_record, (pool, index, label, hex(pc))
            assert expected_record[0] % 4 == 0 and len(expected_record) == 1 + expected_record[0]
            linked.append((pool, index, label[1:], at, expected_record))
            for offset in range(1, len(expected_record), 4):
                tile = expected_record[offset]
                window = (tile >> 6) + 4 * (tile & 1)
                assert window in (0, 6, 7), (pool, label, tile, window)
                role = {0: 'Body', 6: 'Special', 7: 'Pickup'}[window]
                page = selectors[role][pool]
                slot = tile & 62
                actual = raw[CHR + page * 1024 + slot * 16:CHR + page * 1024 + slot * 16 + 32]
                original_page = ((list(map(number, values(text, 'PnPool' + role + 'Lo')))[pool]
                                  + 768) - 832)
                original_pattern = art[original_page * 1024 + slot * 16:original_page * 1024 + slot * 16 + 32]
                assert actual == original_pattern, (pool, role, page, slot)
                used.setdefault(page, {})[slot] = actual
    forbidden, reservation = reserved()
    return dict(table=table, pointer=pointer, banks=list(banks), selectors=selectors,
                linked=linked, used=used, forbidden=forbidden, reservation=reservation,
                aliases=aliases)


def flip(pattern, flags):
    result = bytearray(32)
    reverse = lambda value: int(f'{value:08b}'[::-1], 2)
    for y in range(16):
        to = 15 - y if flags & 128 else y
        for plane in range(2):
            value = pattern[(y // 8) * 16 + y % 8 + plane * 8]
            result[(to // 8) * 16 + to % 8 + plane * 8] = reverse(value) if flags & 64 else value
    return bytes(result)


def canonical(pattern):
    return min((flip(pattern, flags), flags) for flags in (0, 64, 128, 192))


def groups(plan, transformed=False):
    pages = {p: {canonical(image)[0] if transformed else image for image in images.values()}
             for p, images in plan['used'].items() if p not in plan['forbidden']}
    bins = [{p} for p in pages]
    while True:
        options = []
        for i in range(len(bins)):
            left = set().union(*(pages[p] for p in bins[i]))
            for j in range(i + 1, len(bins)):
                right = set().union(*(pages[p] for p in bins[j]))
                union = left | right
                if len(union) <= 32:
                    options.append((len(left & right), -len(union), i, j))
        if not options:
            break
        _, _, i, j = max(options)
        bins[i] |= bins[j]
        del bins[j]
    return sorted([sorted(g) for g in bins], key=lambda g: g[0])


def build(raw, *, parent_sha=None):
    if parent_sha is not None:
        assert H(raw) == parent_sha
    p = analyze(raw)
    changes = ((835, 850, 859), (853, 855))
    assert all(page not in p['forbidden'] for group in changes for page in group)
    art, aliases = original_aliases()
    dense = {}
    for old, new in aliases.items():
        dense[new] = art[(old - 832) * 1024:(old - 831) * 1024]
    # Full-page preimages prevent this transform from erasing any later
    # soundtrack stored in a formerly blank graphics tail.
    for group in changes:
        for page in group:
            assert raw[CHR + page * 1024:CHR + (page + 1) * 1024] == dense[page], ('Occupied graphics page', page)
    out = bytearray(raw)
    maps, destinations, freed, packed = {}, {}, [], []
    for group in changes:
        images = []
        for page in group:
            destinations[page] = group[0]
            for slot, image in sorted(p['used'][page].items()):
                if image not in images:
                    images.append(image)
                maps[page, slot] = images.index(image) * 2
        assert len(images) <= 32
        at = CHR + group[0] * 1024
        out[at:at + 1024] = b''.join(images).ljust(1024, b'\0')
        for page in group[1:]:
            at = CHR + page * 1024
            out[at:at + 1024] = bytes(1024)
            freed.append(page)
        packed.append(dict(pages=list(group), destination=group[0], patterns=len(images)))
    patched = {}
    for pool, index, label, at, b in p['linked']:
        for offset in range(1, len(b), 4):
            tile = b[offset]
            window = (tile >> 6) + 4 * (tile & 1)
            role = {0: 'Body', 6: 'Special', 7: 'Pickup'}[window]
            page = p['selectors'][role][pool]
            if page not in destinations:
                continue
            value = (tile & 193) | maps[page, tile & 62]
            if at + offset in patched:
                assert patched[at + offset] == value, ('Shared record disagreement', pool, label, offset)
            patched[at + offset] = value
            out[at + offset] = value
    selector_cells = set()
    for role_index, role in enumerate(('Body', 'Special', 'Pickup')):
        for pool, page in enumerate(p['selectors'][role]):
            if page not in destinations:
                continue
            page = destinations[page]
            low = p['table'] + role_index * 36 + pool
            high = low + 18
            out[low], out[high] = page & 255, page >> 8
            selector_cells.update((low, high))
    compared = 0
    for pool, index, label, at, b in p['linked']:
        assert out[at] == b[0]
        for offset in range(1, len(b), 4):
            oldtile, newtile = b[offset], out[at + offset]
            assert out[at + offset + 1:at + offset + 4] == b[offset + 1:offset + 4]
            window = (oldtile >> 6) + 4 * (oldtile & 1)
            assert (newtile >> 6) + 4 * (newtile & 1) == window
            role = {0: 'Body', 6: 'Special', 7: 'Pickup'}[window]
            oldpage = p['selectors'][role][pool]
            role_index = ('Body', 'Special', 'Pickup').index(role)
            low = p['table'] + role_index * 36 + pool
            newpage = out[low] | out[low + 18] << 8
            a = CHR + oldpage * 1024 + (oldtile & 62) * 16
            z = CHR + newpage * 1024 + (newtile & 62) * 16
            assert raw[a:a + 32] == out[z:z + 32], (pool, label, offset, oldpage, newpage)
            compared += 1
    bank = (p['table'] - 16) // 8192
    table_pc = 0xa000 + (p['table'] - 16) % 8192
    readers = {}
    for column, name in enumerate(('BodyLo', 'BodyHi', 'SpecialLo', 'SpecialHi', 'PickupLo', 'PickupHi')):
        address = table_pc + 18 * column
        found = []
        for opcode in (0xbd, 0xb9, 0xbe):
            found += positions(raw, bytes((opcode, address & 255, address >> 8)), 16 + bank * 8192, 16 + (bank + 1) * 8192)
        assert len(found) == (3 if name == 'BodyLo' else 1), (name, found)
        readers[name] = sorted(found)
    allowed_prg = set(patched) | selector_cells
    assert all(i in allowed_prg for i, (a, b) in enumerate(zip(raw[:CHR], out[:CHR])) if a != b)
    affected = {p for group in changes for p in group}
    assert all((i - CHR) // 1024 in affected for i in range(CHR, len(raw)) if raw[i] != out[i])
    for page in p['forbidden']:
        at = CHR + page * 1024
        assert out[at:at + 1024] == raw[at:at + 1024]
    assert not affected & {847, 856, 867}, 'Death graphics must remain literal'
    result = bytes(out)
    return result, dict(passed=True, parent=H(raw), candidate=H(result),
                        freed_pages=sorted(freed), freed_bytes=1024 * len(freed),
                        groups=packed, records=len(p['linked']), sprite_parts=compared,
                        remapped_cells=len(patched), physical_table=p['table'],
                        selector_readers=readers, reservation=p['reservation'],
                        preserved_reserved_pages=sorted(p['forbidden']),
                        source_recipe_SHA256=H(Path(__file__).read_bytes()),
                        source_art_SHA256=H(art),
                        scope='Static actual-pointer/record/selector and full 8x16 pattern preservation. Three pickup/weapon pages only; no code/RAM/cycle changes. All listed Silius reservations and death pages literal. No Mesen or full runtime publisher qualification.')


def main():
    raw = ROM.read_bytes()
    _, report = build(raw)
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, indent=2) + '\n')
    RECEIPT.write_bytes(OUT.read_bytes())
    print(report, flush=True)


if __name__ == '__main__':
    main()
