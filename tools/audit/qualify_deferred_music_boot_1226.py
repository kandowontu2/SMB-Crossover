"""Bounded reset-subcomponent checks; full deferred startup remains held.

Run only through run_bounded_build_v1.py. One compact receipt, no ROM file,
emulator, captures, generated fixture tree or historical source recovery.
"""
from pathlib import Path
import argparse
import copy
import json
import time
from py65.devices.mpu6502 import MPU
import component_deferred_music_boot_1226 as C


class Bus(list):
    """Actual PRG/CHR/WRAM bytes, with an explicitly stubbed CHR publisher.

    PPUDATA is buffered; the prefix copier, independent readback, original
    decoder and complete D900/secondary loader execute their real bytes.
    PPUSTATUS supplies available vblank. No physical-frame timing is claimed.
    """
    def __init__(self, raw, cookie, warm, status, visible, fault=None):
        super().__init__([0] * 65536)
        self.raw = raw
        self.ram = [bytearray([0x5a] * 8192) for _ in range(8)]
        self.tags = [0xfe, 0xbe, 0xe1, 0xff]
        self.low = 0
        self.high = 0
        self.page = 0
        self.toggle = 0
        self.ppu_address = 0
        self.buffer = 0
        self.reads = 0
        self.fault = fault
        self.pub_calls = 0
        self.d900 = 0
        self.db00 = 0
        self.cookie_writes = []
        self.prefix_writes = 0
        self.control = 0
        self.mask = 0
        self.io = []
        self.ram7_reads = 0
        self.executed_RAM4 = set()
        self.ram4_written = set()
        self.written = [set() for _ in range(8)]
        self.track_uninitialized = False
        self.read_before_write = []
        self.group_flag_reads = 0
        self.reader_closure_writes = []
        for a, v in ((0x145, 0xbe), (0x7da1, 0xe1), (0x7c4, warm),
                     (0x779, 0xa8), (0x77a, 30 if visible else 6),
                     (0x146, 0), (0x742, 0), (0x743, 0), (0, 0x37), (1, 0x49)):
            self[a] = v
        self[0x15a:0x17b] = raw[8208:8241]
        self.ram[4][0x1ff0:0x1ff4] = cookie

    def physical(self, a):
        if 0x6000 <= a < 0x8000:
            return self.low, a & 8191
        if 0x8000 <= a <= 0xffff:
            tag = self.tags[(a - 0x8000) // 8192]
            if not tag & 128:
                return tag & 7, a & 8191
        return None

    def __getitem__(self, a):
        if not isinstance(a, int):
            return super().__getitem__(a)
        if a == 0x2002:
            self.toggle = 0
            return 128
        if a == 0x2007:
            previous = self.buffer
            at = C.CHR + self.page * 1024 + (self.ppu_address & 1023)
            self.buffer = self.raw[at]
            self.ppu_address += 1
            self.reads += 1
            return previous ^ (1 if self.reads == self.fault else 0)
        physical = self.physical(a)
        if physical is not None:
            bank, offset = physical
            if bank == 7:
                self.ram7_reads += 1
            if bank == 4 and offset == 0x1ff3:
                self.group_flag_reads += 1
            if self.track_uninitialized and bank in (4, 5, 6, 7):
                ready = bank == 4 and (0x1800 <= offset < 0x1c00 or 0x1ff0 <= offset < 0x1ff4)
                if not ready and offset not in self.written[bank]:
                    self.read_before_write.append((bank, offset))
            return self.ram[bank][offset]
        if 0x8000 <= a <= 0xffff:
            tag = self.tags[(a - 0x8000) // 8192]
            return self.raw[16 + (tag & 127) * 8192 + (a & 8191)]
        return super().__getitem__(a)

    def __setitem__(self, a, value):
        if not isinstance(a, int):
            return super().__setitem__(a, value)
        value &= 255
        physical = self.physical(a)
        if physical is not None:
            bank, offset = physical
            self.ram[bank][offset] = value
            self.written[bank].add(offset)
            if bank == 4:
                self.ram4_written.add(offset)
                if 0x1922 <= offset < 0x193b or 0x19c2 <= offset < 0x1a18:
                    self.reader_closure_writes.append((offset, value))
                if 0x1800 <= offset < 0x1c00:
                    self.prefix_writes += 1
                if 0x1ff0 <= offset < 0x1ff4:
                    self.cookie_writes.append((self.reads, offset, value))
            return
        if a == 0x5113:
            self.low = value & 7
        elif 0x5114 <= a <= 0x5117:
            self.tags[a - 0x5114] = value
        elif a == 0x5130:
            self.high = value & 3
        elif a in (0x5127, 0x512b):
            self.page = 256 * self.high + value
        elif a == 0x2006:
            self.ppu_address = self.ppu_address + value if self.toggle else value << 8
            self.toggle ^= 1
        elif a == 0x2005:
            self.toggle ^= 1
        elif a == 0x2000:
            self.control = value
        elif a == 0x2001:
            self.mask = value
        if 0x2000 <= a < 0x6000:
            self.io.append((a, value))
        super().__setitem__(a, value)


def execute(raw, cookie=bytes([0x5a]) * 4, warm=0, status=0x71, visible=False, fault=None,
            request=None, menu=0, initial_banks=None):
    assert request not in (1, 2), 'Private owner requests require the actual public Load0/16/17 frame'
    m = Bus(raw, cookie, warm, status, visible, fault)
    if initial_banks is not None:
        m.ram = list(map(bytearray, initial_banks))
        m.ram[4][0x1ff0:0x1ff4] = cookie
    m[0x7307] = menu
    m.mask = 30 if visible else 6
    c = MPU(memory=m, pc=C.START if request is None else 0xa164)
    c.a, c.x, c.y, c.p, c.sp = 0x85, 0x39 if request is None else request, 0x67, status, 0xd7
    c.stPushWord(0x5aff)
    minimum = c.sp
    for steps in range(5_000_000):
        if (c.pc, c.sp) == (0x5b00, 0xd7):
            break
        if c.pc == 0xa03d and m.tags[1] == 0xbe:
            # Do not mislabel this as full public mapper/CHR qualification.
            m.pub_calls += 1
            c.pc = (c.stPopWord() + 1) & 65535
            c.processorCycles += 6
            continue
        if c.pc == 0xd900 and m.tags[2] == 4:
            m.d900 += 1
        if c.pc == 0xdb00 and m.tags[2] == 4:
            m.db00 += 1
        assert m[c.pc], ('BRK', hex(c.pc), m.tags, c.sp)
        c.step()
        minimum = min(minimum, c.sp)
    else:
        raise AssertionError(('constructor step bound', hex(c.pc), m.tags))
    assert (c.a, c.y, c.sp) == (0, 0x67, 0xd7)
    if request is None:
        assert c.x == 255
    # py65 models PHP/PLP's software B/U bits as set after PLP. Compare the
    # real C/I/D/V contract and normalize those two pseudo-status bits.
    assert c.p & 0x7d == (status | 0x30) & 0x7d
    assert m.tags == [0xfe, 0xbe, 0xe1, 0xff] and m.low == 0
    assert (m[0], m[1], m[0x779], m[0x77a]) == (0x37, 0x49, 0xa8, 30 if visible else 6)
    assert m.control == (0xa8 if m.pub_calls or m.reads else 0)
    return m, dict(cycles_with_stubbed_publisher=c.processorCycles, steps=steps,
        minimum_SP=minimum, PPUDATA_reads=m.reads, D900_entries=m.d900,
        DB00_entries=m.db00, prefix_writes=m.prefix_writes,
        cookie=m.ram[4][0x1ff0:0x1ff4].hex(), publisher_calls=m.pub_calls,
        AXYP_SP=[c.a, c.x, c.y, c.p, c.sp])


def unsafe_consumer_control(raw, ready):
    """Execute the actual unchanged loader until its unsafe Cold admission."""
    branch = C.off(14, 0xa40d)
    assert raw[branch] == 0xd0
    displacement = raw[branch + 1]
    cold_pc = 0xa40f + (displacement if displacement < 128 else displacement - 256)
    assert cold_pc == 0xa41a
    reached = []
    for target in range(16):
        m = Bus(raw, C.PREFIX_READY, 0xa5, 0x71, True)
        m.ram[4][:] = ready.ram[4]
        m.tags[1] = 0x8e
        m[0x145] = 0x8e
        m[0x7da1] = 0xe1
        c = MPU(memory=m, pc=0xa3e5)
        c.a, c.x, c.y, c.p, c.sp = target, 0x39, 0x67, 0x71, 0xd7
        c.stPushWord(0x5aff)
        for _ in range(100):
            if c.pc == cold_pc:
                reached.append(target)
                break
            c.step()
        else:
            raise AssertionError(('Expected original partial-header admission', target, hex(c.pc)))
    assert reached == list(range(16))
    return dict(actual_original_LoadIfNeeded_targets=reached, current_Cold_PC=cold_pc,
        result='All sixteen original targets reach Cold with only the prefix ready. Generic1..15 dependency controls follow; tag0 still needs a Sunny-base ensure before publication.',
        first_use_closed=False)


def caller_census(raw):
    """Run current public wrappers, stopping before load/play continuations."""
    from component_bgm_remote_names_1214 import read_rows
    rows = read_rows(raw)
    results = []
    def route(entry, values):
        m = Bus(raw, C.PREFIX_READY, 0xa5, 0x71, True)
        m.tags[1] = 0x8e
        m[0x145] = 0x8e
        for at, value in values.items():
            m[at] = value
        c = MPU(memory=m, pc=entry)
        c.a, c.x, c.y, c.p, c.sp = 0x85, 0x39, 0x67, 0x71, 0xd7
        c.stPushWord(0x5aff)
        for _ in range(500):
            if c.pc == 0xa3e5:
                return dict(route='LoadIfNeeded', target=c.a)
            if c.pc == 0x15a:
                return dict(route='original_continuation', target=m[0x16c] | m[0x16d] << 8)
            assert m[c.pc], ('Wrapper BRK', hex(c.pc))
            c.step()
        raise AssertionError(('Wrapper route bound', hex(entry), hex(c.pc)))
    for i, row in enumerate(rows):
        identity = {0x6002: row['raw_id'], row['variant_pointer']: row['variant_value']}
        bgm = route(0xa2ec, identity | {0x7308: 128, 0x73ca: 0, 0x73c9: i})
        sfx = route(0xa2ec, identity | {0x7308: 128, 0x73ca: 1, 0x73c9: i})
        game = route(0xa34b, identity)
        results.append(dict(row=i, raw_id=row['raw_id'], variant_pointer=row['variant_pointer'],
            variant_value=row['variant_value'], BGM=bgm, SFX=sfx, Game=game))
    tags = sorted({r['BGM']['target'] for r in results if r['BGM']['route'] == 'LoadIfNeeded'})
    assert tags == list(range(16))
    return dict(complete_current_Browser_rows=len(rows), current_BGM_generic_targets=tags,
        SFX_rows_bypassing_LoadIfNeeded=sum(r['SFX']['route'] == 'original_continuation' for r in results),
        current_SFX_generic_targets=sorted({r['SFX']['target'] for r in results if r['SFX']['route'] == 'LoadIfNeeded'}), rows=results,
        interpretation='Current wrappers only: all BGM/SFX rows and matching identity Game calls stopped at LoadIfNeeded/original continuation. Several SFX rows bypass this gate; others intentionally share the late-row generic admission. A generic first-use gate alone does not prove native/Sunny/Zelda SFX closure. No original playback/lives continuation or actual Main execution is claimed.')


def original_full_from_verified_prefix(m):
    """Reference original producer after a fresh actual prefix remount.

    This is intentionally a CPU adapter, not a placed first-use ingress.
    """
    m.tags[2] = 4
    m[0x7da1] = 4
    m[0x7c4] = 0xa5
    c = MPU(memory=m, pc=0xd900)
    c.sp = 0xd7
    c.stPushWord(0x5aff)
    d900 = 0
    for steps in range(5_000_000):
        if (c.pc, c.sp) == (0x5b00, 0xd7):
            break
        d900 += c.pc == 0xd900 and m.tags[2] == 4
        assert m[c.pc], ('Reference full producer BRK', hex(c.pc))
        c.step()
    else:
        raise AssertionError('Reference full producer bound')
    assert d900 == 1 and m.ram[4][0x1ff0:0x1ff4] == C.FULL
    return dict(D900_entries=d900, cycles=c.processorCycles, steps=steps,
        adapter_only=True, placed_first_use_entry=False, cookie=C.FULL.hex())


def generic_prefix_only(raw, ready):
    """Execute current tags1..15 from only the verified prefix, no D900."""
    ledger = json.loads((C.ROOT / 'docs/qa/bgm-bank-fit-1226.json').read_bytes())['rows']
    expected = {(r['tag'], r['bank']): r['output_SHA256'] for r in ledger}
    celeste = json.loads((C.ROOT / 'docs/qa/celeste-chase-packet-1226.json').read_bytes())
    assert celeste['candidate'] == C.PIN
    for bank, digest in zip((5, 6), celeste['banks_SHA256']):
        expected[6, bank] = digest
    rows = []
    for target in range(1, 16):
        m = Bus(raw, C.PREFIX_READY, 0xa5, 0x71, True)
        for bank in (4, 5, 6, 7):
            m.ram[bank][:] = bytes((target * 37 + bank * 29 + i * 13 + (i >> 5)) & 255 for i in range(8192))
        m.ram[4][0x1800:0x1c00] = ready.ram[4][0x1800:0x1c00]
        m.ram[4][0x1ff0:0x1ff4] = C.PREFIX_READY
        poison7 = bytes(m.ram[7])
        poison_z2 = bytes(m.ram[4][0x1c00:0x1f68])
        m.tags[1] = 0x8e
        m[0x145] = 0x8e
        m[0x7307], m[0x771], m[0x139] = 8, 0, 255
        m.mask = 30
        m[0], m[1], m[2], m[3] = 0x37, 0x49, 0x63, 0x85
        c = MPU(memory=m, pc=0xa3e5)
        c.a, c.x, c.y, c.p, c.sp = target, 0x39, 0x67, 0x71, 0xd7
        c.stPushWord(0x5aff)
        m.track_uninitialized = True
        d900 = 0
        mounted = False
        required = (set(range(0x1a2c, 0x1bfe)) | set(range(0x1767, 0x1780)) |
                    set(range(0x1943, 0x1956)))
        for steps in range(3_000_000):
            if (c.pc, c.sp) == (0x5b00, 0xd7):
                break
            if c.pc == 0x8092:
                m.pub_calls += 1
                c.pc = (c.stPopWord() + 1) & 65535
                c.processorCycles += 6
                continue
            if 0xc000 <= c.pc < 0xe000 and m.tags[2] == 4:
                if c.pc >= 0xda2c and not mounted:
                    assert required <= m.ram4_written, ('Extension executed before complete fresh mount', target, hex(c.pc))
                    mounted = True
                assert (0xda2c <= c.pc < 0xdbfe or 0xd9e4 <= c.pc < 0xda18 or
                        0xd922 <= c.pc < 0xd93b)
                m.executed_RAM4.add(c.pc)
                d900 += c.pc == 0xd900
            assert m[c.pc], ('generic BRK', target, hex(c.pc), m.tags)
            c.step()
        else:
            raise AssertionError(('generic bound', target, hex(c.pc)))
        assert (c.a, c.x, c.y, c.p, c.sp) == (target, 0x39, 0x67, 0x71, 0xd7)
        assert (m[0], m[1], m[2], m[3]) == (0x37, 0x49, 0x63, 0x85)
        assert m.tags == [0xfe, 0x8e, 0xe1, 0xff] and m.low == 0
        outputs = {}
        for bank in (5, 6):
            if (target, bank) in expected:
                digest = C.H(m.ram[bank])
                assert digest == expected[target, bank], (target, bank, digest, expected[target, bank])
                outputs[bank] = digest
        assert not d900 and not m.ram7_reads
        assert not m.read_before_write, ('Uninitialized bank read', target, m.read_before_write[:8])
        assert m.ram[4][0x1ff3] == 0x80 and m.group_flag_reads == 1
        assert not any(at == 0x1ff3 for _, at, _ in m.cookie_writes)
        assert not m.reader_closure_writes
        assert m.ram[7] == poison7
        assert m.ram[4][0x1c00:0x1f68] == poison_z2
        assert not any(a == 0x2001 and v & 24 == 0 for a, v in m.io)
        rows.append(dict(tag=target, output_SHA256=outputs,
            cycles_available_vblank_with_stubbed_publisher=c.processorCycles,
            D900_entries=0, RAM7_reads=0, render_disable_writes=0,
            RAM4_executed_half_open=[min(m.executed_RAM4), max(m.executed_RAM4) + 1],
            actual_output_banks_exact=True, read_before_write=0,
            group_flag_reads=1, group_flag_writes=0, group_flags_preserved=True,
            complete_extension_mounted_before_execution=True))
    return dict(passed=True, tags=rows, full_producer_executed=False,
        scope='Actual current generic loader instructions and immutable packets from prefix-only state; AXYP/SP and borrowed ZP checked. Available vblank and stubbed publisher; no pixels/physical cadence or ISR proof. Preproducer EXT/AUX/SPLIT/cache lifetime still needs root review.')


def replay_load16_commit_stack(memory, cpu, entry_sp, minimum_sp, target=16):
    """Relocate an actual precommit live frame; replay its real return tail."""
    depth = entry_sp - minimum_sp
    first_sp = depth + 0x7a  # 015A..<017B is the live native FarCall transport.
    active = bytes(memory[0x101 + cpu.sp:0x101 + entry_sp])
    count = 0
    for target_sp in range(first_sp, 256):
        m = copy.deepcopy(memory)
        m[0x17b:0x200] = [0xa7] * (256 - 0x7b)
        target_live_sp = cpu.sp + target_sp - entry_sp
        m[0x101 + target_live_sp:0x101 + target_sp] = active
        guard = bytes(m[0x100:0x200])
        c = MPU(memory=m, pc=cpu.pc)
        c.a, c.x, c.y, c.p = cpu.a, cpu.x, cpu.y, cpu.p
        c.sp, c.processorCycles = target_live_sp, cpu.processorCycles
        for _ in range(2000):
            if (c.pc, c.sp) == (0x5b00, target_sp):
                break
            if c.pc in (0x8092, 0xa03d):
                c.pc = (c.stPopWord() + 1) & 65535
                continue
            assert m[c.pc], ('RelocatedLoad16BRK', target_sp, hex(c.pc))
            c.step()
        else:
            raise AssertionError(('RelocatedLoad16 bound', target_sp, hex(c.pc)))
        assert (c.a, c.x, c.y, c.sp) == (target, 0x39, 0x67, target_sp)
        assert c.p & 0xcf == 0x40
        changed_low = [(hex(0x100 + i), guard[i], m[0x100 + i])
            for i in range(0x7b, target_sp - depth + 1)
            if m[0x100 + i] != guard[i]]
        assert not changed_low, (target_sp, changed_low[:12])
        assert bytes(m[0x101 + target_sp:0x200]) == guard[target_sp + 1:]
        assert m.tags == [0xfe, 0x8e, 0xe1, 0xff] and m.low == 0
        count += 1
    return dict(actual_cold_producer_before_snapshot=True, target=target, commit_PC=cpu.pc,
        outer_savedP_offset_from_commit_SP=0x24,
        stack_headroom_bytes=depth, protected_native_transport_half_open=[0x15a, 0x17b],
        valid_entry_SP_inclusive=[first_sp, 255],
        all_valid_SP_returns=count, unused_hardware_stack_unchanged=True,
        AXY_other_P_mapper_SP_preserved=True, Carry_clear=True)


def execute_owner_load(image, ready, target, menu, cookie, fault=None,
                       initial_banks=None, status=0x71, stack_sp=0xd7, probe_stack=False):
    assert target not in (16, 17) or status & 1, 'New owner-status APIs require entry Carry set'
    m = Bus(image, cookie, 0xa5, status, True, fault)
    if initial_banks is not None:
        m.ram = list(map(bytearray, initial_banks))
        m.ram[4][0x1ff0:0x1ff4] = cookie
    else:
        m.ram[4][0x1800:0x1c00] = ready.ram[4][0x1800:0x1c00]
    m.tags[1] = m[0x145] = 0x8e
    m[0x7307], m[0x771], m[0x139] = menu, 0, 255
    m.mask = 30
    c = MPU(memory=m, pc=0xa3e5)
    c.a, c.x, c.y, c.p, c.sp = target, 0x39, 0x67, status, stack_sp
    c.stPushWord(0x5aff)
    minimum = c.sp
    stack_proof = None
    bootstrap_preconditions = []
    low0_retirement = False
    restore_pos = image[C.off(62, C.START):C.off(62, C.STOP)].find(bytes.fromhex('6868a9008d1351'))
    assert restore_pos >= 0
    for steps in range(5_000_000):
        if (c.pc, c.sp) == (0x5b00, stack_sp):
            break
        if probe_stack and c.pc == (0xdba0 if target == 16 else 0xdbcf) and m.tags[2] == 4:
            stack_proof = replay_load16_commit_stack(m, c, stack_sp, minimum, target)
        if c.pc == C.START + restore_pos and m.low == 7:
            assert m.tags[1] == 0xbe and not m.control & 128 and c.p & 4
            low0_retirement = True
        if c.pc == 0xd9e4 and m.tags[2] == 4:
            assert c.x == 0 and c.y == target
        if c.pc == 0xa49c and m.tags[1] == 0x8e:
            assert 1 <= c.a <= 15, ('Retired original tag0 restore entered', target, c.a)
        if c.pc == 0xd9c2 and m.tags[2] == 4:
            assert m.ram[4][0x19c2:0x19d2] == image[C.PREFIX[0] + 0x1c2:C.PREFIX[0] + 0x1d2]
        if c.pc == 0xdaf2 and m.tags[2] == 4:
            assert m.ram[4][0x1a26:0x1a28] == bytes(2) and m[1] == 128 and c.x == 0
            assert m.reads >= 2064
            bootstrap_preconditions.append(dict(full_prefix_reads=m.reads,
                literal_left_zero=True, cache_empty_index=128, X=0, CORE_freshly_verified=True))
        if c.pc in (0x8092, 0xa03d):
            m.pub_calls += 1
            c.pc = (c.stPopWord() + 1) & 65535
            c.processorCycles += 6
            continue
        m.d900 += c.pc == 0xd900 and m.tags[2] == 4
        m.db00 += c.pc == 0xdb00 and m.tags[2] == 4
        assert m[c.pc], ('Owner Load BRK', target, menu, cookie.hex(), hex(c.pc))
        c.step()
        minimum = min(minimum, c.sp)
    else:
        raise AssertionError(('Owner Load bound', target, menu, cookie.hex(), hex(c.pc)))
    assert (c.a, c.x, c.y, c.sp) == (target, 0x39, 0x67, stack_sp)
    ready_z = m.ram[4][0x1ff1:0x1ff3] == bytes.fromhex('590b') and m.ram[4][0x1ff3] in (3, 0x82, 0x83)
    ready_sun = (m.ram[4][0x1ff0:0x1ff3] == bytes.fromhex('53590b') and
                 m.ram[4][0x1ff3] in (3, 0x81, 0x83))
    expected_p = (status & 254) if target == 16 and ready_z or target == 17 and ready_sun else status
    assert c.p & 0xcf == expected_p & 0xcf, (hex(c.p), hex(expected_p))
    assert m.tags == [0xfe, 0x8e, 0xe1, 0xff] and m.low == 0
    return m, dict(target=target, menu=menu, initial_cookie=cookie.hex(),
        fault_source_read=fault, cookie=m.ram[4][0x1ff0:0x1ff4].hex(),
        D900_entries=m.d900, DB00_entries=m.db00, PPUDATA_reads=m.reads,
        minimum_SP=minimum, cycles_with_stubbed_publisher=c.processorCycles,
        AXYP_SP=[c.a, c.x, c.y, c.p, c.sp], Load16_Carry_ready=not bool(c.p & 1) if target == 16 else None,
        OwnerStatus_Carry_ready=not bool(c.p & 1) if target in (16, 17) else None,
        AXY_other_P_SP_preserved=True, actual_commit_stack_proof=stack_proof,
        Zelda_split_bootstrap_preconditions=bootstrap_preconditions,
        Sun_low0_retired_to_common_restore=low0_retirement)


def owner_load_controls(image, ready, baseline):
    """Actual A3E5 entry, matching-tag validation and typed outer-blank menu2."""
    rows = []
    for target, menu, cookie, fault in (
            (0, 2, '00590b80', None), (16, 2, '00590b80', None),
            (0, 8, '53590bff', None), (16, 8, '43590bff', None),
            (0, 2, '00590b80', 300), (16, 2, '00590b80', 300)):
        m, row = execute_owner_load(image, ready, target, menu, bytes.fromhex(cookie), fault,
            probe_stack=target == 16 and menu == 2 and fault is None)
        actual = bytes(m.ram[4][0x1ff0:0x1ff4])
        if fault:
            assert actual[1:3] != bytes.fromhex('590b') and not m.d900
        elif target == 0:
            assert actual == bytes.fromhex('53590b81') and m.d900 == 1
            assert m.ram[5:7] == baseline.ram[5:7]
            assert m.ram[4][0x43d:0x56b] == baseline.ram[4][0x43d:0x56b]
        else:
            assert actual == bytes.fromhex(cookie[:2] + '590b82') and not m.d900
            assert m.ram[5] == m.ram[6] == bytes([0x5a]) * 8192
            assert m.ram[4][0x1c00:0x1f68] == baseline.ram[4][0x1c00:0x1f68]
        if menu == 2:
            assert any(a == 0x2001 and v & 24 == 0 for a, v in m.io)
        else:
            assert not any(a == 0x2001 and v & 24 == 0 for a, v in m.io)
        rows.append(dict(row,
            existing_outer_blank=menu == 2, publication_still_requires_foreground_gate=True))
    return rows


def load16_warm_stack_and_flags(image, ready, zelda, target=16):
    cookie = bytes(zelda.ram[4][0x1ff0:0x1ff4])
    _, first = execute_owner_load(image, ready, target, 8, cookie, initial_banks=zelda.ram)
    depth = 0xd7 - first['minimum_SP']
    first_sp = depth + 0x7a
    for stack_sp in range(first_sp, 256):
        _, row = execute_owner_load(image, ready, target, 8, cookie,
            initial_banks=zelda.ram, stack_sp=stack_sp)
        assert row['PPUDATA_reads'] == 0 and row['OwnerStatus_Carry_ready']
    for status in range(1, 256, 2):
        _, row = execute_owner_load(image, ready, target, 8, cookie,
            initial_banks=zelda.ram, status=status)
        assert row['PPUDATA_reads'] == 0 and row['OwnerStatus_Carry_ready']
    return dict(actual_public_owner_argument=target, entry_Carry_set_required=True,
        private_X2_direct_not_admitted=True, all_Carry_set_input_P=128,
        stack_headroom_bytes=depth, protected_native_transport_half_open=[0x15a, 0x17b],
        valid_entry_SP_inclusive=[first_sp, 255],
        all_valid_SP_returns=256 - first_sp,
        warm_status_path='persistent leaf' if target == 17 else 'A62 PrefixAction',
        outer_savedP_offset_from_warm_X=0x0f if target == 17 else 0x16,
        AXY_other_P_SP_preserved=True, Carry_clear=True)


def sun17_controls(image, ready, baseline, zelda):
    rows = []
    for menu in (2, 8):
        m, row = execute_owner_load(image, ready, 17, menu, C.PREFIX_READY,
            probe_stack=menu == 8)
        assert row['cookie'] == '53590b81' and row['D900_entries'] == 1
        assert row['OwnerStatus_Carry_ready'] and row['Sun_low0_retired_to_common_restore']
        assert m.ram[5:7] == baseline.ram[5:7]
        rows.append(dict(row, case='cold-prefix-only'))
    for fault in (2, 131, 260, 520, 1025, 1538, 2064):
        for menu in (2, 8):
            m, row = execute_owner_load(image, ready, 17, menu, C.PREFIX_READY, fault)
            assert not row['OwnerStatus_Carry_ready'] and not row['D900_entries']
            assert m.ram[4][0x1ff1:0x1ff3] != bytes.fromhex('590b')
            rows.append(dict(row, case='prefix-readback-failure'))
    # Keep actual overwritten EXT/CORE between calls; no test-side remount.
    generic, grow = execute_owner_load(image, ready, 1, 8, C.PREFIX_READY)
    assert grow['cookie'] == '43590b80'
    z, zrow = execute_owner_load(image, ready, 16, 8,
        bytes(generic.ram[4][0x1ff0:0x1ff4]), initial_banks=generic.ram)
    assert zrow['cookie'] == '43590b82' and z.ram[5:7] == generic.ram[5:7]
    rows.append(dict(zrow, case='Zelda-after-generic-overwritten-CORE'))
    m, row = execute_owner_load(image, ready, 17, 8,
        bytes(generic.ram[4][0x1ff0:0x1ff4]), initial_banks=generic.ram)
    assert row['cookie'] == '53590b81' and row['D900_entries'] == 1
    assert m.ram[5:7] == baseline.ram[5:7]
    rows.append(dict(row, case='Sunny-after-generic-overwritten-CORE'))
    foreign, frow = execute_owner_load(image, ready, 1, 8,
        bytes.fromhex('53590b83'), initial_banks=zelda.ram)
    assert frow['cookie'] == '43590b83'
    for target in (0, 17):
        back, brow = execute_owner_load(image, ready, target, 8,
            bytes(foreign.ram[4][0x1ff0:0x1ff4]), initial_banks=foreign.ram)
        assert brow['cookie'] == '53590b81' and brow['D900_entries'] == 1
        assert back.ram[5:7] == baseline.ram[5:7]
        assert back.ram[7][:0x10b8] == baseline.ram[7][:0x10b8]
        rows.append(dict(brow, case='foreign5-6-fresh-Sunny8-clears-Zelda'))
    cached, crow = execute_owner_load(image, ready, 17, 8,
        bytes(back.ram[4][0x1ff0:0x1ff4]), initial_banks=back.ram)
    assert crow['PPUDATA_reads'] == 0 and not crow['D900_entries']
    assert cached.ram == back.ram
    rows.append(dict(crow, case='fully-cached-Sunny-no-copy'))
    for fault in (2, 131, 260, 520, 1025, 1538, 2064):
        m, row = execute_owner_load(image, ready, 17, 8,
            bytes(foreign.ram[4][0x1ff0:0x1ff4]), fault, initial_banks=foreign.ram)
        assert not row['OwnerStatus_Carry_ready'] and not row['D900_entries']
        rows.append(dict(row, case='foreign5-6-prefix-readback-failure'))
    return rows, load16_warm_stack_and_flags(image, ready, cached, target=17)


def original_tags_warm_abi(image, ready):
    tags = int.from_bytes(image[C.off(14, 0xa40b):C.off(14, 0xa40d)], 'little')
    assert tags == 0xa488
    count = 0
    for target in range(16):
        tag = image[C.off(14, tags + target)]
        for status in range(256):
            _, row = execute_owner_load(image, ready, target, 8,
                bytes((tag, 0x59, 0x0b, 0x83)), status=status)
            assert row['PPUDATA_reads'] == row['D900_entries'] == row['DB00_entries'] == 0
            count += 1
    return dict(actual_public_LoadIfNeeded=True, targets=list(range(16)),
        all_input_P=256, cases=count, real_AXYP_SP_preserved=True,
        current_revised_prefix_already_verified=True,
        synthetic_warm_cache_admission_only=True, output_playback_not_claimed=True)


def run(output):
    started = time.monotonic()
    installed = (Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    raw = C.source_parent(installed)
    p = C.plan(raw)
    image = C.reset_test_image(raw, p)
    rebased, rebased_plan = C.candidate(installed)
    restored = bytearray(rebased)
    for row in reversed(p['records']):
        at, before, after = row['offset'], row['before'], row['after']
        assert restored[at:at + len(after)] == after
        restored[at:at + len(before)] = before
    assert bytes(restored) == installed
    assert C.inverse_reset_fixture(image, p) == raw
    changed = set()
    for row in p['records']:
        changed.update(range(row['offset'], row['offset'] + len(row['before'])))
    assert all(a == b or i in changed for i, (a, b) in enumerate(zip(raw, image)))
    ready, cold = execute(image)
    assert cold['D900_entries'] == 0 and cold['DB00_entries'] == 1
    assert cold['PPUDATA_reads'] == 2064
    actual_prefix = bytearray(ready.ram[4][0x1800:0x1c00])
    actual_prefix[p['INIT_symbols']['Operation'] - 0xd800] = 0x91
    assert actual_prefix == image[C.PREFIX[0]:C.PREFIX[1]]
    assert bytes(ready.ram[4][0x1ff0:0x1ff4]) == C.PREFIX_READY
    assert all(bytes(ready.ram[bank]) == bytes([0x5a]) * 8192 for bank in (1, 2, 3, 5, 6, 7))
    assert ready.ram[4][:0x1800] == bytes([0x5a]) * 0x1800
    assert ready.ram[4][0x1ff2] == 11
    warm_cases = 0
    for flags in range(256):
        a, ar = execute(raw, C.FULL, 0xa5, flags, initial_banks=ready.ram)
        b, br = execute(image, C.FULL, 0xa5, flags, initial_banks=ready.ram)
        assert ar['AXYP_SP'] == br['AXYP_SP'] and ar['PPUDATA_reads'] == br['PPUDATA_reads'] == 0
        assert a.ram == b.ram and a.tags == b.tags and a.io == b.io
        warm_cases += 1
    new_warm = []
    for marker in range(0x80, 0x84):
        for tag in (0, 0x43, 0x53, 0x68):
            cookie = bytes((tag, 0x59, 0x0b, marker))
            m, row = execute(image, cookie, 0xa5, initial_banks=ready.ram)
            assert row['PPUDATA_reads'] == row['D900_entries'] == row['DB00_entries'] == 0
            assert m.ram[4][0x1ff0:0x1ff4] == cookie
            assert all(m.ram[b] == bytes([0x5a]) * 8192 for b in (5, 6, 7))
            new_warm.append(dict(cookie=cookie.hex(), reads=0, output_banks_untouched=True,
                synthetic_producer_state=True, current_revised_prefix_already_verified=True))
    foreign, foreign_row = execute(image, C.FULL, warm=0)
    assert foreign_row['PPUDATA_reads'] == 2064 and foreign_row['D900_entries'] == 0
    assert foreign.ram[4][0x1ff0:0x1ff4] == C.PREFIX_READY
    fault_rows = []
    for at in (2, 131, 260, 520, 1025, 1538, 2064):
        m, row = execute(image, fault=at)
        assert row['D900_entries'] == 0
        assert m.ram[4][0x1ff1:0x1ff3] != bytes.fromhex('590b')
        fault_rows.append(dict(source_read=at, reads=row['PPUDATA_reads'], admission_invalid=True))
    refusal, row = execute(image, warm=0xa5, visible=True)
    assert row['PPUDATA_reads'] == 0 and row['D900_entries'] == 0
    # Compare the original complete producer with a CPU adapter entered only
    # after this child's fresh full prefix verification. It is not a placed
    # first-use gateway or a claim that A62 now performs eager construction.
    baseline, before = execute(raw, warm=0xa5)
    sunny, after = execute_owner_load(image, ready, 0, 8, C.PREFIX_READY)
    assert after['D900_entries'] == 1 and after['cookie'] == '53590b81'
    for bank in (5, 6):
        assert sunny.ram[bank] == baseline.ram[bank], bank
    assert sunny.ram[7][:0x10b8] == baseline.ram[7][:0x10b8]
    for lo, hi in ((0, 0x56b), (0xd17, 0x1767), (0x1780, 0x17fb)):
        assert sunny.ram[4][lo:hi] == baseline.ram[4][lo:hi], (lo, hi)
    zelda, ztrace = execute_owner_load(image, ready, 16, 8,
        bytes.fromhex('43590b81'), initial_banks=sunny.ram)
    assert ztrace['D900_entries'] == 0 and ztrace['cookie'] == '43590b83'
    assert zelda.ram[5:7] == sunny.ram[5:7]
    assert zelda.ram[7][:0x10b8] == sunny.ram[7][:0x10b8]
    assert zelda.ram[7][0x10b8:] == baseline.ram[7][0x10b8:]
    assert zelda.ram[4][0x56b:0xd17] == baseline.ram[4][0x56b:0xd17]
    assert zelda.ram[4][0x1c00:0x1f68] == baseline.ram[4][0x1c00:0x1f68]
    assert not any(a == 0x2001 and v & 24 == 0 for m in (sunny, zelda) for a, v in m.io)
    for m in (ready, sunny, zelda):
        assert all(value == image[C.PREFIX[0] + offset - 0x1800]
            for offset, value in m.reader_closure_writes)
    negative = unsafe_consumer_control(raw, ready)
    callers = caller_census(raw)
    generic = generic_prefix_only(image, ready)
    owner_load = owner_load_controls(image, ready, baseline)
    load16_warm = load16_warm_stack_and_flags(image, ready, zelda)
    sun17, sun17_warm = sun17_controls(image, ready, baseline, zelda)
    old_tags_warm = original_tags_warm_abi(image, ready)
    q = dict(schema='deferred-music-boot-source-1226/v1', parent=C.PIN,
        reset_fixture_SHA256=C.H(image), source_only=True,
        installed_parent_SHA256=C.H(installed),
        private_rebased_candidate_SHA256=C.H(rebased), exact_rebased_inverse=True,
        revised_prefix_SHA256=C.H(image[C.PREFIX[0]:C.PREFIX[1]]),
        reader_leaf_writer_closure='All reset/Sunny/Zelda writes to D922..<D93B and D9C2..<DA18 equal the revised prefix; generic1..15 write none. D9E1 routes CORE and CORE tails to unchanged DA18. Persistent helper/leaf tail-FarCall has no RAM continuation across remount. Old tag0 EXT restore is unreachable; 0/17 foreign caches use freshSunny8 and invalidate Zelda.',
        scoped_records=[dict(offset=r['offset'], size=len(r['before']),
            before_SHA256=C.H(r['before']), after_SHA256=C.H(r['after'])) for r in p['records']],
        reset_subcomponent_passed=True, qualified=False, installable=False,
        first_use_closed=False, MusicTest_ensure_closed=False, Mode8_noBlink_qualified=False,
        source_SHA256=C.H(Path(C.__file__).read_bytes()), qualifier_SHA256=C.H(Path(__file__).read_bytes()),
        used=p['used'], envelope=p['envelope'], exact_inverse=True,
        changed_scope='Exact records in PRG62 A154..<A275, PRG14 A407/A498, CHR743 bootstrap and CHR519 secondary loader. Other bytes remain literal; no native/install qualification is implied.',
        reset=cold, full_warm_all_P=warm_cases, new_format_warm_cases=new_warm,
        cold_foreign_header_poisoned_prefix=foreign_row,
        legacy_warm_precondition='Current revised prefix was already fully verified; old-ROM WRAM and savestates are outside admission.',
        prefix_fault_controls=fault_rows,
        later_owner_producers=dict(reference=before, Sunny8=after, Zelda3=ztrace,
            all11_owner_outputs_exact=True, actual_first_caller_qualified=False),
        unsafe_consumer_negative=negative, actual_wrapper_census=callers,
        generic_prefix_only=generic, first_use=p['first_use'],
        owner_Load_controls=owner_load,
        new_Load16_status=load16_warm,
        new_Load17_controls=sun17, new_Load17_warm_status=sun17_warm,
        payload_fault_scope='Existing immutable packet decoders have no checksum/error return. Corrupted compressed-payload rejection is not claimed; tested failures are actual prefix copy/readback comparators.',
        original_tags_warm_AXYP=old_tags_warm,
        new_Load16_contract=p['new_Load16_status'],
        owner_group_plan=p['owner_groups'],
        fixture_scope='Real A62/prefix/decoder/D900/secondary-loader bytes with buffered actual CHR and eight physical WRAM banks. Available-vblank status; X5PublishChr is stubbed. No public continuation, interrupt, physical-frame, UI pixel or audio equivalence claim.',
        Mesen=False, ROM_files=0, installed=False, public_delivery=False,
        elapsed_seconds=round(time.monotonic() - started, 3))
    output.mkdir(parents=True, exist_ok=True)
    path = output / 'deferred-music-boot-source.json'
    path.write_text(json.dumps(q, indent=2) + '\n')
    print(json.dumps(dict(reset_subcomponent_passed=True, qualified=False, first_use_closed=False,
        bytes=p['used'], reset=cold, warm_cases=warm_cases, faults=len(fault_rows),
        receipt=str(path), elapsed_seconds=q['elapsed_seconds']), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', required=True, type=Path)
    run(ap.parse_args().output)
