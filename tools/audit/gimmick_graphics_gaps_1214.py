"""Bind untouched Parodius/Mac CHR suffixes to actual resident records.

No cartridge writer, emulator, allocation, or historical tree restoration.
"""
from pathlib import Path
from hashlib import sha256
import json
import re
from collections import defaultdict
import parodius_music_repack_1214 as P
from screen_music_suffixes_1214 import source, values, number, record

ROOT = Path(__file__).resolve().parents[2]
ROM = Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
CHR = 1048592
OUT = ROOT / 'build/gimmick-graphics-gaps-1214/proof.json'
RECEIPT = ROOT / 'docs/qa/gimmick-graphics-gaps-1214.json'
PN = ((836, 928), (837, 928), (838, 960), (840, 928),
      (841, 800), (843, 864), (845, 864), (865, 736), (866, 896))
MAC = ((668, 960), (669, 768), (670, 896), (672, 544),
       (673, 928), (674, 928), (675, 928), (676, 800))
SPANS = tuple((p, a, 1024) for p, a in PN + MAC)
H = lambda value: sha256(value).hexdigest()


def off(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


def bound(raw, bank, pc, literal):
    at = off(bank, pc)
    assert raw[at:at + len(literal)] == literal, (bank, hex(pc))
    return dict(offset=at, size=len(literal), SHA256=H(literal))


def mac_records(raw):
    text = source('mac_roster_data.inc')
    lows = bytes(map(number, values(text, 'MacRosterChrLow')))
    assert len(lows) == 51
    table = P.unique(raw, lows)
    assert table == 773442
    pointer = table - 204
    used, linked = defaultdict(set), []
    for side, index in (('R', 0), ('L', 2)):
        labels = [s[1:] for s in values(text, 'MacRoster' + side + 'Lo')]
        assert len(labels) == 51
        assert labels == [s[1:] for s in values(text, 'MacRoster' + side + 'Hi')]
        for i, label in enumerate(labels):
            pc = raw[pointer + index * 51 + i] | raw[pointer + (index + 1) * 51 + i] << 8
            b = record(text, label)
            at = off(94, pc)
            assert 0xc2c0 <= pc < pc + len(b) <= 0xcd98
            assert raw[at:at + len(b)] == b, label
            assert len(b) == b[0] + 1 and b[0] % 4 == 0
            page = 512 + lows[i]
            for tile in b[1::4]:
                assert (tile >> 6) + 4 * (tile & 1) == 0
                used[page].add(tile & 62)
            linked.append((page, at, b))
    art = (ROOT / 'chr/characters/mac-roster.chr').read_bytes()
    assert len(art) == 40960
    assert raw[CHR + 668 * 1024:CHR + 677 * 1024] == art[:9216]
    # The unrelated704..707 tail has since been modified. It is excluded
    # rather than silently treating the stale full asset as a preimage.
    # The actual setter loads all four current pointer columns and then the
    # current ChrLow table; its result is the body sentinel. This is compiled
    # code, not an assumption that the source entrypoint is installed.
    setter = bytes.fromhex(
        '8a489848206fa408a9de8da17da9de8d16512070a3aaad3e05c902f00f'
        'bd66cc8d066bbd99cc8d076b4c52a3bdcccc8d066bbdffcc8d076b'
        'bd32cd8d086bad870529fc8d87052868a868aaad3e05c902a9e98de10660')
    code = [bound(raw, 95, 0xa31a, setter)]
    # LmSetPose is now only the genuine farcall to95:A31A. Its retired
    # twenty native records remain resident but have no old table reader.
    redirect = bytes.fromhex('8d6a01a91a8d6c01a9a38d6d01a9df4c5a01')
    redirect_at = P.unique(raw, redirect, 16 + 93 * 8192, 16 + 94 * 8192)
    old = source('little_mac_art.inc')
    oldchr = bytes(map(number, values(old, 'LmChrR')))
    old_table, = P.positions(raw, oldchr, 16 + 94 * 8192, 16 + 95 * 8192)
    oldpc = 0xc000 + ((old_table - 16) & 8191)
    retired_pcs = (oldpc - 20, oldpc - 10, oldpc, oldpc + 10, oldpc + 20, oldpc + 30)
    for pc in retired_pcs:
        for opcode in (0xbd, 0xb9, 0xbe):
            assert not P.positions(raw, bytes((opcode, pc & 255, pc >> 8)),
                                   16 + 93 * 8192, 16 + 94 * 8192)
    # The live draw publisher gives the body upper2/window0, while stars
    # use fixed704/window4. No star, portrait, or arbitrary SmChrBank value
    # is silently included in this suffix grant.
    publish = bytes.fromhex(
        'ad086ba202a0008d6a01a9758d6c01a9a28d6d01a9be205a01'
        'a9c0a2028d6a01a9898d6c01a9a28d6d01a9be4c5a01')
    pub_at = P.unique(raw, publish, 16 + 93 * 8192, 16 + 94 * 8192)
    star = record(old, 'LmStar')
    assert all((t >> 6) + 4 * (t & 1) == 4 for t in star[1::4])
    assert star in raw[16 + 94 * 8192:16 + 95 * 8192]
    for name in re.findall(r'^(MacRoster(?:Pose_\w+|PortraitFrames)):', text, re.M):
        v = list(map(number, values(text, name)))
        assert len(v) == 3 and max(v) < 51
    return used, linked, dict(records=len(linked), parts=sum(b[0] // 4 for _, _, b in linked),
        table=table, physical_PRG=94, setter=code, retired_native_records=20,
        retired_table_addresses=list(retired_pcs), old_reader_count=0,
        installed_redirect=redirect_at, installed_publisher=pub_at,
        stars_page=704, portraits_pages=[705, 706, 707], source_art_SHA256=H(art))


def foreign_finite_domains(raw, candidates):
    path = ROOT / 'build/mini-mario-owner-1103-v15/carrier-audit-v16.json'
    ledger_bytes = path.read_bytes()
    assert H(ledger_bytes) == 'beaef6513ec8471a60d254daacbf30808b6090cf177a378647801c9be98dac01'
    ledger = json.loads(ledger_bytes)
    exact, changed = [], []
    for row in ledger['current_table_bindings']:
        data = raw[row['offset']:row['offset'] + row['bytes']]
        (exact if H(data) == row['SHA256'] else changed).append(row['name'])
    assert len(exact) == 35
    assert set(changed) == {'ProtoPoseChrLo', 'ProtoPoseChrHi', 'SunnyChrLow',
        'Z2PoseChrLo', 'RlPoolChrLo', 'RlPoolChrHi', 'M3Form2ChrLo',
        'M3Form3ChrLo', 'M3Form4ChrLo', 'M3Form6ChrLo', 'CdPoseChrLo',
        'Cv3V1ChrRLo', 'Cv3V1ChrLLo', 'Cv3V2ChrRLo', 'Cv3V2ChrLLo',
        'Cv3V3ChrRLo', 'Cv3V3ChrLLo', 'PnPoolSpecialLo', 'PnPoolSpecialHi'}
    domains = dict(ledger['exact_finite_domains'])
    tables = {row['name']:raw[row['offset']:row['offset']+row['bytes']]
              for row in ledger['current_table_bindings']}
    changed_family_domains = {}
    for prefix, high_name, domain in [('CdPoseChr','CdPoseChrHi','ChipDale body')] + [
        (f'Cv3V{v}Chr{face}',f'Cv3V{v}Chr{face}Upper',f'Cv3V{v}Chr{face}')
        for v in (1,2,3) for face in ('R','L')]:
        low = tables[prefix+'Lo']; high = tables[high_name]
        assert len(low) == len(high) and set(high) == {1}
        current = sorted({a+256*b for a,b in zip(low,high)})
        assert not candidates.intersection(current)
        domains[domain] = current
        changed_family_domains[domain] = current
    removed = domains.pop('SMB3 seven forms81frames')
    # Do not count stale arrays as live aliases: current compiled caller
    # clamps form0..6, every pointer selects Form0, and the one helper
    # adds the seven offsets. The obsolete domain falsely includes840.
    constraint_path = ROOT / 'build/prince-actor-1101-v1/smb3-pages.json'
    constraint = json.loads(constraint_path.read_bytes())['current_source_constraint']
    for key in ('exact_live_caller_bytes', 'exact_live_helper_bytes'):
        assert raw.count(bytes.fromhex(constraint[key])) == 1
    low = raw[off(91, 0xd25c):off(91, 0xd25c) + 7]
    high = raw[off(91, 0xd263):off(91, 0xd263) + 7]
    assert [a + 256 * b for a, b in zip(low, high)] == [0xcdee] * 7
    base = raw[749054:749054 + 81]
    offsets = raw[off(91, 0xce90):off(91, 0xce90) + 7]
    assert set(base) == {24, 25, 26, 27}
    assert list(offsets) == constraint['form_offsets']
    live_smb = sorted({512 + ((v + d) & 255) for v in base for d in offsets})
    assert live_smb == list(range(524, 544))
    domains['SMB3 current shared selector'] = live_smb
    # Independently bind the two relocated active low tables, rather than
    # interpreting the now-retired old table bytes as low selectors.
    rebound = {}
    for name, bank, reader, pointer, count, upper in (
        ('Proto', 66, 540995, 0xd264, 27, 256),
        ('Sunny', 81, 668956, 0xd18c, 35, 512)):
        assert (reader - 16) // 8192 == bank
        assert raw[reader:reader + 6] == bytes((0xbd, pointer & 255, pointer >> 8, 0x8d, 8, 0x6b))
        data = raw[off(94, pointer):off(94, pointer) + count]
        if name == 'Proto':
            assert 'PROTO_CHR_FIRST=256' in source('protoman.s')
            expected = bytes(int(re.fullmatch(r'\.lobyte\(PROTO_CHR_FIRST\+(\d+)\)', s)[1])
                             for s in values(source('protoman_art.inc'), 'ProtoPoseChrLo'))
        else:
            expected = bytes(map(number, values(source('sunny_art.inc'), 'SunnyChrLow')))
        assert data == expected
        rebound[name] = sorted({upper + b for b in data})
        assert not candidates.intersection(rebound[name])
    # ZeldaII has already been compacted again on this parent. Bind its
    # actual current27-entry upper1 table, not an obsolete source layout.
    assert set(raw[574138:574165]) == {63,64}
    assert raw[574165:574192] == bytes([1]) * 27
    rebound['ZeldaII'] = sorted({256+b for b in raw[574138:574165]})
    domains['ZeldaII body'] = rebound['ZeldaII']
    z2 = bytes.fromhex('e01b9002a203a9c68da17da9c68d1651bdaac28d086b')
    bound(raw, 69, 0xa4cf, z2)
    assert raw[994429:994435] == bytes((108, 112, 116, 120, 48, 48))
    assert raw[994435:994441] == bytes((111, 111, 111, 111, 48, 48))
    # The conservative inherited remaining domains already exclude all17.
    own = {'MacRosterChrLow', 'Parodius Body', 'Parodius Special', 'Parodius Pickup'}
    hits = {name:sorted(candidates.intersection(pages)) for name, pages in domains.items()
            if name not in own and candidates.intersection(pages)}
    assert not hits, hits
    assert not [row for row in ledger['inherited_private_writer_chunks_exact']
                if candidates.intersection(row['pages'])]
    return dict(ledger=str(path.relative_to(ROOT)), ledger_SHA256=H(ledger_bytes),
        inherited_domains=len(domains), exact_current_tables=exact, changed_tables=changed,
        relocated_low_tables=rebound, changed_family_domains=changed_family_domains,
        Parodius_special_rebound_by_full_record_proof=True,
        removed_stale_SMB3_hits=sorted(candidates.intersection(removed)),
        current_SMB3_pages=live_smb, foreign_candidate_intersections=hits,
        private_chunk_intersections=[], source_constraint_SHA256=H(constraint_path.read_bytes()),
        scope='Current finite normal-initialized roster source domains and exact table preimages. Inherited complete writer classification is not re-executed here; arbitrary corrupted tuples and old savestates are outside scope.')


def inspect(raw):
    plan = P.analyze(raw)
    mac_used, mac_linked, mac = mac_records(raw)
    candidates = {p for p, a, b in SPANS}
    excluded = {835, 850, 853, 855, 859, 847, 856, 867}
    assert not candidates.intersection(excluded | plan['forbidden'])
    used = {p:set(patterns) for p, patterns in plan['used'].items()}
    used.update(mac_used)
    pages = []
    for page, start, end in SPANS:
        slots = used[page]
        assert max(slots) * 16 + 32 == start, (page, sorted(slots), start)
        assert not any(slot * 16 + 32 > start for slot in slots)
        body = raw[CHR + page * 1024:CHR + (page + 1) * 1024]
        assert not any(body[start:end])
        pages.append(dict(page=page, start=start, end=end, bytes=end-start,
                          slots=sorted(slots), page_SHA256=H(body)))
    bank = (plan['table'] - 16) // 8192
    pc = 0xa000 + ((plan['table'] - 16) & 8191)
    readers = {}
    for column, name in enumerate(('BodyLo', 'BodyHi', 'SpecialLo', 'SpecialHi', 'PickupLo', 'PickupHi')):
        address = pc + 18 * column
        found = []
        for opcode in (0xbd, 0xb9, 0xbe):
            found += P.positions(raw, bytes((opcode, address & 255, address >> 8)),
                                 16 + bank * 8192, 16 + (bank + 1) * 8192)
        assert len(found) == (3 if name == 'BodyLo' else 1)
        readers[name] = sorted(found)
    foreign = foreign_finite_domains(raw, candidates)
    # A later packer can check the same pages on the composed graphics
    # image. Bind every actual owner pointer/record, allowing exactly the
    # separately verified Parodius repack's alternate metadata. Other
    # components may change unrelated bytes freely.
    guards = {(plan['pointer'], 90 + 108), (mac['table']-204, 255)}
    for _, _, _, at, b in plan['linked']:
        guards.add((at, len(b)))
    for _, at, b in mac_linked:
        guards.add((at, len(b)))
    for pool in range(18):
        n = len(values(source('parodius_art.inc'), f'PnPool{pool}Lo'))
        for lo_col, hi_col in ((18,36),(54,72)):
            pc = raw[plan['pointer']+lo_col+pool] | raw[plan['pointer']+hi_col+pool] << 8
            guards.add((P.physical(plan['banks'][pool],pc),n))
    guards.update((row['offset'],row['size']) for row in mac['setter'])
    guards.add((mac['installed_redirect'],18))
    guards.add((mac['installed_publisher'],len(bytes.fromhex(
        'ad086ba202a0008d6a01a9758d6c01a9a28d6d01a9be205a01'
        'a9c0a2028d6a01a9898d6c01a9a28d6d01a9be4c5a01'))))
    guards = sorted(guards)
    repacked, _ = P.build(raw)
    digest = lambda image:H(b''.join(image[a:a+n] for a,n in guards))
    total = sum(b-a for _, a, b in SPANS)
    assert total == 2752 and total - 4 * len(SPANS) == 2684
    return dict(passed=True, allocation_granted=False, source_only=True,
        parent=H(raw), spans=[list(x) for x in SPANS], total=total,
        linked_capacity=total-4*len(SPANS), pages=pages,
        resident_preimage_guards=[list(x) for x in guards],
        allowed_resident_preimage_SHA256=sorted({digest(raw),digest(repacked)}),
        Parodius=dict(records=len(plan['linked']),
            parts=sum(b[0]//4 for _, _, _, _, b in plan['linked']),
            selectors=plan['selectors'], actual_selector_readers=readers,
            source_art_SHA256=H((ROOT/'chr/characters/parodius.chr').read_bytes())),
        Mac=mac, foreign_finite_domains=foreign,
        exclusions=sorted(excluded), reservation=plan['reservation'],
        bindings={f:H((ROOT/'src'/f).read_bytes()) for f in
            ('parodius_art.inc','parodius_render.s','parodius_death.s',
             'mac_roster_data.inc','mac_roster.s','little_mac_render.s','little_mac_art.inc')},
        source_recipe_SHA256=H(Path(__file__).read_bytes()),
        scope='All actual Parodius18-pool pointer entries and Mac51x2 roster records, including transparent referenced tiles. Suffix bytes begin after every own-family referenced 8x16 slot. Parodius repack pages, death pages and Silius reservations excluded. No ROM, Mesen, runtime fetch, new grant or cold-chain playback test.')


def validate_carriers(raw, report=None):
    """Check the17 untouched pages before writing payload to a composed image."""
    report = report or json.loads(RECEIPT.read_bytes())
    assert report['source_recipe_SHA256'] == H(Path(__file__).read_bytes())
    assert report['spans'] == [list(x) for x in SPANS]
    for row in report['pages']:
        page = row['page']
        assert H(raw[CHR+page*1024:CHR+(page+1)*1024]) == row['page_SHA256'], page
    signature = H(b''.join(raw[a:a+n] for a,n in report['resident_preimage_guards']))
    assert signature in report['allowed_resident_preimage_SHA256'], 'Owner metadata/code changed'
    return list(SPANS)


if __name__ == '__main__':
    raw = ROM.read_bytes()
    report = inspect(raw)
    validate_carriers(raw, report)
    validate_carriers(P.build(raw)[0], report)
    marker = bytearray(raw)
    marker[CHR + SPANS[0][0]*1024 + SPANS[0][1]] = 1
    try:
        validate_carriers(marker, report)
    except AssertionError:
        pass
    else:
        raise AssertionError('Occupied carrier was accepted')
    report['composed_Parodius_carrier_preimage_passed'] = True
    report['occupied_carrier_negative_passed'] = True
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, indent=2) + '\n')
    RECEIPT.write_bytes(OUT.read_bytes())
    print(json.dumps(dict(passed=True, spans=len(SPANS), bytes=report['total'],
                          linked_capacity=report['linked_capacity'])), flush=True)
