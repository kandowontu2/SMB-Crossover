"""Exact native/recorded P2 body inputs; no ROM writes or new resource lease."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import re

STATES = ('idle', 'walk1', 'walk2', 'walk3', 'rise', 'fall', 'attack')
NAMES = ('ALUCARD', 'ANDRE THE GIANT', 'ARTHUR', 'BAM BAM BIGELOW', 'BEANS',
         'BOB', 'BUB', 'BURNS', 'DARKWING DUCK', 'DOC LOUIS', 'EXCITEBIKE',
         'GETSU FUMA', 'GOKU', 'GRANT', 'HONKY TONK MAN', 'HULK HOGAN', 'IRON',
         'KAMIKAZE MARIO', 'KARNOV', 'LITTLE MAC', 'MEGA GIANT MARIO',
         'META KNIGHT', 'METAL STORM', 'MIKE TYSON', 'MINI MARIO', 'MR GIMMICK',
         'OCTOPUS', 'PRINCE PERSIA', 'QUICK MAN', 'RANDY SAVAGE', 'RASH',
         'ROGUE DAWN', 'SHINOBI', 'SMB1 BOWSER', 'SMB3 BOWSER', 'SMB3 LUIGI',
         'SMB3 MARIO', 'SMB3 PEACH', 'SMB3 TOAD', 'SMITH', 'SONIC', 'SUPER SONIC',
         'SUPERMAAA MARIO', 'SYPHA', 'TED DIBIASE', 'THOMAS', 'VIC VIPER', 'ZITZ')
assert tuple(sorted(NAMES)) == NAMES and len(NAMES) == 48


def blocks(path):
    return text_blocks(Path(path).read_text())


def text_blocks(text):
    labels = list(re.finditer(r'^([A-Za-z_][A-Za-z_0-9]*):', text, re.M))
    return {m[1]: text[m.end():labels[i + 1].start() if i + 1 < len(labels) else len(text)]
            for i, m in enumerate(labels)}


def numeric(block):
    values = []
    for line in block.splitlines():
        line = line.partition(';')[0].strip()
        if not line.startswith('.byte '):
            continue
        line = line[6:]
        line = re.sub(r'MetaspriteVramOffset\{\$([0-9a-fA-F]+)\},\s*\{SPRITE_BANK_(\d+)\}',
                      lambda m: str(int(m[1], 16) + (int(m[2]) & 3) * 64 + (int(m[2]) >> 2)), line)
        for word in line.split(','):
            word = word.strip()
            assert re.fullmatch(r'-?\d+|\$[0-9a-fA-F]+', word), word
            values.append((int(word[1:], 16) if word.startswith('$') else int(word)) & 255)
    return bytes(values)


def signed(v):
    return (v + 128) % 256 - 128


class Atlas:
    def __init__(self, image):
        self.image = bytes(image)
        self.chr = self.image[16 + 128 * 8192:]
        assert len(self.chr) == 1024 * 1024
        self.lookup = defaultdict(dict)
        for page in range(1024):
            for tile in range(0, 64, 2):
                self.lookup[self.tile(page, tile)][page] = tile

    def tile(self, page, tile):
        at = page * 1024 + (tile & 62) * 16
        return self.chr[at:at + 32]

    def pack(self, data, pages):
        """Keep each native piece/attribute/bitmap; normalize the foot anchor."""
        assert data and data[0] == len(data) - 1 and data[0] % 4 == 0
        parts = [tuple(data[i:i + 4]) for i in range(1, len(data), 4)]
        assert 0 < len(parts) <= 63
        source = lambda t: pages[(t >> 6) + 4 * (t & 1)]
        choices = set.intersection(*(set(self.lookup[self.tile(source(t), t)])
                                     for t, _, _, _ in parts))
        if not choices:
            raise ValueError(('mixed pages', sorted({source(t) for t, _, _, _ in parts})))
        used = {source(t) for t, _, _, _ in parts}
        page = min(used & choices or choices)
        xs = [signed(x) for _, _, _, x in parts]
        origin = (min(xs) + max(xs) + 8) // 2 - 8
        feet = max(signed(y) for _, _, y, _ in parts)
        out = bytearray((page & 255, (page >> 8) * 64 + len(parts)))
        for t, attr, y, x in parts:
            tile = self.lookup[self.tile(source(t), t)][page]
            dy, dx = feet - signed(y), signed(x) - origin
            assert 0 <= dy < 64 and -128 <= dx < 128
            out.extend((tile | (attr & 192) | ((attr >> 5) & 1),
                        dy | ((attr & 3) << 6), dx & 255))
        # Every output part retains its original complete 8x16 pixel pair.
        for j, (t, attr, _, _) in enumerate(parts):
            code, dy, _ = out[2 + 3 * j:5 + 3 * j]
            assert self.tile(page, code) == self.tile(source(t), t)
            assert (code & 192) | ((code & 1) << 5) | (dy >> 6) == attr & 0xE3
        return bytes(out)

    def bind(self, path, label, pages):
        data = numeric(blocks(path)[label])
        assert data and len(data) == data[0] + 1 and data[0] % 4 == 0, label
        # Bind to actual supplied native bytes in the current PRG image.
        prg = self.image[16:16 + 128 * 8192]
        matches = []
        at = prg.find(data)
        while at >= 0:
            if at % 8192 + len(data) <= 8192:
                matches.append((at // 8192, 0xC000 + at % 8192))
            at = prg.find(data, at + 1)
        return self.pack(data, pages), dict(source=path, label=label, matches=matches,
                                           data_SHA256=sha256(data).hexdigest(),
                                           exact_PRG_record=bool(matches),
                                           pages=sorted(set(pages)))


def mirror(record):
    out = bytearray(record)
    for j in range(2, len(out), 3):
        out[j] ^= 64
        dx = 8 - signed(out[j + 2])
        assert -128 <= dx < 128
        out[j + 2] = dx & 255
    return bytes(out)


def blocked():
    """Original standing pieces/pages for the seven one-window blockers."""
    names = ('ALEX', 'RYAN', 'DONKEY KONG', 'DONKEY KONG JR', 'PENTAROU', 'ROLL', 'TWINBEE')
    rows = json.loads(Path('docs/qa/coop-partner-previews.json').read_text())['rows']
    result = {}
    for name in names:
        row = rows[name]
        parts = []
        for y, tile, attr, x in row['pieces']:
            page = row['pages'][(tile >> 6) + 4 * (tile & 1)]
            parts.append(dict(y=y, tile=tile & 62, page=page, attribute=attr, x=x,
                              raw_tile=tile))
        result[name] = dict(pages=sorted({p['page'] for p in parts}), pieces=parts,
                            scope='Recorded standing body only; animation requires a separate census.')
    return result


def flip_pair(pair, flags):
    """Exact NES 8x16 H/V transform, including vertical tile-half exchange."""
    assert len(pair) == 32 and not flags & ~192
    if flags & 64:
        pair = bytes(int(f'{v:08b}'[::-1], 2) for v in pair)
    if flags & 128:
        pair = pair[16:24][::-1] + pair[24:32][::-1] + pair[0:8][::-1] + pair[8:16][::-1]
    return pair


def extra_inputs(image):
    """Current bitmap/geometry inputs for seven new static frontends.

    DK and Jr use genuine supplied gameplay standing records. Their menu
    placeholder rows are deliberately excluded. Frozen inputs are read in
    memory, never extracted or recursively rehydrated.
    """
    import zipfile
    atlas = Atlas(image)
    inputs = {name: row for name, row in blocked().items()
              if name not in ('DONKEY KONG', 'DONKEY KONG JR')}
    archive = 'docs/qa/checkpoints/2026-10-28/dk-original-playable-leaf-component/frozen-source-packet.zip'
    with zipfile.ZipFile(archive) as z:
        member = 'build/dk-playable-assets-v3/dk-art.inc'
        text = z.read(member).decode()
        b = text_blocks(text)
        record = numeric(b['DkPose3'])
        pages = numeric(b['DkPosePages'])
        art = z.read('build/dk-playable-assets-v3/dk.chr')
    page = 820 + pages[3]
    assert page == 821 and record[0] == 48
    parts = []
    for j in range(1, len(record), 4):
        tile, attr, y, x = record[j:j + 4]
        expected = art[pages[3] * 1024 + tile * 16:pages[3] * 1024 + tile * 16 + 32]
        assert atlas.tile(page, tile) == expected
        parts.append(dict(tile=tile, page=page, attribute=attr, x=signed(x), y=signed(y)))
    inputs['DONKEY KONG'] = dict(pages=[page], pieces=parts,
        source=archive, member=member, label='DkPose3', source_SHA256=sha256(record).hexdigest(),
        scope='Original 48x32 gameplay idle pose; current CHR821 matches supplied native bitmap pairs. CHR823 is falling/menu artwork.')

    archive = 'docs/qa/checkpoints/2026-11-02/dkjr-source-core-v1/inputs.zip'
    with zipfile.ZipFile(archive) as z:
        body = z.read('generated/body.chr')
    receipt = 'docs/qa/checkpoints/2026-11-03/dkjr-menu-source-v118/inputs.zip'
    with zipfile.ZipFile(receipt) as z:
        idle = json.loads(z.read('build/dkjr-menu-current-1103-v1/current-input-v1.json'))['original_Jr_idle']
    assert idle['state']['state'] == 1 and idle['state']['pose'] == 80
    source = idle['OAM']
    assert len(source) == 32
    patterns = [body[t * 16:t * 16 + 32] for t in (80, 82, 84, 86)]
    choices = set.intersection(*(set(atlas.lookup[p]) for p in patterns)) & {959, 960, 961}
    assert choices == {960}, choices
    page = min(choices)
    parts = []
    for i, pattern in enumerate(patterns):
        y, tile, attr, x, y2, tile2, attr2, x2 = source[8 * i:8 * i + 8]
        assert y2 == y + 8 and tile2 == tile + 1 and attr2 == attr and x2 == x
        assert pattern == body[tile * 16:tile * 16 + 32]
        parts.append(dict(tile=atlas.lookup[pattern][page], page=page,
                          attribute=attr, x=x, y=y))
    inputs['DONKEY KONG JR'] = dict(pages=[page], pieces=parts,
        source=archive, member='generated/body.chr', original_active_receipt=receipt,
        source_SHA256=sha256(bytes(source)).hexdigest(),
        scope='Original active-stage standing pose80, four validated vertical 8x8 pairs. These exact current pairs are CHR960 tiles16/18/20/22, not the shared DK menu placeholder.')
    assert len(inputs) == 7
    return inputs


def repack_seven(image, *, pages=(1017, 1018), max_bytes=1536):
    """Source proposal: place canonical pairs downwards from two page ends."""
    from itertools import product
    assert len(pages) == 2 and pages[0] != pages[1]
    atlas = Atlas(image)
    inputs = extra_inputs(image)
    names = tuple(sorted(inputs))
    patterns, parts = {}, {}
    for name, row in inputs.items():
        pieces = []
        for piece in row['pieces']:
            bits = atlas.tile(piece['page'], piece['tile'])
            canonical, flags = min((flip_pair(bits, flags), flags) for flags in (0, 64, 128, 192))
            assert flip_pair(canonical, flags) == bits
            pieces.append(dict(piece, canonical=canonical, extra_flip=flags))
        parts[name] = pieces
        patterns[name] = {p['canonical'] for p in pieces}
    plans = []
    for assignment in product((0, 1), repeat=len(names)):
        pools = [set(), set()]
        for name, target in zip(names, assignment):
            pools[target].update(patterns[name])
        sizes = tuple(map(len, pools))
        if max(sizes) <= 32 and sum(sizes) * 32 <= max_bytes:
            plans.append(((sum(sizes), max(sizes), assignment), pools))
    assert plans, ('two-page fit failed', {n: len(p) for n, p in patterns.items()})
    (score, pools) = min(plans, key=lambda p: p[0])
    assignment = score[2]
    placements, chunks = [], []
    for page, pool in zip(pages, pools):
        ordered = sorted(pool)
        first = 32 - len(ordered)
        placements.append({pattern: 2 * (first + j) for j, pattern in enumerate(ordered)})
        payload = b''.join(ordered)
        chunks.append(dict(page=page, offset=first * 32, data=payload,
                           bytes=len(payload), cell_count=len(ordered),
                           SHA256=sha256(payload).hexdigest()))
    records, bindings, pixel_cases = {}, {}, 0
    for name, target in zip(names, assignment):
        row = parts[name]
        xs = [p['x'] for p in row]
        origin = (min(xs) + max(xs) + 8) // 2 - 8
        feet = max(p['y'] for p in row)
        page = pages[target]
        record = bytearray((page & 255, (page >> 8) * 64 + len(row)))
        for piece in row:
            tile = placements[target][piece['canonical']]
            attr = piece['attribute'] ^ piece['extra_flip']
            dy, dx = feet - piece['y'], piece['x'] - origin
            assert 0 <= dy < 64 and -128 <= dx < 128
            record.extend((tile | (attr & 192) | ((attr >> 5) & 1),
                           dy | ((attr & 3) << 6), dx & 255))
            for facing, extra in product((0, 64), (0, 128)):
                original = flip_pair(atlas.tile(piece['page'], piece['tile']),
                                     (piece['attribute'] & 192) ^ facing ^ extra)
                converted = flip_pair(piece['canonical'], (attr & 192) ^ facing ^ extra)
                assert original == converted
                pixel_cases += 1
        records[name] = bytes(record)
        bindings[name] = dict(source_pages=inputs[name]['pages'], target_page=page,
                               pieces=len(row), source=inputs[name].get('source', 'recorded native menu'),
                               scope=inputs[name]['scope'])
    total = sum(v['bytes'] for v in chunks)
    assert total <= max_bytes and all(v['offset'] + v['bytes'] == 1024 for v in chunks)
    return dict(records=records, chunks=chunks, bytes=total,
                cells=total // 32, bindings=bindings, source_inputs=inputs,
                exact_flip_cases=pixel_cases, source_only=True, allocated=False)


def catalog(image, *, standing=True):
    """Return portable profiles, with honest static/animated coverage labels."""
    atlas = Atlas(image)
    profiles = {}
    if standing:
        rows = json.loads(Path('docs/qa/coop-partner-previews.json').read_text())['rows']
        for name in NAMES:
            preview = rows[name]
            y0, _, _, x0 = preview['pieces'][0]
            data = bytearray((4 * len(preview['pieces']),))
            for y, tile, attr, x in preview['pieces']:
                data.extend((tile, attr, (y - y0) & 255, (x - x0) & 255))
            record = atlas.pack(data, preview['pages'])
            profiles[name] = dict(frames={(state, face): record if not face else mirror(record)
                                         for state in STATES for face in (0, 1)},
                                  animated=False, idle_cycle=False, bindings=[],
                                  scope='Exact recorded standing body; mirrored facing. Movement/attack states reuse it.')
    errors = {}

    def add(name, path, labels, pages, *, idle_cycle=False):
        assert len(labels) == len(pages) == 7
        frames, bindings = {}, []
        try:
            for state, pair, page_pair in zip(STATES, labels, pages):
                for face, (label, page) in enumerate(zip(pair, page_pair)):
                    record, binding = atlas.bind(path, label, page)
                    frames[state, face] = record
                    bindings.append(binding)
        except (AssertionError, ValueError) as exc:
            errors[name] = str(exc)
            return
        profiles[name] = dict(frames=frames, animated=True, idle_cycle=idle_cycle,
                              bindings=bindings,
                              scope='Original supplied native poses; common P2 timing and foot-normalized geometry. No native mechanics.')

    def direct(path, prefix, indices, chr_table, base, *, suffix=('R', 'L')):
        b = blocks(path)
        pages = numeric(b[chr_table])
        labels = [tuple(f'{prefix}{i}{s}' for s in suffix) for i in indices]
        return labels, [tuple([base + pages[i]] * 8 for _ in (0, 1)) for i in indices]

    # Meta Knight's authored native idle/walk/jump/attack poses and both facings.
    path = 'src/meta_knight_art.inc'
    pages = numeric(blocks(path)['MkBodyChr'])
    indices = (8, 16, 18, 14, 50, 52, 22)
    add('META KNIGHT', path,
        [tuple(f'MkPose{i + face:02x}' for face in (0, 1)) for i in indices],
        [tuple([256 + pages[i + face]] * 8 for face in (0, 1)) for i in indices])

    path = 'src/mac_roster_data.inc'
    b = blocks(path)
    chr_low = numeric(b['MacRosterChrLow'])
    for variant, name in enumerate(('LITTLE MAC', 'DOC LOUIS', 'MIKE TYSON')):
        indices = [numeric(b['MacRosterPose_' + key])[variant]
                   for key in ('idle', 'walk0', 'walk1', 'walk2', 'jump0', 'jump1', 'punch')]
        add(name, path, [tuple(f'MacRosterFrame{i}{s}' for s in ('R', 'L')) for i in indices],
            [tuple([512 + chr_low[i]] * 8 for _ in (0, 1)) for i in indices])

    path = 'src/dragon_power_art.inc'
    b = blocks(path)
    table = re.findall(r'<(DpArt\d+)', b['DpPoseLo'])
    page = numeric(b['DpPosePage'])
    indices = (4, 0, 2, 6, 8, 14, 16)
    add('GOKU', path, [tuple(table[i + face] for face in (0, 1)) for i in indices],
        [tuple([788 + page[i + face]] * 8 for face in (0, 1)) for i in indices])

    # Vic Viper banks are native pitch poses 1/2/3, not invented walk art.
    # The native source has one direction. Its opposing facing mirrors pieces.
    vic_frames, vic_bindings = {}, []
    for state, i in zip(STATES, (1, 1, 2, 3, 2, 3, 1)):
        record, binding = atlas.bind('src/vic_art.inc', f'VvPose{i}', [378 + i * 2] * 8)
        vic_frames[state, 0], vic_frames[state, 1] = record, mirror(record)
        vic_bindings.append(binding)
    profiles['VIC VIPER'] = dict(frames=vic_frames, animated=True, idle_cycle=True,
                                 bindings=vic_bindings, scope='Original native pitch poses, common P2 timing; mirrored facing.')

    # The Parodius selector supplies pool and record identities independently.
    path = 'src/parodius_art.inc'
    b = blocks(path)
    pools = numeric(b['PnBodyPoolTable'])
    index = numeric(b['PnFrameIndexV1'])
    body_lo, body_hi = numeric(b['PnPoolBodyLo']), numeric(b['PnPoolBodyHi'])
    labels, source_pages = [], []
    for frame in (71, 72, 73, 74, 72, 74, 71):
        pool = pools[frame]
        names = re.findall(r'<(Pn\w+)', b[f'PnPool{pool}Lo'])
        label = names[index[frame]]
        base = body_lo[pool] + 256 * body_hi[pool]
        p = [base] * 8
        p[6], p[7] = base + 2, base + 3
        labels.append((label, label))
        source_pages.append((p, p))
    add('OCTOPUS', path, labels, source_pages, idle_cycle=True)
    if profiles.get('OCTOPUS', {}).get('animated'):
        for state in STATES:
            profiles['OCTOPUS']['frames'][state, 1] = mirror(profiles['OCTOPUS']['frames'][state, 0])

    # All three CV3 guests share their original semantic pose/page tables.
    path = 'src/cv3_art.inc'
    b = blocks(path)
    for variant, name in enumerate(('GRANT', 'SYPHA', 'ALUCARD'), 1):
        indices = (1, 2, 3, 4, 5, 5, 13)
        labels = [tuple(f'Cv3V{variant}P{i:02d}{s}' for s in ('R', 'L')) for i in indices]
        page_pairs = []
        for i in indices:
            page_pairs.append(tuple([numeric(b[f'Cv3V{variant}Chr{s}Lo'])[i] +
                                     256 * numeric(b[f'Cv3V{variant}Chr{s}Upper'])[i]] * 8
                                    for s in ('R', 'L')))
        add(name, path, labels, page_pairs)
    # Gimmick uses native Y/tile/attribute/X tuples with a zero terminator.
    path = 'src/gimmick_art.inc'
    b = blocks(path)
    names = re.findall(r'\.word (GmRecordHero\w+)', b['GmHeroTable'])
    page = numeric(b['GmHeroPage'])
    frames, bindings = {}, []
    for state, index in zip(STATES, (0, 1, 2, 3, 8, 8, 0)):
        raw = numeric(b[names[index]])
        assert raw[-1] == 0 and (len(raw) - 1) % 4 == 0
        data = bytearray((len(raw) - 1,))
        for j in range(0, len(raw) - 1, 4):
            y, tile, attr, x = raw[j:j + 4]
            data.extend((tile, attr ^ (3 if attr & 3 == 1 else 0), y, x))
        p = [816 + page[index]] * 8
        record = atlas.pack(data, p)
        frames[state, 0], frames[state, 1] = record, mirror(record)
        bindings.append(dict(source=path, label=names[index],
                             data_SHA256=sha256(raw).hexdigest(),
                             exact_PRG_record=raw in atlas.image[16:16 + 128 * 8192],
                             pages=[816 + page[index]]))
    profiles['MR GIMMICK'] = dict(frames=frames, animated=True, idle_cycle=False,
                                  bindings=bindings,
                                  scope='Original terminated native hero records; original palette-role adaptation, common P2 timing and mirrored facing.')
    return profiles, errors
