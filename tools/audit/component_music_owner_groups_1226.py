"""Source-only Sunny8/Zelda3 workers in retired INIT DBC2..<DC00.

The caller must freshly copy/read back the complete1KiB prefix before each
entry, with C4 mapped and NMI/IRQ excluded. Old reset INIT must be retired.
CORE DA65..<DB00 and remount worker DB00..<DBC2 belong to startup_delay_audit.
The declared foreground return is PRG14 (8E) or the coordinated PRG62 (BE)
common restoration. The fresh-remount integration variant requires BE.
No files, compiler processes, emulator or installation are produced.
"""
from hashlib import sha256
from pathlib import Path
import struct
from component_compact_music_menu_1213 import assemble
from verify_native_relocation import NesMPU

ROOT = Path(__file__).resolve().parents[2]
PIN = 'e27b1ed23e2a059a0908c4555956f0c675deb3a89d1094d5154c8065c9718f65'
CHR = 1048592
PREFIX = CHR + 743 * 1024
SECONDARY = CHR + 519 * 1024
INIT = (0xdbc2, 62)
H = lambda data: sha256(data).hexdigest()
SOURCE = '''
.segment "INIT"
SunnyEntry:
 lda #$80
 sta $dff3
 lda #0
 sta $dff0
 jmp $d900
SunnyLoop:
 ; Original CMP #56 is followed only by NOP/NOP/JMP, retaining its Z.
 beq SunnyDone
 jmp $d93b
SunnyDone:
 ; DFF1 remains59 from the mandatory verified prefix/header admission.
 lda #$0b
 sta $dff2
 lda #$81
 sta $dff3
 lda #$53
 sta $dff0
 lda #$8e
 sta $5115
 lda #0
 sta $5113
 rts
ZeldaEntry:
 lda $dff3
 and #1
 ora #$80
 sta $dff3
 ; Original secondary inherited this low-bank mapping from Sunny8.
 lda #7
 sta $5113
 ; D9C2 executes outside INIT until all256 replacement bytes are mounted.
 jmp $d9c2
'''
COMMIT = '''
.segment "ZCOMMIT"
 lda #$59
 sta $dff1
 lda #$0b
 sta $dff2
 lda $dff3
 and #1
 ora #$82
 sta $dff3
'''


def apply(raw, records, inverse=False):
    image = bytearray(raw)
    for row in reversed(records) if inverse else records:
        before, after = (row['after'], row['before']) if inverse else (row['before'], row['after'])
        at = row['offset']
        assert image[at:at + len(before)] == before, row['role']
        image[at:at + len(before)] = after
    return bytes(image)


def directory(raw):
    """Immutable actual directory; no compressed stream is reconstructed."""
    names = ('SY_RAW', 'SY_HELPERS', 'SY_CORE', 'SY_PUBLIC', 'SY_HOST',
             'SCORE12', 'SCORE11', 'SCORE14')
    rows, cursor = [], 613
    for index, name in enumerate(names):
        address, count, packed, tag = struct.unpack_from('<HHHB', raw, PREFIX + 0x22d + index * 7)
        rows.append(dict(name=name, address=address, count=count, packed=packed,
                         bank=tag or 4, logical_start=cursor))
        cursor += packed
    assert cursor == 13243
    secondary = raw[SECONDARY:SECONDARY + 256]
    assert secondary[13:16] == bytes.fromhex('bdcedb')
    for index in range(3):
        address, count, packed = struct.unpack_from('<HHH', secondary, 0xce + index * 6)
        rows.append(dict(name='ZELDA%d' % index, address=address, count=count,
                         packed=packed, bank=7 if index == 2 else 4))
    assert [(r['address'], r['count'], r['packed']) for r in rows[8:]] == [
        (0xc56b, 1952, 1695), (0xdc00, 872, 659), (0xb0b8, 3703, 2959)]
    return rows


def plan(raw, *, return_A=0x8e, fresh_remount_header=False, load16_carry=False,
         load17_carry=False):
    raw = bytes(raw)
    assert H(raw) == PIN, 'Plan from E27; apply exact records to disjoint compositions'
    assert return_A in (0x8e, 0xbe), 'Only coordinated PRG14/PRG62 foreground returns are admitted'
    assert not fresh_remount_header or return_A == 0xbe
    assert not load16_carry or fresh_remount_header and return_A == 0xbe
    assert not load17_carry or fresh_remount_header and return_A == 0xbe
    rows = directory(raw)
    source = SOURCE.replace('lda #$8e\n', 'lda #$%02x\n' % return_A)
    if fresh_remount_header:
        source = source.replace(' lda #0\n sta $dff0\n', '')
        source = source.replace(' lda #$0b\n sta $dff2\n', '')
        source = source.replace(' rts\nZeldaEntry:', ' rts\n nop\n nop\nZeldaEntry:')
        source = source.replace(' lda $dff3\n and #1\n',
            ' lda $dff3\n eor #$80\n cmp #4\n bcc KnownFlags\n lda #0\nKnownFlags:\n and #1\n')
    if load17_carry:
        normalize = ' lda $dff3\n eor #$80\n cmp #4\n bcc KnownFlags\n lda #0\nKnownFlags:\n and #1\n ora #$80\n sta $dff3\n'
        assert normalize in source
        source = source.replace(normalize,
            ' lda $dff3\n and #$fd\n cmp #$81\n beq StoreFlags\n lda #$80\nStoreFlags:\n sta $dff3\n')
        source = source.replace(' lda #0\n sta $5113\n rts\n', ' rts\n')
        source = source.replace(' lda #$be\n sta $5115\n',
            ' tsx\n lda $0123,x\n beq LegacySun\n dec $0124,x\nLegacySun:\n lda #$be\n sta $5115\n')
        source = source.replace(' rts\n nop\n nop\nZeldaEntry:', ' rts\nZeldaEntry:')
        source = source.replace(' jmp $d9c2\n', ' ldx #0\n jmp $d9c2\n')
    obj = assemble(source, {'INIT': INIT})
    commit = COMMIT
    if load16_carry:
        # Only the root-bound Load16 -> privateX2 stack owns this operand.
        # Its caller SEC guarantees DEC clears C without borrowing flags.
        commit = commit.replace(' and #1\n', '') + ' tsx\n dec $0124,x\n'
    zcommit = assemble(commit, {'ZCOMMIT': (0xdba0, 23)})
    init = obj['images']['INIT']
    assert len(init) == 62 and len(zcommit['images']['ZCOMMIT']) == (22 if load16_carry else 20)
    records = []
    def add(at, before, after, role):
        before, after = bytes(before), bytes(after)
        assert len(before) == len(after) and raw[at:at + len(before)] == before, role
        records.append(dict(offset=at, before=before, after=after, role=role))
    add(PREFIX + 0x1bd, bytes.fromhex('f0034c3bd9'),
        b'\xea\xea\x4c' + obj['symbols']['SunnyLoop'].to_bytes(2, 'little'),
        'Retain final CMP flags; route Sunny continuation through INIT')
    add(PREFIX + 0x3c2, raw[PREFIX + 0x3c2:PREFIX + 0x400], init,
        'Retired INIT tail becomes exact62B group entry/completion worker')
    add(SECONDARY + 0xa0,
        bytes.fromhex('2069daa9538df0dfa9598df1dfa90b8df2dfa9038df3df'),
        zcommit['images']['ZCOMMIT'].ljust(23, b'\xea'),
        'Commit Zelda bit only, preserving active RAM5/6 tag and Sunny bit')
    if return_A != 0xbe:
        add(SECONDARY + 0xb8, b'\xbe', bytes((return_A,)), 'Return secondary to declared foreground bank')
    records.sort(key=lambda row: row['offset'])
    image = apply(raw, records)
    assert apply(image, records, True) == raw
    assert image[PREFIX + 0x1c2:PREFIX + 0x1e1] == raw[PREFIX + 0x1c2:PREFIX + 0x1e1]
    assert image[PREFIX + 0x226:PREFIX + 0x3c2] == raw[PREFIX + 0x226:PREFIX + 0x3c2]
    assert image[SECONDARY + 0xc2:SECONDARY + 256] == raw[SECONDARY + 0xc2:SECONDARY + 256]
    assert image[SECONDARY + 256:SECONDARY + 1024] == raw[SECONDARY + 256:SECONDARY + 1024]
    assert image[CHR + 933 * 1024:CHR + 934 * 1024] == raw[CHR + 933 * 1024:CHR + 934 * 1024]
    return records, dict(source_only=True, qualified=False, installed=False, Mesen=False,
        parent_SHA256=H(raw), candidate_SHA256=H(image), source_SHA256=H(Path(__file__).read_bytes()),
        entries={name: obj['symbols'][name] for name in ('SunnyEntry', 'SunnyLoop', 'SunnyDone', 'ZeldaEntry')},
        INIT_bytes=62, INIT_envelope=[0xdbc2, 0xdc00], CORE_changed=False, return_A=return_A,
        fresh_remount_header=fresh_remount_header,
        load16_carry=load16_carry,
        load17_carry=load17_carry,
        load17_carry_contract=('Actual Load0/17 -> privateX1 frame only: outer savedA at$0123+SP distinguisheslegacy0, outer savedP at$0124+SP. CallerSEC for17; successful17 clearsouterC, legacy0leavesit. A62 commonrestore resetslow0 before readingWRAM0. SplitbootstrapLDX0 is included.' if load17_carry else None),
        load16_carry_contract=('Only actual PRG14Load16 entered with SEC, privateA62X2. Root measured secondarySP=B1 and savedouterLoadP=$01D5, so TSX/DEC$0124,X clears only outerC. Direct group calls are not admitted under this variant; integrated real-frame qualification belongs to startup_delay_audit.' if load16_carry else None),
        remount_worker_half_open=[0xdb00, 0xdbc2], new_ROM_or_RAM_allocation=0, directory=rows,
        header=dict(signature=[0x59, 0x0b], flags=dict(core=0x80, Sunny=0x81, Zelda=0x82, both=0x83),
                    active_tag='DFF0 remains current5/6 owner'),
        fresh_remount_contract=('Before Sunny dispatch, the verified remounter already established DFF0=0,DFF1=59,DFF2=0B. Zelda preserves Sunbit only for saved80..83; all other saved flags are normalized to noSunbit. A62 restores its common public ABI.' if fresh_remount_header else None),
        precondition='Fresh full1KiB prefix copy/readback before each entry; C4 mapped, NMI/IRQ excluded, old initializer retired. Public caller owns register restoration and resumes the declared foreground bank. Default standalone inputs are normal initialized80..83 headers; fresh-remount normalization is explicit above.',
        retirement='Sunny cannot reach DB00 mount because final row reaches SunnyDone. Zelda tail-jumps to unchanged D9C2 outside INIT; all256 secondary bytes are copied before JMP DB00. No instruction returns into retired INIT.',
        commit='Sunny invalidates both ready bits/tag before RAM7 writes, then publishes81/53 after8 outputs. Zelda invalidates only its bit, never writes DFF0, then publishes82|Sunbit after3 outputs/tail cleanup. Both restore low0 and the declared foreground A tag.',
        remaining=['Trusted foreground prefix-remount/readback faults and ensure integration are startup_delay_audit owned.',
                   'CORE cached-reader composition, physical timing, native IRQ/NMI and delivery remain root-owned.'])


def execute(image, *, entry=0xd900, expected=None, initial_banks=None, header=None,
            group=None, physical_vblank=False):
    """CPU adapter with prepared exact prefix; public readback gate is separate."""
    import check_zelda2_archive_1213 as Old
    class Memory(Old.Bus):
        def __init__(self):
            super().__init__(image, image[PREFIX:PREFIX + 13312])
            if initial_banks is not None:
                self.ram = list(map(bytearray, initial_banks))
                self.ram[4][0x1800:0x1c00] = image[PREFIX:PREFIX + 1024]
            self.header_events, self.RAM7_writes, self.premature_flags = [], 0, []
            self.cpu_cycles, self.INIT_writes, self.secondary_mounted = 0, 0, False
            if group:
                self.a = 0x8e
            if header is not None:
                self.ram[4][0x1ff0:0x1ff4] = header
        def __getitem__(self, at):
            if at == 0x2002 and physical_vblank:
                self.ppu_latch = 0
                dot = ((self.cpu_cycles + 3) * 3) % 89342
                return 128 if 241 * 341 + 1 <= dot < 261 * 341 + 1 else 0
            return super().__getitem__(at)
        def __setitem__(self, at, value):
            physical = self.physical(at) if isinstance(at, int) else None
            if hasattr(self, 'header_events') and physical is not None:
                bank, offset = physical
                if bank == 4 and 0x1ff0 <= offset < 0x1ff4:
                    self.header_events.append((self.cpu_pc, offset, value))
                if bank == 4 and 0x1b00 <= offset < 0x1c00:
                    self.INIT_writes += 1
                    if group == 'Sunny':
                        raise AssertionError(('Sunny overwrote live INIT', self.cpu_pc, offset))
                if bank == 7:
                    self.RAM7_writes += 1
                    if group == 'Sunny' and self.ram[4][0x1ff3] != 0x80 and len(self.premature_flags) < 4:
                        self.premature_flags.append((self.cpu_pc, offset, self.ram[4][0x1ff3]))
            return super().__setitem__(at, value)
    m = Memory()
    c = NesMPU(memory=m, pc=entry)
    c.p |= c.INTERRUPT
    c.sp = 0xd7
    c.stPushWord(0x7aff)
    active, outputs, boundaries, minimum = None, [], [], c.sp
    for steps in range(8000000):
        if group == 'Zelda' and c.pc == 0xdb00 and not m.secondary_mounted:
            assert m.INIT_writes == 256
            assert bytes(m.ram[4][0x1b00:0x1c00]) == image[SECONDARY:SECONDARY + 256]
            m.secondary_mounted = True
        if group == 'Zelda' and m.secondary_mounted:
            assert not 0xdbc2 <= c.pc < 0xdc00, ('Returned to retired group worker', hex(c.pc))
        if active and (c.pc, c.sp) == active['return']:
            row = active['row']
            offset = row['address'] & 8191
            data = bytes(m.ram[row['bank']][offset:offset + row['count']])
            if expected is not None:
                assert data == expected[len(outputs)]['raw'], ('Group output', group, row['name'])
            outputs.append(dict(row, raw=data, SHA256=H(data)))
            boundaries.append(dict(kind='return', row=len(outputs), flag=m.ram[4][0x1ff3], tag=m.ram[4][0x1ff0]))
            active = None
        if (c.pc, c.sp) == (0x7b00, 0xd7):
            break
        if c.pc == 0xd800:
            assert active is None
            row = (expected if expected is not None else directory(image))[len(outputs)]
            address, count = m[0xd8cb] | m[0xd8cc] << 8, m[0xd8e7] | m[0xd8e8] << 8
            assert (address, count, m.physical(address)[0]) == (row['address'], row['count'], row['bank'])
            ret = (m[0x101 + c.sp] | m[0x102 + c.sp] << 8) + 1
            active = dict(row=row, **{'return': (ret, c.sp + 2)})
            boundaries.append(dict(kind='entry', row=len(outputs), flag=m.ram[4][0x1ff3], tag=m.ram[4][0x1ff0]))
        m.cpu_pc = c.pc
        m.cpu_cycles = c.processorCycles
        assert m[c.pc], ('Group BRK', group, hex(c.pc), len(outputs))
        c.step()
        minimum = min(minimum, c.sp)
    else:
        raise AssertionError(('Group instruction bound', group, hex(c.pc), len(outputs)))
    assert active is None and c.sp == 0xd7 and not m.premature_flags
    assert group != 'Zelda' or m.secondary_mounted
    return m, outputs, dict(steps=steps, cycles=c.processorCycles, minimum_SP=minimum,
        decoder_calls=len(outputs), boundaries=boundaries, header_events=m.header_events,
        RAM7_writes=m.RAM7_writes, header=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
        INIT_writes=m.INIT_writes, secondary_verified_before_execution=m.secondary_mounted,
        returned_A_tag=m.a, returned_low_bank=m.low, prefix_readback_gate_qualified=False)


def qualify(raw, *, image=None, physical_vblank=False, return_A=0x8e,
            fresh_remount_header=False):
    source_before = H(Path(__file__).read_bytes())
    records, info = plan(raw, return_A=return_A, fresh_remount_header=fresh_remount_header)
    image = apply(raw, records) if image is None else bytes(image)
    for record in records:
        at = record['offset']
        assert image[at:at + len(record['after'])] == record['after']
    baseline, original, old_trace = execute(raw)
    assert len(original) == 11
    cases = []
    for flags in (0x80, 0x81, 0x82, 0x83):
        initial = tuple(bytes([0x5a]) * 8192 for _ in range(8))
        m, outputs, trace = execute(image, entry=info['entries']['SunnyEntry'],
            expected=original[:8], initial_banks=initial,
            header=bytes((0 if fresh_remount_header else 0x5a, 0x59, 0x0b, flags)),
            group='Sunny', physical_vblank=physical_vblank)
        assert len(outputs) == 8 and trace['header'] == '53590b81' and (m.a, m.low, m.c) == (return_A, 0, 4)
        assert all(row['flag'] == 0x80 and row['tag'] == 0 for row in trace['boundaries'])
        assert all(bytes(m.ram[bank]) == initial[bank] for bank in range(4))
        cases.append(dict(group='Sunny', initial_flags=flags, **trace))
    z_flags = (0, 3, 0x7f, 0x80, 0x81, 0x82, 0x83, 0x84, 0xfe, 0xff) if fresh_remount_header else (0x80, 0x81, 0x82, 0x83)
    for flags in z_flags:
        for tag in (0, 0x43, 0x4d, 0x5a):
            initial = tuple(map(bytes, baseline.ram))
            m, outputs, trace = execute(image, entry=info['entries']['ZeldaEntry'],
                expected=original[8:], initial_banks=initial, header=bytes((tag, 0x59, 0x0b, flags)),
                group='Zelda', physical_vblank=physical_vblank)
            sun_bit = flags & 1 if 0x80 <= flags <= 0x83 else 0
            assert len(outputs) == 3 and trace['header'] == bytes((tag, 0x59, 0x0b, 0x82 | sun_bit)).hex()
            assert (m.a, m.low, m.c) == (return_A, 0, 4)
            assert all(row['flag'] == 0x80 | sun_bit and row['tag'] == tag for row in trace['boundaries'])
            assert not any(offset == 0x1ff0 for _, offset, _ in trace['header_events'])
            assert all(bytes(m.ram[bank]) == initial[bank] for bank in (*range(4), 5, 6))
            assert bytes(m.ram[7][:0x10b8]) == initial[7][:0x10b8]
            cases.append(dict(group='Zelda', initial_flags=flags, initial_tag=tag, **trace))
    assert H(Path(__file__).read_bytes()) == source_before, 'Worker source changed during qualification'
    return dict(passed=True, source_only=True, Mesen=False, installed=False, files_written=0,
        parent_SHA256=H(raw), candidate_SHA256=H(image), source_SHA256=source_before,
        entries=info['entries'], return_A=return_A, fresh_remount_header=fresh_remount_header,
        baseline=old_trace,
        original_outputs=[{k: v for k, v in row.items() if k != 'raw'} for row in original],
        cases=cases, exact_output_cases=len(cases), source_inverse_exact=True,
        CORE_literal=True, remount194B_literal=True,
        faults='Every actual decoder entry/return leaves requested owner invalid if abandoned there; Sunny tag remains0. Four initial readiness flags and four active non-Sunny tags are covered. No corrupted compressed-payload checksum rejection is claimed.',
        remaining=info['remaining'])
