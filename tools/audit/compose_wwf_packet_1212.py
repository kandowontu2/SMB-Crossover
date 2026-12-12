"""WWF A1 in-place packet journal and source-only parent recovery on fea5.

The A1 image is uncompressed in CHR637..644. Every edit is length-preserving;
all six roster cookies are regenerated from the complete retained packet.
No asset/ROM/file writer exists outside the small numeric __main__ receipt.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import re
import zipfile

import compose_shared_wwf_oam_tag_skip_1202 as Packet
import check_shared_wwf_oam_writer_domains_1202 as Imported
from sonic_sms_compact_cold_worker_1110 import assemble

ROOT = Path(__file__).resolve().parents[2]
PARENT = 'fea5fdd8ef33c03c50d0ddc17308f8005bd58ec3945c78688ed479b84b0d3feb'
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
OUT = ROOT / 'build/wwf-packet-1212/receipt.json'
SOURCE = ROOT / 'docs/qa/checkpoints/2026-11-01/wwf-roster-compact-source-v1/source.zip'
MEMBER = 'build/wwf-audio-private-1101-v2/audio.s'
SUPPORT = ROOT / 'tools/reference/wwf_roster_native_support_v1.s'
A1_START = 1048592 + 637 * 1024
A1_END = A1_START + 8192
COOKIE_AT = 794191
COOKIE_END = COOKIE_AT + 96
A1_SHA256 = '841bfe2ba76ff02754a06b30813257707e81b69e2e7a252340ff488c7f7b261a'
H = lambda data: sha256(data).hexdigest()


@lru_cache(None)
def source_program():
    with zipfile.ZipFile(SOURCE) as z:
        original_source = z.read(MEMBER)
    text = original_source.decode().replace('\r', '')
    bundle = Imported.P.W.Symbols.bundle()
    fields = ('GuestNativeApu', 'GuestNativeDirty', 'GuestNativeEnable',
              'GamePauseStatus', 'WfState', 'CurrentBankC', 'WfAudioFinishC')
    symbols = {name: Imported.P.W.address(bundle, name) for name in fields}
    def apu(m):
        op, number, suffix, pc = m.groups()
        address = int(number, 16)
        if address == 0x4017:
            return m[0]
        if address == 0x4015:
            return ' %s GuestNativeEnable ; original%s' % (op, pc)
        if 0x3ff0 <= address <= 0x400f:
            offset = address - 0x4000
            output = ' %s GuestNativeApu%s%s ; original%s' % (
                op, '%+d' % offset if offset else '', suffix or '', pc)
            if offset & 3 == 3:
                output += '\n php\n inc GuestNativeDirty%+d%s\n plp' % (offset, suffix or '')
            return output
        return m[0]
    text = re.sub(r' (sta|stx|sty) \$([0-9a-f]{4})(,x|,y)? ; original([0-9A-F]{4})', apu, text)
    text = text.replace('.segment "WF_AUDIO"', '.segment "A1"')
    text = re.sub(r'\.res 10,0', '.byte ' + ','.join(['0'] * 10), text)
    text = re.sub(r'\.lobyte\(([^\n]+)\)', r'<(\1)', text)
    text = re.sub(r'\.hibyte\(([^\n]+)\)', r'>(\1)', text)
    inverse_branch = dict(jcc='bcs', jcs='bcc', jeq='bne', jne='beq', jmi='bpl', jpl='bmi', jvc='bvs', jvs='bvc')
    lines = []
    for i, line in enumerate(text.splitlines()):
        m = re.match(r'\s*(j(?:cc|cs|eq|ne|mi|pl|vc|vs)) (.+)', line)
        if m:
            target = m[2].split(';')[0].strip()
            lines += [' %s WfPacketLong%d' % (inverse_branch[m[1]], i),
                      ' jmp ' + target, 'WfPacketLong%d:' % i]
        else:
            lines.append(line)
    native = SUPPORT.read_text().replace('\r', '').split('.segment "WF_A1_INACTIVE"', 1)[1].split('.segment "WF_ROSTER_CUES"', 1)[0]
    native = re.sub(r'\.res (\d+),0', lambda m: '.byte ' + ','.join('0' for _ in range(int(m[1]))), native)
    declaration = '\n'.join('%s=$%04x' % pair for pair in symbols.items())
    source = declaration + '\n' + '\n'.join(lines) + '\n' + native + '\n'
    p = assemble(source, {'A1': (0xa000, 8192)})
    blob = p['images']['A1']
    assert p['symbols']['WfAudioNativeEntry'] == 0xbfb1
    assert p['symbols']['WfAudioScratch'] == 0xbfa7
    assert len(blob) == 8190
    blob += bytes(8192 - len(blob))
    assert H(blob) == A1_SHA256, ('Retained source A1 mismatch', H(blob))
    p.update(source=source, image=blob, original_member_SHA256=H(original_source),
             support_SHA256=H(SUPPORT.read_bytes()), archive_SHA256=H(SOURCE.read_bytes()))
    return p


def source_a1():
    return source_program()['image']


def before(pc, length):
    assert isinstance(pc, int) and isinstance(length, int) and length > 0
    assert 0xa000 <= pc < pc + length <= 0xc000
    return source_a1()[pc - 0xa000:pc - 0xa000 + length]


def normalize(edits):
    result = []
    for item in edits:
        assert len(item) == 3
        pc, old, new = item
        assert isinstance(pc, int)
        old, new = bytes(old), bytes(new)
        assert len(old) == len(new) and len(old) > 0, 'A1 edits must preserve length'
        assert 0xa000 <= pc < pc + len(old) <= 0xc000
        assert old == before(pc, len(old)), ('Source-derived A1 preimage', hex(pc))
        result.append((pc, old, new))
    result.sort(key=lambda r: r[0])
    assert all(a[0] + len(a[1]) <= b[0] for a, b in zip(result, result[1:])), 'Overlapping A1 edits'
    return tuple(result)


def cookies(raw):
    raw = bytes(raw)
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    return Packet.cookies(raw)


def plan(raw, edits):
    raw = bytes(raw)
    candidate = None
    if H(raw) != PARENT:
        candidate = raw
        raw = inverse(candidate)
    assert H(raw) == PARENT, 'Requires exact fea5fdd8 parent'
    assert raw[A1_START:A1_END] == source_a1()
    assert raw[COOKIE_AT:COOKIE_END] == cookies(raw), 'Six current packet owner authenticators'
    changes = normalize(edits)
    image = bytearray(raw)
    rows = []
    for pc, old, new in changes:
        at = A1_START + pc - 0xa000
        assert raw[at:at + len(old)] == old
        if old != new:
            rows.append(dict(offset=at, before=old, after=new, role='WWF A1 $%04X' % pc))
            image[at:at + len(new)] = new
    updated = cookies(bytes(image))
    if updated != raw[COOKIE_AT:COOKIE_END]:
        rows.append(dict(offset=COOKIE_AT, before=raw[COOKIE_AT:COOKIE_END], after=updated,
                         role='WWF six complete source packet owner cookies'))
    if candidate is not None:
        image[COOKIE_AT:COOKIE_END] = updated
        assert bytes(image) == candidate, 'Installed candidate does not match the supplied edits'
    rows.sort(key=lambda row: row['offset'])
    return tuple(rows)


def compose(raw, edits):
    assert H(bytes(raw)) == PARENT
    image = bytearray(raw)
    for row in plan(raw, edits):
        at = row['offset']
        image[at:at + len(row['after'])] = row['after']
    return bytes(image)


def inverse(image, edits=None):
    image = bytes(image)
    assert image[COOKIE_AT:COOKIE_END] == cookies(image), 'Candidate packet authenticators'
    if edits is not None:
        changes = normalize(edits)
        for pc, old, new in changes:
            at = A1_START + pc - 0xa000
            assert image[at:at + len(new)] == new, ('Candidate A1 postimage', hex(pc))
    raw = bytearray(image)
    raw[A1_START:A1_END] = source_a1()
    raw[COOKIE_AT:COOKIE_END] = cookies(bytes(raw))
    raw = bytes(raw)
    assert H(raw) == PARENT, 'Restored image is not exact fea5fdd8'
    if edits is not None:
        assert compose(raw, changes) == image
    return raw


recover_parent = inverse


def parent():
    raw = ROM.read_bytes()
    return raw if H(raw) == PARENT else inverse(raw)


def run():
    raw = parent()
    p = source_program()
    a1 = source_a1()
    assert raw[A1_START:A1_END] == a1 and plan(raw, []) == ()
    cases = []
    for spans in (((0xa000, 1),), ((0xa3ff, 3),), ((0xbfb1, 1),), ((0xbffe, 2),),
                  ((0xa001, 2), (0xa7ff, 2), (0xbfff, 1))):
        edits = [(pc, before(pc, n), bytes(value ^ 1 for value in before(pc, n))) for pc, n in spans]
        rows = plan(raw, edits)
        image = compose(raw, edits)
        assert plan(image, edits) == rows, 'Installed input returns identical forward journal'
        assert inverse(image, edits) == inverse(image) == raw
        assert raw[:COOKIE_AT] == image[:COOKIE_AT]
        assert raw[COOKIE_END:A1_START] == image[COOKIE_END:A1_START]
        assert raw[A1_END:] == image[A1_END:]
        assert image[COOKIE_AT:COOKIE_END] == cookies(image)
        assert image[COOKIE_AT:COOKIE_END] != raw[COOKIE_AT:COOKIE_END]
        cases.append(dict(edits=len(edits), changed_A1_bytes=sum(n for pc, n in spans),
                          rows=len(rows), inverse_without_edit_list=True))
    rejected = 0
    bad_edits = [((0x9fff, b'0', b'1'),), ((0xbfff, b'00', b'11'),),
                 ((0xa000, before(0xa000, 1), b'12'),),
                 ((0xa000, bytes([a1[0] ^ 1]), b'1'),),
                 ((0xa000, before(0xa000, 2), b'12'), (0xa001, before(0xa001, 1), b'3'))]
    for edits in bad_edits:
        try:
            plan(raw, edits)
        except AssertionError:
            rejected += 1
        else:
            raise AssertionError('Malformed edit accepted')
    edit = [(0xbffe, before(0xbffe, 2), b'\x01\x02')]
    image = compose(raw, edit)
    for at in (COOKIE_AT + 8, 16):
        corrupt = bytearray(image)
        corrupt[at] ^= 1
        try:
            inverse(bytes(corrupt))
        except AssertionError:
            rejected += 1
        else:
            raise AssertionError('Corrupted candidate accepted')
    import compose_wwf_music_1212 as Music
    live_edits = Music.program()['rows']
    live_rows = plan(raw, live_edits)
    live_image = compose(raw, live_edits)
    assert plan(live_image, live_edits) == live_rows
    assert inverse(live_image) == inverse(live_image, live_edits) == raw
    assert Music.compose(raw) == live_image and Music.inverse(live_image) == raw
    result = dict(passed=True, container_only=True, music_change_qualified=False,
        ROM_files=0, Mesen=False, Git=False, installed=False,
        parent_SHA256=PARENT, source_A1_SHA256=H(a1), source_A1_bytes=len(a1),
        source_archive_SHA256=p['archive_SHA256'], source_member=MEMBER,
        source_member_SHA256=p['original_member_SHA256'], source_support_SHA256=p['support_SHA256'],
        A1_CHR_pages=[637, 645], A1_CPU=[0xa000, 0xc000], A1_file=[A1_START, A1_END],
        uncompressed=True, cookie_file=[COOKIE_AT, COOKIE_END], cookies=6, cookie_bytes=16,
        metadata_offsets_file=Packet.METADATA_OFFSETS_AT,
        authenticators='A7,29,variant,2 plus first12SHA256(A1+selectedC2+A3+bodies)',
        boundaries={name:p['symbols'][name] for name in ('WfAudioNativeEntry','WfAudioScratch','OriginalThemes','WfAudioSavedSmc','WfAudioSavedP')},
        trailing_padding=[0xbffe, 0xc000], source_padding_bytes=2,
        unit_cases=cases, rejected_cases=rejected, inverse_from_known_source_without_backup=True,
        parent_or_installed_input_returns_same_forward_journal=True,
        actual_music_candidate_SHA256=H(live_image), actual_music_edits=len(live_edits),
        actual_music_journal=[dict(offset=r['offset'], bytes=len(r['after']), role=r['role']) for r in live_rows],
        actual_music_source_SHA256=H(Path(Music.__file__).read_bytes()),
        constraints=['Length-preserving nonoverlapping edits only; packet space is not a helper-space grant.',
                     'Mutable scratch and savedSMC/P fields are source state, not free space.',
                     'Cold loader/owner cookie changes need actual source/music/IRQ validation by the owning work.',
                     'Inverse restores A1 from retained source and cookies from the unchanged packet; any other image change rejects.'],
        bindings={str(Path(__file__).relative_to(ROOT)):H(Path(__file__).read_bytes()),
                  str(Path(Packet.__file__).relative_to(ROOT)):H(Path(Packet.__file__).read_bytes()),
                  str(Path(Imported.__file__).relative_to(ROOT)):H(Path(Imported.__file__).read_bytes())})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('WWF_PACKET_DONE ' + json.dumps(dict(passed=True, A1_file=result['A1_file'], cookie_file=result['cookie_file'],
        inverse_without_backup=True, receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    run()
