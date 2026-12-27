"""Placed E27B deferred music component; deliberately no installation API.

The reset portion verifies the complete original 1 KiB prefix and publishes
00/59/0B/80, meaning decoder-prefix readiness only. It does not publish a full
music cache. Generic loads and independent Sunny/Zelda group producers are
placed here. Actual foreground publication gates are composed separately.

All candidate bytes stay in memory. No historical dependency recovery,
emulator, ROM output, new allocation or installation API is provided.
"""
from hashlib import sha256
from pathlib import Path
import json
import struct

ROOT = Path(__file__).resolve().parents[2]
PIN = 'e27b1ed23e2a059a0908c4555956f0c675deb3a89d1094d5154c8065c9718f65'
H = lambda data: sha256(data).hexdigest()
BANK, START, STOP = 62, 0xa154, 0xa275
FULL = bytes.fromhex('53590b03')
PREFIX_READY = bytes.fromhex('00590b80')
CHR = 1048592
PREFIX = (CHR + 743 * 1024, CHR + 744 * 1024)
RESET_ONLY = '''ldx #2
SyPrefixReady:
lda Cookie,x
sta $dff0,x
dex
bne SyPrefixReady
stx $dff0
lda #$80
sta $dff3
bne SyRestore
'''


def off(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


def source_parent(raw):
    if H(raw) == PIN:
        return bytes(raw)
    from compose_madeline_jukebox_1226 import source_parent as recover
    parent = recover(raw)
    assert H(parent) == PIN
    return parent


def source():
    """Use the reviewed compact eager source, not the unchecked lazy trial."""
    receipt = json.loads((ROOT / 'docs/qa/music-eager-boot-funding-1215.json').read_bytes())
    text = receipt['source']
    assert receipt['after_bytes'] == 244
    assert text.count('jsr $db00\n') == 1
    begin = text.index('ldx #3\nSyCookie:')
    end = text.index('SyCold:\n', begin)
    text = text[:begin] + '''ldx #2
SyMeta:
lda $dff0,x
cmp Cookie,x
bne SyCold
dex
bne SyMeta
lda $dff3
eor #$80
cmp #4
bcc SyKnown
cmp #$83
bne SyCold
lda $dff0
cmp #$53
bne SyCold
SyKnown:
jmp SyWarm
''' + text[end:]
    # Invalidate admission before the first source byte can be copied. A
    # previous partial header must not survive a failed prefix remount.
    needle = 'jsr SyReadReset\nlda #0\nsta $00\nclv\n'
    assert text.count(needle) == 1
    text = text.replace(needle, 'lda #0\nsta $dff1\n' + needle)
    text = text.replace('jsr $db00\n', RESET_ONLY)
    return text, receipt['imports']


REMOUNT_INIT = '''
.segment "REMOUNT"
RemountPrefix:
 lda #0
 sta $06
Pass:
 lda #231
 sta $da2a
 lda #2
 sta $da2b
 lda #248
 sta $02
 lda #128
 sta $01
 lda #0
 sta $04
 lda #$78
 sta $05
 ldx #3
Page:
 ldy #0
Byte:
 cpx #1
 bne Read
 cpy #42
 bne Undo
 lda #$c6
 sta $04
 lda #$df
 sta $05
Undo:
 cpy #44
 bne Read
 lda #0
 sta $04
 lda #$7a
 sta $05
Read:
 lda #$8e
 jsr $015a
Operation:
 sta ($04),y
 beq Next
 lda $06
 bne Failed
Next:
 iny
 bne Byte
 inc $05
 dex
 bne Page
 lda $06
 bne Copied
 inc $06
 lda #$d1
 sta Operation
 jmp Pass
Copied:
 lda $dff0
 sta $da2a
 cmp $da2a
 bne Failed
 lda $dff1
 sta $da2b
 cmp $da2b
 bne Failed
 lda $d800
 eor #$a2
 ora $d801
 bne Failed
 lda $d900
 cmp #$a9
 bne Failed
 lda $d901
 cmp #7
 bne Failed
 lda #$59
 sta $dff1
 lda #$0b
 sta $dff2
 tsx
 lda $0111,x
 beq PrefixOnly
 cmp #1
 beq SunnyDispatch
 lda $0103,x
 sta $dff3
 lda $0104,x
 sta $dff0
 jmp $dbe6
SunnyDispatch:
 jmp $dbc2
PrefixOnly:
 lda #0
 sta $dff0
 lda #$80
 sta $dff3
 rts
Failed:
 sec
 rts
'''

CORE_READER = '''
.segment "CORE"
CachedRead:
 stx $03
 ldx $01
 bpl Cached
 bit $2002
 lda $da2b
 sta $5130
 lda $da2a
 ldx $00
 bne Both
 jsr Wait
 bmi BGOnly
Both:
 sta $5127
BGOnly:
 sta $512b
 lda $02
 lsr a
 and #31
 sta $2006
 lda #0
 tax
 ror a
 sta $2006
 lda $2007
Copy:
 lda $2007
 sta $df68,x
 inx
 bpl Copy
 lda #0
 sta $5130
 sta $2005
 sta $2005
 lda #7
 sta $512b
 lda #$28
 sta $2000
 inc $02
 bne Same
 lda #248
 sta $02
 inc $da2a
 lda $da2b
 cmp #3
 bne Same
 lda #232
 sta $da2a
 dec $da2b
Same:
 txa
 eor $01
 tax
Cached:
 lda $da26
 ora $da27
 bne Counted
 lda #4
 sta $da27
Counted:
 lda $df68,x
 inx
 stx $01
 ldx $03
 jmp $da18
Wait:
 bit $2002
 bpl Wait
 rts
ZeldaPrime:
 lda #248
 sta $02
 lda #7
 sta $da2a
 lda #2
 jmp $d9d2
'''

PERSIST_BOOT = '''
.segment "PERSIST"
RequestFarCall:
 inx
 lda #$64
 sta $016c
 lda #$a1
 sta $016d
 lda #$be
 jmp $015a
ZeldaCopy:
 sta $da2b
Copy:
 jsr $d9e1
 sta $db00,x
 inx
 bne Copy
 jmp $db00
'''

SUNNY_SETUP = '''
.segment "SUNSET"
 lda #7
 sta $5113
 lda #165
 sta $da2a
 lda #3
 sta $da2b
 lda #229
 sta $01
 lda #252
 sta $02
 lda #155
 sta $da26
 inc $da27
 jmp $d93b
'''

HEADER_VALIDATOR = '''
.segment "VALIDATE"
ValidateTag:
 lda $dff3
 cmp #3
 beq Valid
 eor #$80
 cmp #4
 bcs Invalid
Valid:
 lda $dff0
 rts
Invalid:
 lda #$80
 sta $dff3
 lda #$ff
 rts
'''

REQUEST_LEAF = '''
.segment "REQUEST"
RouteGate:
 cmp #16
 beq ZeldaRequest
 cmp #17
 bne Original
 txa
Original:
 cmp #0
 bne Generic
 lda $dff3
 and #1
 beq SunRequest
 tya
 beq ForceSun
 lda $dff0
 cmp #$53
 bne ForceSun
 txa
 tsx
 dec $010f,x
 rts
Generic:
 pha
 stx $dff0
 jmp $a49c
ZeldaRequest:
 inx
 bne Request
ForceSun:
 dec $dff3
SunRequest:
Request:
 jmp $d9c2
'''


def visible_source():
    """Trusted PRG62 mounts/readbacks INIT before its first instruction."""
    text, imports = source()
    begin, end = text.index('lda $dff3\neor #$80\n'), text.index('SyKnown:\n')
    # Warm execution is admitted only under the current-ROM invariant: A5
    # plus59/0B comes from a prior completely verified revised prefix. A
    # cold marker never executes a RAM validator, even with a matching header.
    text = text[:begin] + '''lda $07c4
cmp #$a5
bne SyCold
jsr $d922
cmp #$ff
beq SyCold
''' + text[end:]
    text = text.replace('SyCold:\nlda Mirror_PPUMASK\nand #$18\nbeq SyColdAllowed\njmp SyWarm\n',
        '''SyCold:
lda Mirror_PPUMASK
and #$18
beq SyColdAllowed
lda $7307
cmp #8
beq SyColdAllowed
cmp #2
beq SyColdAllowed
bne SyKnownReady
''')
    begin, end = text.index('SyColdAllowed:\n'), text.index('SyRestore:\n')
    text = text[:begin] + '''SyColdAllowed:
ldx #7
SySaveZ:
lda $00,x
pha
dex
bpl SySaveZ
lda Mirror_PPUCTRL
pha
lda ReloadCHRBank
pha
inx
stx ReloadCHRBank
stx $dff2
lda Mirror_PPUCTRL
and #$7b
sta $2000
lda #4
sta $5113
lda #$f6
sta $016c
lda #$a4
sta $016d
lda Mirror_PPUMASK
and #$18
eor #$18
sta $00
stx $06
SyInitPass:
lda #231
sta $da2a
lda #2
sta $da2b
lda #254
sta $02
lda #128
sta $01
ldy #0
SyInitByte:
lda #$8e
jsr $015a
ldx $06
bne SyInitCompare
sta $7b00,y
jmp SyInitNext
SyInitCompare:
cmp $7b00,y
bne SyRestore
SyInitNext:
iny
bne SyInitByte
lda $06
bne SyInitVerified
inc $06
jmp SyInitPass
SyInitVerified:
jsr $db00
''' + text[end:]
    text = text.replace('pla\nsta $01\npla\nsta $00\n', '''ldx #$f8
SyRestoreZ:
pla
sta $08,x
inx
bne SyRestoreZ
''')
    begin, end = text.index('SyReadReset:\n'), text.index('Cookie:')
    text = text[:begin] + text[end:]
    text = text.replace('PassFlag: .byte $40\n', '')
    # The unchanged public global constructor requests prefix-only and keeps
    # its eight original global clears. Private foreground callers pass X1/2.
    global_begin = text.index('SyRomBootDone:\n')
    global_end = text.index('Cookie:', global_begin)
    globals_source = text[global_begin:global_end]
    text = text[:global_begin] + 'rts\n' + text[global_end:]
    text = text.replace('SyRomBoot:\nphp\nsei\ntya\npha\n',
        'SyRomBoot:\nldx #0\njsr PrefixAction\n' + globals_source +
        'PrefixAction:\nphp\nsei\ntxa\npha\ntya\npha\n')
    text = text.replace('SyKnown:\njmp SyWarm\n', '''SyKnown:
tsx
lda $0103,x
beq SyKnownReady
and $dff3
beq SyCold
lda $0115,x
beq SyKnownReady
dec $0116,x
SyKnownReady:
jmp SyWarm
''')
    text = text.replace('lda ReloadCHRBank\npha\ninx\n',
        'lda ReloadCHRBank\npha\nlda $dff0\npha\nlda $dff3\npha\ninx\n')
    text = text.replace('SyRestore:\nlda #0\n', 'SyRestore:\npla\npla\nlda #0\n')
    text = text.replace('SyRegisters:\npla\ntay\nplp\n', 'SyRegisters:\npla\ntay\npla\nplp\n')
    text = text.replace('SyRegisters:\npla\ntay\npla\nplp\nrts\n',
        'SyRegisters:\npla\ntay\npla\nplp\nlda #0\nrts\n')
    text = text.replace('jsr X5PublishChr\n', 'lda $00\nbeq SyReaderRestored\njsr X5PublishChr\n')
    text = text.replace('lda VerticalScroll\nsta $2005\npla\ntay\n',
        'lda VerticalScroll\nsta $2005\nSyReaderRestored:\npla\ntay\n')
    return text, imports


def visible_layout(raw, zelda_entry=0xdbe6):
    """Source layout only; owning plan/qualification wires this after fitting."""
    from component_compact_music_menu_1213 import assemble
    assert H(raw) == PIN
    text, imports = visible_source()
    decl = ''.join(f'{key}=${value:04x}\n' for key, value in imports.items())
    a62 = assemble(decl + text, {'SY_ROM_BOOT': (START, STOP - START)})
    init_source = REMOUNT_INIT.replace('jmp $dbe6', 'jmp $%04x' % zelda_entry)
    init = assemble(init_source, {'REMOUNT': (0xdb00, 194)})
    core = assemble(CORE_READER, {'CORE': (0xda65, 155)})
    sunny = assemble(SUNNY_SETUP, {'SUNSET': (0xd900, 59)})
    request = assemble(REQUEST_LEAF, {'REQUEST': (0xd9e4, 52)})
    persistent = assemble(PERSIST_BOOT, {'PERSIST': (0xd9c2, 31)})
    assert persistent['symbols']['ZeldaCopy'] == 0xd9d2
    assert len(sunny['images']['SUNSET']) == 34
    validator = assemble(HEADER_VALIDATOR, {'VALIDATE': (0xd922, 25)})
    return dict(a62=a62, init=init, core=core, sunny=sunny, request=request, validator=validator,
        persistent=persistent, source=text, INIT_source=init_source)


def first_use_requirements():
    """Placed component boundary and remaining integrated qualification gates."""
    return dict(
        boundary='Generic1..15 loads only its requested packet from the verified prefix. Sunny8 and Zelda3 have independent placed group producers. Actual UI publication gates and their integrated native coverage are composed separately.',
        partial_header='00/59/0B/80 authenticates only the completely copied/readback prefix. New-format DFF3 is marker80 plus Sunny-base1 plus Zelda2. Legacy03 belongs only to the old complete producer.',
        current_unsafe_consumer=dict(bank=14, entry=0xa3e5,
            predicate='Current LoadIfNeeded admits DFF1=59 and DFF2=0B; a DFF0 tag miss then enters Cold and mounts EXT/AUX/SPLIT.',
            fix='Generic1..15 may use the verified prefix after their preproducer workspace retirement. Tag0 needs a foreground Sunny-base ensure before its two-bank restore/publication. Zelda and native/SFX paths need separate foreground ensures before unguarded NMI bridges.'),
        visible_first_producer=dict(
            required='Mode8 first use must retain its nametables, palettes, OAM, CHR publication, scroll and render mask. No forced-blank fallback qualifies.',
            bootstrap='Every later D900 entry still needs the full original 1024-byte prefix copy and independent readback before executing freshly mounted WRAM code.',
            forced_remount='A ready-header return from public A62 is not a fresh kernel remount: generic EXT/SPLIT may have retired its cold directory. Owner ensure must explicitly force the complete remount and preserve any still-valid owner flags/cache tag across it.',
            trusted_transport='The visible prefix copy/readback must execute trusted PRG code; freshly copied unverified WRAM cannot bootstrap its own verifier.',
            root_review='Root has source-reviewed the exact preproducer generic envelopes after full prefix verification. Actual owner-producer placement/retirement and native/interrupt qualification remain separate.'),
        coverage_required=[
            'Actual Mode0/menu2 gameplay Start for Sunny, Zelda and every generic cached driver; full caller continuation and lives entry.',
            'Actual Mode0/menu8 Browser, every supported BGM row/tag, Sunny and all Zelda cues, before any previous full construction.',
            'Native/common SFX Test choices including foreign-to-Sunny/Zelda transitions, stop, replay, and subsequent BGM selection.',
            'Cold reset, reset with prefix-only cookie, full warm reset, foreign-cache reset, warm repetition, and individual invalid header bytes.',
            'Faults during visible prefix staging/readback and first construction: no false complete header, no partial executable entry, clean retry.',
            'Actual busy/normal NMI and masked IRQ boundaries, public AXYP/SP, live stack, ZP, mapper and PPU restoration.',
        ],
        root_review_required=True, first_use_closed=False, native_pending=True,
    )


def owner_groups(raw):
    """Exact directory and publications implemented by the scoped group worker."""
    base = CHR + 743 * 1024
    cursor = 613
    sunny = []
    for i in range(8):
        destination, size, packed, bank = struct.unpack_from('<HHHB', raw, base + 0x22d + 7 * i)
        source = [933, 613] if i == 0 else [743 + cursor // 1024, cursor % 1024]
        sunny.append(dict(row=i, destination=destination, raw_bytes=size,
            packed_bytes=packed, physical_bank=bank or 4,
            logical_archive_offset=cursor, source_page_offset=source))
        cursor += packed
    assert cursor == 13243
    zelda = []
    for i, source in enumerate(((519, 256), (523, 927), (667, 562))):
        destination, size, packed = struct.unpack_from('<HHH', raw, CHR + 519 * 1024 + 0xce + 6 * i)
        zelda.append(dict(row=i, destination=destination, raw_bytes=size,
            packed_bytes=packed, physical_bank=7 if i == 2 else 4,
            source_page_offset=list(source)))
    assert [r['raw_bytes'] for r in zelda] == [1952, 872, 3703]
    return dict(
        shared='Original complete verified 1024-byte prefix only; none of the eleven owner outputs is needed for generic1..15.',
        Sunny8=sunny, Zelda3=zelda,
        row0_relocation='Sunny row0 starts933:613 for411 bytes, then744:0 for its last2 bytes. Every decoder call resets dictionary/sentinel.',
        publications=dict(prefix='tag00,59,0B,80',
            Sunny8='After all eight outputs: tag53,59,0B,81. Clear Zelda bit because RAM7 staging/full bank14 overwrites its tail.',
            Zelda3='Preserve the current physical5/6 cache tag; set marker80 and Zelda bit2 while preserving Sunny-base bit1. Never blindly publish53.',
            generic='Preserve DFF3 flags and publish only the actual loaded tag after complete outputs.',
            legacy='53,59,0B,03 is accepted only as the original complete eleven-output producer.'),
        pending='Actual foreground publication gates and integrated native UI/audio/lives/reset coverage remain required; this component alone is not installable.')


def plan(raw):
    assert H(raw) == PIN, 'Only the exact installed E27B source parent qualifies'
    # Import only the existing in-memory assembler. No historical composer is
    # called and no source/reference tree is reconstructed.
    from component_compact_music_menu_1213 import assemble
    import component_music_owner_groups_1226 as groups
    group_records, group_info = groups.plan(raw, return_A=0xbe,
        fresh_remount_header=True, load16_carry=True, load17_carry=True)
    layout = visible_layout(raw, group_info['entries']['ZeldaEntry'])
    text, imports = visible_source()
    obj = layout['a62']
    data = obj['images']['SY_ROM_BOOT']
    assert len(data) <= STOP - START
    at = off(BANK, START)
    before = raw[at:at + STOP - START]
    after = data.ljust(STOP - START, b'\xea')
    # Public entries remain A154, and no independently leased neighbouring
    # byte or warm-only child is assumed to be dead.
    assert obj['symbols']['SyRomBoot'] == START
    records = [dict(offset=at, before=before, after=after),
            dict(offset=PREFIX[0] + 768, before=raw[PREFIX[0] + 768:PREFIX[0] + 962],
                after=layout['init']['images']['REMOUNT'].ljust(194, b'\xea'))]
    for row in group_records:
        row = dict(row)
        if row['offset'] == PREFIX[0] + 962:
            row['after'] = row['after'].replace(bytes.fromhex('a98e8d1551'), bytes.fromhex('a9be8d1551'))
            assert row['after'][-3:] == bytes.fromhex('4cc2d9')
            row['after'] = row['after'][:-3] + b'\x4c' + layout['core']['symbols']['ZeldaPrime'].to_bytes(2, 'little')
        if row['offset'] == CHR + 519 * 1024 + 0xb8:
            row['after'] = b'\xbe'
        records.append(row)
    def add(pos, data):
        records.append(dict(offset=pos, before=raw[pos:pos + len(data)], after=bytes(data)))
    add(PREFIX[0] + 613, layout['core']['images']['CORE'].ljust(155, b'\xea'))
    add(PREFIX[0] + 256, layout['sunny']['images']['SUNSET'] + layout['validator']['images']['VALIDATE'])
    add(PREFIX[0] + 0x1e1, b'\x4c' + layout['core']['symbols']['CachedRead'].to_bytes(2, 'little'))
    add(PREFIX[0] + 0x1c2, layout['persistent']['images']['PERSIST'].ljust(31, b'\xea'))
    add(PREFIX[0] + 0x1e4, layout['request']['images']['REQUEST'].ljust(52, b'\xea'))
    assert raw[off(14, 0xa498):off(14, 0xa49c)] == bytes.fromhex('488ef0df')
    add(off(14, 0xa498), bytes.fromhex('4ce4d9ea'))
    assert raw[off(14, 0xa407):off(14, 0xa40a)] == bytes.fromhex('adf0df')
    add(off(14, 0xa407), bytes.fromhex('2022d9'))
    for pc in (0xd973, 0xd97a, 0xd984, 0xd98b, 0xd995, 0xd99a):
        pos = PREFIX[0] + pc - 0xd800 + 1
        assert raw[pos] in (0, 1)
        add(pos, bytes((raw[pos] + 4,)))
    for pc in (0xdb37, 0xdb41, 0xdb67, 0xdb6c):
        pos = CHR + 519 * 1024 + pc - 0xdb00 + 1
        assert raw[pos] in (0, 1)
        add(pos, bytes((raw[pos] + 4,)))
    records.sort(key=lambda row: row['offset'])
    assert all(a['offset'] + len(a['before']) <= b['offset'] for a, b in zip(records, records[1:]))
    return dict(parent=PIN, source=text, imports=imports, object=obj,
        records=records, group_worker=group_info,
        used=len(data), envelope=[BANK, START, STOP],
        root_review_required=True, qualified=False, installable=False, first_use_closed=False,
        new_Load16_status=dict(direct_entry=[14, 0xa3e5], argument=16,
            direct_entry_Carry_set_required=True,
            native_entry=[14, 0xa3e5],
            native_entry_Carry_set_required=True,
            Carry_setter='SEC or an exact typed comparison; the actual FarCall path must prove C1 at Load PHP.',
            result='C0 only after truthful Zelda readiness; failure/refusal retains entry C1.',
            preserved='A/X/Y and every real P flag except Carry; tags0..15 retain their original AXYP.',
            private_X2='Only inside the real Load16 transport frame; direct private2 and standalone runtime-group adapters are not admitted.',
            warm_savedP_index=[0x116, 'X after SyKnown TSX'],
            cold_savedP_index=[0x124, 'X after committed secondary TSX']),
        owner_groups=owner_groups(raw),
        INIT_used=len(layout['init']['images']['REMOUNT']),
        INIT_symbols=layout['init']['symbols'],
        first_use=first_use_requirements())


def candidate(raw):
    """Private complete bytes with exact scoped records; no installation API."""
    parent = source_parent(raw)
    p = plan(parent)
    out = bytearray(raw)
    for row in p['records']:
        at, before, after = row['offset'], row['before'], row['after']
        assert out[at:at + len(before)] == before
        out[at:at + len(after)] = after
    result = bytes(out)
    return result, dict(p, actual_parent=H(raw), candidate_SHA256=H(result))


def reset_test_image(raw, proposal=None):
    """Isolated reset CPU fixture only. Never a runtime candidate."""
    p = proposal or plan(raw)
    assert H(raw) == p['parent'] == PIN
    out = bytearray(raw)
    for row in p['records']:
        at, before, after = row['offset'], row['before'], row['after']
        assert out[at:at + len(before)] == before
        out[at:at + len(after)] = after
    return bytes(out)


def inverse_reset_fixture(image, proposal):
    out = bytearray(image)
    for row in reversed(proposal['records']):
        at, before, after = row['offset'], row['before'], row['after']
        assert out[at:at + len(after)] == after
        out[at:at + len(before)] = before
    assert H(out) == PIN
    return bytes(out)


def compose(*unused, **unused_kwargs):
    raise RuntimeError('Deferred startup is held: first-use/Mode8 producer closure and reviewed preproducer lifetimes are required. reset_test_image is only an isolated CPU fixture.')
