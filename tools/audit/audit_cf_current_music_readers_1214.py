"""Current music-only CHR reader closure for the CF935..958 relocation.

Bind the actual generic loader/directory, every linked fragment header and
the Sunny mapper. Reject all target-page intersections. Classify the eight
new raw-MMIO byte patterns by complete source-bound current song records.
No source-tree recovery, emulator, ROM/art output or allocation grant.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import json

import incremental_music_1214 as Routes
import music_sonic_route_1214 as Sonic
import compose_sunny_events_1212 as Sunny
import component_music_archive_1213 as Archive

ROOT = Path(__file__).resolve().parents[2]
H = lambda data: sha256(data).hexdigest()
TARGET = set(range(935, 959))
CHR = 1048592
MUSIC = ROOT / 'docs/qa/music-eight-1214.json'
MUSIC_SHA = 'aa8f531c061488c9416cb650e4726f7d67d61aedb073ea784d590d8d767bcc9c'
BIAS = ROOT / 'docs/qa/music-bias-1213.json'
BIAS_SHA = '95dd2ae9ac3f5584a03c6a435b58ac3482632a748f0b210a46f031aae5caab41'
off = lambda bank, pc: 16 + bank * 8192 + (pc & 8191)


def decode_extent(raw, spans, banks):
    """Bound every current byte fetched until the typed full-bank return."""
    locations = (CHR + page * 1024 + pos for page, first, end in spans for pos in range(first, end))
    pages, count, hashes = set(), 0, []
    def fetch():
        nonlocal count
        at = next(locations)
        pages.add((at - CHR) // 1024)
        count += 1
        return raw[at]
    for _ in range(banks):
        output = bytearray()
        while len(output) < 8192:
            token = fetch()
            if token < 128:
                output.extend(fetch()for _ in range(token + 1))
            else:
                delta = ((token & 15) << 8) + fetch() - 4096
                size = 3 + ((token >> 4) & 7)
                if size == 10:
                    size = fetch()
                assert size and -len(output) <= delta < 0
                for _ in range(size):
                    output.append(output[delta])
        assert len(output) == 8192
        hashes.append(H(output))
    assert not TARGET.intersection(pages)
    return dict(bytes_consumed=count, physical_pages=sorted(pages), output_bank_SHA256=hashes,
                no_extent_exhaustion=True, target_intersections=[])


def data_patterns(raw):
    assert H(BIAS.read_bytes()) == BIAS_SHA
    rows = {row['id']:row for row in json.loads(BIAS.read_bytes())['rows']}
    root = off(38, 0xC0FC)
    patterns = ((53, 0xA08E, 17, '1e2851'), (53, 0xBF0C, 18, '5e2b51'),
                (114, 0xB221, 24, '1e2451'), (114, 0xB5EA, 24, '1e2451'),
                (114, 0xB97B, 24, '1e2451'), (114, 0xB26B, 24, '0e2451'),
                (114, 0xB633, 24, '0e2451'), (114, 0xB9C4, 24, '0e2451'))
    bound = {}
    result = []
    for bank, pc, identity, expected in patterns:
        row = rows[identity]
        source_bank = raw[root + identity]
        source_pc = raw[root + 66 + identity] | raw[root + 132 + identity] << 8
        start = off(source_bank, source_pc)
        end = start + row['bytes']
        blob = raw[start:end]
        assert H(blob) == row['encoded'], ('Current source-song record', identity)
        at = off(bank, pc)
        assert start <= at and at + 3 <= end and raw[at:at + 3] == bytes.fromhex(expected)
        bound[identity] = dict(file_half_open=[start, end], encoded_SHA256=H(blob),
                               current_descriptor=[source_bank, source_pc], decoded_SHA256=row['decoded'])
        result.append(dict(bank=bank, PC=pc, bytes=expected, source_record=identity,
                           classification='Compressed song token bytes, no executable instruction boundary'))
    return dict(passed=True, patterns=result, complete_current_records=bound,
                descriptor_table=[38, 0xC0FC], source_data_boundary_receipt=str(BIAS.relative_to(ROOT)))


def generic(raw):
    assert H(MUSIC.read_bytes()) == MUSIC_SHA
    tracks = json.loads(MUSIC.read_bytes())['tracks']
    directories = {name:(1 if name in ('SHINOBI', 'GB PIT') else 2,
                         [tuple(tracks[name]['parts'][0][:2])]) for name in Routes.NAMES if name in tracks}
    obj = Routes.routes(directories, transform=Sonic.route)
    z = obj['symbols']
    # The final Jay/bass rebuild changed three directory offsets after the
    # retained initial eight-score manifest. Bind current immutable table
    # entries, then reassemble the complete current opcode/data image.
    ext_at = CHR + 493 * 1024 + 512
    names = [name for name in Routes.NAMES if name in tracks]
    fixed_count = sum(len(parts) for _, parts in Routes.C.I.FIXED)
    current_directories = {}
    for i, name in enumerate(names, fixed_count):
        meta = raw[ext_at + z['Meta'] - 0xDC00 + i]
        lower = raw[ext_at + z['Lower'] - 0xDC00 + i]
        page, start = lower + 256 * (meta & 3), (meta & 252) << 3
        assert page == directories[name][1][0][0], (name, 'Unexpected current root page')
        current_directories[name] = (directories[name][0], [(page, start)])
    obj = Routes.routes(current_directories, transform=Sonic.route)
    assert obj['symbols'] == z
    hook, ext = bytes(obj['images']['HOOK']), bytes(obj['images']['EXT'])
    at = off(14, Routes.S.START)
    actual = raw[at:at + len(hook)]
    assert actual == hook, ('Actual generic music loader/directory changed',
                           [(hex(Routes.S.START + i), a, b)for i,(a,b)in enumerate(zip(actual,hook))if a!=b][:20])
    # The extension is recopied before every cold entry, so its mutable Meta/
    # Lower cells begin at precisely this source-bound directory each time.
    actual_ext = raw[ext_at:ext_at + len(ext)]
    assert actual_ext == ext, ('Actual cold extension/directory', len(ext),
                              [(hex(0xDC00+i),a,b)for i,(a,b)in enumerate(zip(actual_ext,ext))if a!=b][:30])
    required = bytes.fromhex('a9018d3051a9ed8d27518d2b51')
    assert raw[off(14, 0xA4A5):off(14, 0xA4A5) + len(required)] == required
    # All allocated chained fragments retain their exact four-byte immutable
    # extent/next descriptor, including the two Sonic shared-tail cycles.
    sonic = tracks['SONIC']['parts']
    super_sonic = tracks['SUPER SONIC']['parts']
    common = 0
    while common < min(len(sonic), len(super_sonic)) and sonic[-1-common] == super_sonic[-1-common]:
        common += 1
    assert common == 14
    headers = {}
    domains = {}
    for name, row in tracks.items():
        parts = [tuple(v) for v in row['parts']]
        pages, visited = set(), set()
        page, start = current_directories[name][1][0]
        while (page, start) not in visited:
            assert len(visited) < 256 and 0 <= page < 1024 and start % 32 == 0 and start <= 992
            visited.add((page, start))
            where = CHR + page * 1024 + start
            actual = raw[where:where + 4]
            size = actual[0] | actual[1] << 8
            next_page = actual[2] | (actual[3] & 3) << 8
            next_start = (actual[3] & 252) << 3
            assert 0 < size <= 1020 and start + 4 + size <= 1024
            key = page, start
            if key in headers:
                assert headers[key] == actual
            headers[key] = actual
            pages.update((page, next_page))
            page, start = next_page, next_start
        assert pages == {p for p, s, size in parts}, (name, 'Current complete source page domain', pages)
        assert not TARGET.intersection(pages)
        domains[name] = sorted(pages)
    suffix = {name:sorted({page for page, start in pages})
              for name, (count, pages) in zip(('CELESTE', 'ARTHUR'), Routes.C.I.FIXED)}
    assert not any(TARGET.intersection(v) for v in suffix.values())
    # The legacy route is literal in the bound current hook. These fixed
    # source runs remain decoded by the current Sunny D9E1 reader; none can
    # acquire the CF carrier quadrant. The row directory handles all newer
    # sources above rather than extrapolating these old fixed cases.
    legacy = {'Sunny joint':list(range(743, 756)), 'CF music':list(range(308, 319)),
              'Mini music':list(range(111, 114)), 'CV3 music':list(range(476, 494)),
              'Sunny split constructor':list(Archive.PAGES)}
    assert not any(TARGET.intersection(v)for v in legacy.values())
    # Close fixed suffix/linear runs using every current compressed token up
    # to the exact8192-byte decoder return, not a guessed page-count bound.
    extents = {}
    for name, (count, parts) in zip(('CELESTE', 'ARTHUR'), Routes.C.I.FIXED):
        extents[name] = decode_extent(raw, [(page, start, 1024)for page,start in parts], count)
    extents['CF'] = decode_extent(raw, [(page,0,1024)for page in range(308,319)], 2)
    extents['MINI'] = decode_extent(raw, [(page,0,1024)for page in range(111,114)], 1)
    extents['CV3 core'] = decode_extent(raw, [(page,0,1024)for page in range(476,494)], 1)
    for i in range(3):
        offset = sum(Routes.S.PARTS[:i+1])
        page, start = 476 + offset // 1024, offset % 1024
        extents[f'CV3 score{i+1}'] = decode_extent(raw, [(page,start,1024)] + [(p,0,1024)for p in range(page+1,494)], 1)
    return dict(passed=True, actual_hook_bank=14, actual_hook_PC=Routes.S.START,
                hook_bytes=len(hook), hook_SHA256=H(hook), extension_page=493,
                extension_offset=512, extension_bytes=len(ext), extension_SHA256=H(ext),
                directory_labels={name:z[name]for name in ('StreamStart', 'Meta', 'Lower', 'Fetch', 'Route')},
                actual_current_directories=current_directories,
                source_bound_chained_headers=len(headers), Sonic_shared_tail_fragments=common,
                chained_domains=domains, fixed_suffix_domains=suffix, legacy_source_domains=legacy,
                actual_fixed_suffix_and_linear_extent_decodes=extents,
                target_intersections=[], mapper_sites=[0xA4AC, 0xA4AF],
                source='Actual source assembly plus all immutable initialized fragment headers. No arbitrary descriptor or raw index tuple.')


def sunny(raw):
    obj = Sunny.boot_component((0x53, 0x59, 11, 3))
    blob = bytes(obj['images']['SY_ROM_BOOT'])
    start = Sunny.Cache.RomBoot.START
    actual = raw[off(62, start):off(62, start) + len(blob)]
    assert actual == blob, ('Current Sunny cold bootstrap', [(hex(start+i),a,b)for i,(a,b)in enumerate(zip(actual,blob))if a!=b][:12])
    assert raw[off(62,0xA1AB):off(62,0xA1AB)+15] == bytes.fromhex('a9048d1351a9028d3051a9e78d2751')
    assert 2 * 256 + 0xE7 == 743
    return dict(passed=True, actual_bank=62, PC=start, bytes=len(blob), SHA256=H(blob),
                mapper_sites=[0xA1B7, 0xA1BA], first_page=743, archive_pages=[743,756],
                current_cookie=[83,89,11,3], actual_byte_count=1024,
                target_intersections=[], source='Exact current versioned bootstrap, literal5130=2/5127=512B=E7. Copy+readback never changes source page.')


def review(raw):
    return dict(passed=True, source_only=True, input_SHA256=H(raw), target=[935,959],
                raw_RMW_data_boundaries=data_patterns(raw), generic=generic(raw), Sunny=sunny(raw),
                ROM_files=0, new_art_files=0, allocation_granted=False,
                bindings={str(Path(p).resolve().relative_to(ROOT)):H(Path(p).read_bytes())for p in
                          (__file__, Routes.__file__, Sonic.__file__, Sunny.__file__, Archive.__file__, MUSIC, BIAS)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result=review(raw)
    path=args.output/'receipt.json'
    aggregate=json.loads(path.read_bytes())
    aggregate['CF_current_music_CHR_readers']=result
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print('CF_CURRENT_MUSIC_CHR_READERS',json.dumps(dict(passed=result['passed'],raw_patterns=8,
        headers=result['generic']['source_bound_chained_headers'],directory=result['generic']['directory_labels']),separators=(',',':')),flush=True)


if __name__=='__main__':
    main()
