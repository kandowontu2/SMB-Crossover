"""Pure in-memory jukebox NMI/IRQ and portrait-lifetime qualification.

No emulator, source tree, ROM, receipt or capture is written.  The finite
peripheral model executes the installed mapper/SMC/AudioUpdate/NMI code.
It is not a physical PPU/APU timing or listening qualification.
"""
from collections import Counter
from pathlib import Path
from copy import deepcopy
from verify_native_relocation import NesMPU
import component_jukebox_1226 as J


FRAME = 89342
VSTART = 241 * 341 + 1
VEND = 261 * 341 + 1


class Bus(list):
    """Eight physical WRAM banks, native bank windows and bounded PPU reads."""
    def __init__(self, raw):
        super().__init__([0] * 65536)
        self.raw = bytes(raw)
        self.maps = [0xfe, 0xe2, 0xe2, 0xff]
        self.ram = [bytearray(8192) for _ in range(8)]
        self.low = 0
        self.chr = [0] * 12
        self.upper = 0
        self.last = 8
        self.address = self.toggle = self.buffer = 0
        self.vram = bytearray(0x4000)
        self.ppuctrl = 0xa8
        self.ppumask = 0x1e
        self.status_clear = -1
        self.physical = False
        self.clock = 0
        self.point = None
        self.IO = []
        self.writes = []
        self.reads = []
        self.ctrl = []
        self.watch_header = False
        self.header_access = []
        self[0x15a:0x17b] = raw[8208:8241]
        self[0x145] = 0xe2
        self[0x7da1] = 0xe2
        self[0x779], self[0x77a] = 0xa8, 0x1e
        self[0x139] = 0xff
        self[0x7307] = 8
        self[0x6e1] = 1
        self[0x5113] = 0
        self[0x5102], self[0x5103] = 2, 1
        self.clear()

    def clear(self):
        self.IO.clear()
        self.writes.clear()
        self.reads.clear()
        self.ctrl.clear()

    def fork(self, raw=None):
        child = list.__new__(type(self))
        list.__init__(child, list.__iter__(self))
        child.__dict__ = deepcopy(self.__dict__)
        if raw is not None:
            child.raw = bytes(raw)
        child.clear()
        return child

    def __getitem__(self, at):
        if not isinstance(at, int):
            return super().__getitem__(at)
        if self.watch_header and self.low == 0 and 0x7383 <= at < 0x738b:
            self.header_access.append(('read', self.point, at, self.ram[0][at & 8191]))
        if at == 0x2002:
            self.toggle = 0
            if not self.physical:
                return 128
            dots = (self.clock + 3) * 3
            frame, dot = divmod(dots, FRAME)
            result = 128 if VSTART <= dot < VEND and self.status_clear != frame else 0
            if result:
                self.status_clear = frame
            return result
        if at == 0x2007:
            old = self.buffer
            address = self.address & 0x3fff
            if address < 0x2000:
                slot = 8 + ((address >> 10) & 3) if self.last == 8 else address >> 10
                page = self.chr[slot]
                self.buffer = self.raw[J.PRG_END + page * 1024 + (address & 1023)]
            else:
                self.buffer = self.vram[address]
            self.address = (self.address + (32 if self.ppuctrl & 4 else 1)) & 0x7fff
            return old
        if at in (0x4016, 0x4017):
            return 0
        if 0x6000 <= at < 0x8000:
            return self.ram[self.low][at & 8191]
        if at >= 0x8000:
            tag = self.maps[(at - 0x8000) // 8192]
            return self.raw[J.off(tag & 127, at)] if tag & 128 else self.ram[tag & 7][at & 8191]
        return super().__getitem__(at)

    def __setitem__(self, at, value):
        if not isinstance(at, int):
            return super().__setitem__(at, value)
        value &= 255
        if hasattr(self, 'writes'):
            self.writes.append((self.point, at, value))
            if 0x2000 <= at < 0x6000:
                self.IO.append((at, value))
        if getattr(self, 'watch_header', False) and self.low == 0 and 0x7383 <= at < 0x738b:
            self.header_access.append(('write', self.point, at, value))
        if 0x6000 <= at < 0x8000:
            self.ram[self.low][at & 8191] = value
            if self.low == 0:
                list.__setitem__(self, at, value)
            return
        if at >= 0x8000:
            tag = self.maps[(at - 0x8000) // 8192]
            assert not tag & 128, ('ROM write', self.point, hex(at), value)
            self.ram[tag & 7][at & 8191] = value
            if tag & 7 == 0:
                list.__setitem__(self, 0x6000 + (at & 8191), value)
            return
        if 0x5114 <= at <= 0x5117:
            self.maps[at - 0x5114] = value
        elif at == 0x5113:
            self.low = value & 7
        elif at == 0x5130:
            self.upper = value & 3
        elif 0x5120 <= at <= 0x512b:
            self.chr[at - 0x5120] = self.upper * 256 + value
            self.last = 8 if at >= 0x5128 else 0
        elif at == 0x2000:
            self.ppuctrl = value
            self.ctrl.append((self.clock, value))
        elif at == 0x2001:
            self.ppumask = value
        elif at == 0x2005:
            self.toggle ^= 1
        elif at == 0x2006:
            self.address = ((self.address & 255) | (value << 8)) if not self.toggle else ((self.address & 0x7f00) | value)
            self.toggle ^= 1
        elif at == 0x2007:
            self.vram[self.address & 0x3fff] = value
            self.address = (self.address + (32 if self.ppuctrl & 4 else 1)) & 0x7fff
        list.__setitem__(self, at, value)


class CPU(NesMPU):
    def step(self):
        m = self.memory
        m.clock = self.processorCycles
        m.point = ((m.maps[(self.pc - 0x8000) // 8192] & 127) if self.pc >= 0x8000 else -1, self.pc)
        assert m[self.pc] != 0, ('Native BRK', m.point, self.sp)
        return super().step()


def regs(c):
    return c.a, c.x, c.y, c.p, c.sp, c.pc


def machine(m, pc, *, a=0x39, x=0x57, y=0xa3, p=0x31, sp=0xd7):
    c = CPU(memory=m, pc=pc)
    c.a, c.x, c.y, c.p, c.sp = a, x, y, p, sp
    return c


def until(c, stop, *, bound=300000, watch=None):
    minimum = c.sp
    for steps in range(bound):
        if (c.pc, c.sp) == stop:
            return dict(steps=steps, cycles=c.processorCycles, minimum_SP=minimum)
        if watch:
            watch(c)
        c.step()
        minimum = min(minimum, c.sp)
    raise AssertionError(('Native CPU bound', c.memory.point, c.sp))


def _persistent(m, sp, *, omit_clock=False):
    # The native SMC image is live code in the low stack arena.  Dead stack
    # temporaries above it are not public state; live bytes above SP are.
    addresses = (*range(0x100), *range(0x15a, 0x17b),
                 *range(0x101 + sp, 0x800), *range(0x5c00, 0x8000))
    if omit_clock:
        addresses = tuple(at for at in addresses if at != J.RAM['Clock'])
    return (bytes(m[at] for at in addresses), tuple(map(bytes, m.ram[1:])),
            tuple(m.maps), m.low, tuple(m.chr), m.upper, m.address,
            m.toggle, m.buffer, bytes(m.vram), m.ppuctrl, m.ppumask)


def vector(seed, kind, raw=None):
    m = seed.memory.fork(raw)
    c = machine(m, seed.pc, a=seed.a, x=seed.x, y=seed.y, p=seed.p, sp=seed.sp)
    watched = m.watch_header
    m.watch_header = False
    before = regs(c)
    live = bytes(m[at] for at in range(0x101 + c.sp, 0x200))
    smc = bytes(m[0x15a:0x17b])
    clock = m[J.RAM['Clock']]
    m.watch_header = watched
    c.nmi() if kind == 'NMI' else c.irq()
    gates = []
    def watch(q):
        if q.pc == 0xb79f and q.memory.maps[1] == 0x85:
            gates.append((q.a, q.x, q.y, q.p))
            assert q.a == 0, ('Actual SoundEngine gate A', gates[-1])
    result = until(c, (seed.pc, seed.sp), watch=watch)
    m.watch_header = False
    assert regs(c) == before
    assert bytes(m[at] for at in range(0x101 + c.sp, 0x200)) == live
    assert bytes(m[0x15a:0x17b]) == smc
    return m, dict(result, gate_entries=gates, Clock_before=clock,
                   Clock_after=m[J.RAM['Clock']], restored_AXYP_SP_PC=True)


def gate_returns(raw):
    records, p = J.plan(raw, promoted_aliases=(1,))
    image = J.apply(raw, records)
    rows = []
    for menu in (0, 2, 3, 7, 8):
        for busy in (False, True):
            for clock in (0, 127, 255):
                original = Bus(image)
                original[0x7307] = menu
                original[0x139] = 255 if busy else 0
                original[J.RAM['Clock']] = clock
                seed = machine(original, 0x5b00)
                old, a = vector(seed, 'NMI', raw)
                new, b = vector(seed, 'NMI', image)
                assert a['gate_entries'] and b['gate_entries']
                assert _persistent(old, seed.sp, omit_clock=True) == _persistent(new, seed.sp, omit_clock=True), (menu, busy, clock, 'NMI persistent state')
                assert old.IO == new.IO, (menu, busy, clock, 'NMI IO')
                expected = int(menu == 8)
                assert (new[J.RAM['Clock']] - old[J.RAM['Clock']]) & 255 == expected
                rows.append(dict(menu=menu, busy=busy, clock=clock,
                                 cycles=[a['cycles'], b['cycles']],
                                 gates=len(b['gate_entries']), minimum_SP=b['minimum_SP']))
    return dict(passed=True, cases=len(rows), rows=rows,
                actual_AudioUpdate_and_SoundEngine=True,
                actual_native_NMI_return=True, gate_entry_A0=True,
                ordered_hardware_writes_exact=True,
                scope='Stopped native Mario browser and ordinary title/menu gates. Complete native NMI and its actual AudioUpdate continuation execute. All caller registers/live stack/SMC/maps and persistent state match except the declared mode8 Clock increment. No physical raster timing claim.')


def legacy_pointer_counterexample(raw):
    """Retain the rejected73BA timer-placement counterexample."""
    records, p = J.plan(raw, promoted_aliases=(1,))
    image = J.apply(raw, records)
    rows = []
    for body in (1, 0xe9):
        m = Bus(image)
        m.maps[1] = 0xe3
        m[0x145] = 0xe3
        # Native initialized mode8 ancestry: no gameplay enemy update runs.
        m[0x771], m[0x7307] = 0, 8
        m[0x6e1] = body
        m[0x6b06], m[0x6b07] = 0x60, 0xc0
        values = bytes((11, 22, 33, 44, 0xc1, 66, 77, 1))
        for index, value in enumerate(values):
            m[0x73ba + index] = value
        m.clear()
        c = machine(m, 0xa09c)
        c.stPushWord(0x5aff)
        # This is the real continuation immediately after X5PortraitRender's
        # FarCall26:B07C, before graphics selection and record consumption.
        result = until(c, (0xa0b6, 0xd2))
        after = bytes(m[0x73ba + i] for i in range(8))
        touched = [dict(point=point, address=at, value=value)
                   for point, at, value in m.writes if 0x73ba <= at < 0x73d1]
        rows.append(dict(body=body, before=values.hex(), after=after.hex(),
                         writes=touched, changed=[i for i, (a, b) in enumerate(zip(values, after)) if a != b], **result))
    save = J.span(raw, 99, 0xac26, 15)
    restore = J.span(raw, 99, 0xacf9, 16)
    assert save == bytes.fromhex('a20b8a0a0aa8bdc57399c302ca10f3')
    assert restore == bytes.fromhex('a20b8a0a0aa8b9c3029dc573ca10f360')
    safe = all(not row['changed'] for row in rows)
    return dict(passed=safe, actual_portrait_FarCall=True, rows=rows,
                existing_save=dict(PC=0xac26, bytes=save.hex(),
                                   SRAM_half_open=[0x73c5, 0x73d1],
                                   OAM_X_cells=[0x2c3 + 4 * i for i in range(12)]),
                existing_restore=dict(PC=0xacf9, bytes=restore.hex()),
                widening_without_rebase='X22 with original OAM base02C3 reaches031B, outside OAM. It is not a stack loop.',
                defect=None if safe else 'The retired73BA timer proposal aliases live HpPrepareNativePointers output. The current7383 header placement avoids these pointer bytes. Existing Picture restore retains only original browser fields73C5..<73D1; merely widening its loop would leave OAM or corrupt a live pointer under NMI.')


def cold_gaps(raw):
    """Actual16 public cold loads with a cycle-driven PPUSTATUS wait model.

    No NMI is manufactured during the public loader's explicitly NMI-disabled
    interval.  PPUSTATUS polling runs the same CPU until the next vblank edge.
    The resulting durations describe this source model, not hardware timing.
    """
    import study_cf_main_hot_lag_1214 as Hot
    banks, bootstrap = Hot.boot_banks(raw)
    # Existing public tag directory is read by CMP abs,Y in its first48B.
    prefix = J.span(raw, 14, 0xa3e5, 48)
    candidates = [int.from_bytes(prefix[i + 1:i + 3], 'little')
                  for i in range(len(prefix) - 2) if prefix[i] == 0xd9]
    assert len(candidates) == 1, candidates
    tags = J.span(raw, 14, candidates[0], 16)
    assert tags == bytes((83, 67, 77, 49, 50, 51, 90, 71, 97, 98, 99, 100, 101, 102, 103, 104))
    rows = []
    for tag in range(16):
        m = Bus(raw)
        for index, data in enumerate(banks, 4):
            m.ram[index][:] = data
        m.maps[1], m.maps[2] = 0x8e, 4
        m[0x145], m[0x7da1] = 0x8e, 4
        m.ram[4][0x1ff0] = 255
        m.physical = True
        m.clear()
        c = machine(m, 0xa3e5, a=tag, x=57, y=103, p=0x75)
        c.stPushWord(0x5aff)
        result = until(c, (0x5b00, 0xd7), bound=4000000)
        assert m.ram[4][0x1ff0] == tags[tag], ('Cold tag not published', tag)
        assert m.ctrl and m.ctrl[0][1] & 128 == 0 and m.ctrl[-1][1] & 128
        assert all(value & 128 == 0 for _, value in m.ctrl[:-1]), ('NMI enabled inside cold loader', tag, m.ctrl)
        disabled_from, enabled_at = m.ctrl[0][0], m.ctrl[-1][0]
        physical_ticks = (enabled_at * 3 + FRAME - 1) // FRAME - (disabled_from * 3) // FRAME
        rows.append(dict(tag=tag, **result, NMI_disabled_cycles=enabled_at - disabled_from,
                         physical_frame_upper_bound=physical_ticks,
                         NMI_enabled_before_return_cycles=result['cycles'] - enabled_at,
                         new_gate_ticks_inside_disabled_interval=0))
    return dict(passed=True, cases=16, rows=rows,
                maximum_physical_frame_upper_bound=max(row['physical_frame_upper_bound'] for row in rows),
                every_interval_below256_physical_frames=all(row['physical_frame_upper_bound'] < 256 for row in rows),
                all_cold_clock_ticks_zero=True, bootstrap=bootstrap,
                scope='Installed16-tag public A14:A3E5 cold loaders with actual eight-bank boot outputs and physical-vblank polling model. NMI-enable bit is off throughout each synchronous load and restored only near RTS. Browser actor-picture work and arbitrary audio/catch-up scheduling are separate.')


def header_browser(raw, heroes=(27,), *, audio_ticks=0):
    """Original real browser/portrait calls with stale native enemy flags.

    The proposed helper-header bytes contain recognizable nonzero values,
    HpValid is invalid, and all six old native enemy flags remain live.  This
    is deliberately stronger than assuming title setup cleared those flags.
    No jukebox byte is installed for this old-reader/writer exclusion check.
    """
    import study_cf_main_hot_lag_1214 as Hot
    banks, _ = Hot.boot_banks(raw)
    rows = []
    for hero in heroes:
        m = Bus(raw)
        for index, data in enumerate(banks, 4):
            m.ram[index][:] = data
        m.maps[1] = 0x8e
        m[0x145] = 0x8e
        m[0x7307], m[0x771] = 8, 0
        m[0x73c9], m[0x73ca], m[0x73cb], m[0x7308] = hero, 0, 0, 0x80
        m[0x2ff] = 255
        m[0x7382] = 0
        before = bytes((19, 37, 59, 73, 101, 127, 151, 181))
        for index, value in enumerate(before):
            m[0x7383 + index] = value
        # Include old actors rather than relying on cleared title arrays.
        for index in range(6):
            m[0x10 + index] = 1
            m[0x17 + index] = 0x25
            m[0x1f + index] = 0x40
        m.watch_header = True
        m.clear()
        c = machine(m, 0xa2ec)
        c.stPushWord(0x5aff)
        result = until(c, (0x5b00, 0xd7), bound=4000000)
        m.watch_header = False
        after = bytes(m[0x7383 + i] for i in range(8))
        assert before == after and not m.header_access, (hero, m.header_access[:8], before.hex(), after.hex())
        assert m[0x7382] == 0
        audio = []
        for index in range(audio_ticks):
            m[0x139] = 0 if index & 1 else 255
            m.header_access.clear()
            m.watch_header = True
            seed = machine(m, 0x5b00)
            m, tick = vector(seed, 'NMI', raw)
            m.watch_header = False
            assert not m.header_access, ('Audio helper-header access', hero, index, m.header_access[:8])
            assert bytes(m[0x7383 + i] for i in range(8)) == before
            audio.append(dict(tick=index, busy=not bool(index & 1),
                              cycles=tick['cycles'], minimum_SP=tick['minimum_SP']))
        rows.append(dict(hero=hero, helper_header_reads_writes=0,
                         old_enemy_flags_retained=True, audio_ticks=audio, **result))
    return dict(passed=True, rows=rows, cases=len(rows),
                proposed_temporal_half_open=[0x7383, 0x738b], HpValid=0,
                scope='Original A14 browser through actual A99 playback, changed-picture callback and full return; actual native actor flags remain live. Eight proposed header bytes are neither read nor written by these evaluated callbacks. Not a production allocation or native visual claim.')


def header_lifecycle(raw):
    """Actual same-size Enter, Hook B return, and stale-helper reconfigure."""
    old = bytes.fromhex('a9008d8273a20b9dc573ca10fa')
    new = bytes.fromhex('a900a20b9d82739dc573ca10f7')
    assert J.span(raw, 99, 0xa126, 13) == old
    records, info = J.plan(raw, promoted_aliases=(1,))
    image = J.apply(raw, records)
    at = J.off(99, 0xa126)
    assert image[at:at + 13] == new
    assert image[at + 13:at + 24] == raw[at + 13:at + 24]
    m = Bus(image)
    m.maps[1], m[0x145] = 0xe3, 0xe3
    for index in range(91):
        m[0x7382 + index] = (index * 17 + 37) & 255
    pointers = bytes(m[0x73ba + index] for index in range(11))
    c = machine(m, 0xa126)
    c.stPushWord(0x5aff)
    enter = until(c, (0x5b00, 0xd7))
    assert bytes(m[0x7382 + index] for index in range(12)) == bytes(12)
    assert bytes(m[0x73c5 + index] for index in range(12)) == bytes(12)
    assert bytes(m[0x73ba + index] for index in range(11)) == pointers
    assert (m[0x7307], m[0x775]) == (7, 1)
    # Use the actual Hook -> A14 -> A99 B continuation.  Clock-Last produces
    # D8, the live manual-platform Support tag, before the mandatory footer
    # clears Delta/Support at the public return.  No fixture repairs it.
    m[0x7307], m[0x7308] = 8, 64
    for index in range(8):
        m[0x7383 + index] = 19 + index * 23
    m[0x7382] = 0
    m[J.RAM['Flags']], m[J.RAM['Initialized']] = 1, 1
    m[J.RAM['Clock']], m[J.RAM['Last']] = 216, 0
    m.maps[1], m[0x145] = 0xe2, 0xe2
    for index in range(3):
        m[0x73ab + index] = index + 1
        m[0x73ae + index] = index + 1
        m[0x10 + index] = 1
        m[0x17 + index] = 0x25
        m[0x1f + index] = 0x40
    m.watch_header = True
    m.header_access.clear()
    c = machine(m, info['symbols']['Hook'])
    c.stPushWord(0x5aff)
    leave = until(c, (0x5b00, 0xd7))
    m.watch_header = False
    assert m[0x7382] == 0 and m[0x7307] == 3
    assert m[J.RAM['Delta']] == m[J.RAM['Flags']] == m[J.RAM['Initialized']] == 0
    assert any(op[0] == 'write' and op[2:] == (J.RAM['Delta'], 216)
               for op in m.header_access)
    assert m.header_access[-1][0] == 'write' and m.header_access[-1][2:] == (J.RAM['Delta'], 0)
    footer_returns = []
    for flags in (0, 0x40, 0x41, 0x80, 0x81):
        for offset, head in ((0, 0), (1, 0), (0, 0x23)):
            f = m.fork(image)
            f.watch_header = False
            f.maps[1], f[0x145] = 0xe2, 0xe2
            f[J.RAM['Flags']], f[J.RAM['Delta']] = flags, 216
            f[0x4ae], f[0x4af] = offset, head
            q = machine(f, info['symbols']['Footer'])
            q.stPushWord(0x5aff)
            result = until(q, (0x5b00, 0xd7))
            assert f[J.RAM['Delta']] == 0
            footer_returns.append(dict(flags=flags, queue=[offset, head], **result))
    # Both area setup and the first gameplay spawn gate use this original
    # Configure.  The release-before-clear Support read is admitted only with
    # the actual FooterDone-produced0; all other header reads follow writes.
    rows = []
    # Current manual-helper factoring moved Configure inside its owned bank;
    # the historical debug label ABAC is now an operand, not an entry.
    assert J.span(raw, 26, 0xab99, 26) == bytes.fromhex('a2028ed4732005b3aed473ca10f4a900a25a9d8273cae0ffd0f8')
    assert J.span(raw, 26, 0xad0b, 32) == bytes.fromhex('ad8273f0182059abcd8473d010208eaccd8573d008ade17fcd8673f0032099ab')
    assert J.span(raw, 26, 0xb305, 17) == bytes.fromhex('e002b00aad8973c9d8d0034c46b24cdcac')
    for entry in (0xab99, 0xad0b):
        x = m.fork(raw)
        x.maps[1], x[0x145] = 0x9a, 0x9a
        x[0x771], x[0x0f] = 1, 8
        x[0x753], x[0x754] = 1, 0
        x[0x6002], x[0x7fe1] = 0, 1
        x[0x764], x[0x761] = 0, 0
        x.watch_header = True
        x.header_access.clear()
        c = machine(x, entry, x=0, y=0)
        c.stPushWord(0x5aff)
        result = until(c, (0x5b00, 0xd7))
        x.watch_header = False
        written = set()
        support_reads = []
        for operation in x.header_access:
            if operation[0] == 'write':
                written.add(operation[2])
            else:
                if operation[2] not in written:
                    assert operation[1:] == ((26, 0xb309), J.RAM['Delta'], 0), ('Old loan consumed before reconfigure', entry, operation)
                    support_reads.append(operation)
        assert written == set(range(0x7383, 0x738b)) and x[0x7382] == 1, (hex(entry), sorted(written), x[0x7382], x.header_access[:12])
        rows.append(dict(entry=entry, every_other_header_byte_overwritten_before_read=True,
                         preclear_Support_reads=support_reads,
                         old_helper_release_executed=True, **result))
    return dict(passed=True, Enter_prefix_before=old.hex(), Enter_prefix_after=new.hex(),
                Enter_bytes=24, Enter_tail11_literal=True,
                no_stack_growth=True, pointer_buffer_first11_literal=True,
                enter=enter, actual_Hook_B_exit=leave,
                unconditional_FooterDone_cases=footer_returns, reconfigure=rows,
                contract='Menu8 owns only7383..<738B while original HpValid is0. Actual Hook B exit retains invalidation and its unconditional FooterDone resets Delta/HpSupport0. The real release-before-clear at26:B309 consequently rejects the D8 manual-support route. Original HpConfigure/HpSpawnAndTrack release stale native actors, clear all91 helper bytes, and initialize the normal helper owner. All other header reads follow native overwrites. Enter invalidation/clears are independent of stale title/GameOver actor flags; this is not an end-to-end GameOver native run.')


def e_bank_lifetime(raw):
    """Reproduce the wrong-E gate and execute the ordinary stopped repair."""
    import study_cf_main_hot_lag_1214 as Hot
    banks, _ = Hot.boot_banks(raw)
    assert J.span(raw, 127, 0xe4d7, 9) == bytes.fromhex('adae04d0034ca7a360')
    stages = []

    def seed():
        m = Bus(raw)
        for index, data in enumerate(banks, 4):
            m.ram[index][:] = data
        m.maps[1], m[0x145] = 0x8e, 0x8e
        m[0x7307], m[0x771], m[0x139] = 8, 0, 0
        m[0x73c9], m[0x73ca], m[0x73cb] = 27, 0, 0
        m[0x2ff], m[0x2fb] = 255, 0
        return m

    def state(label, m):
        value = dict(stage=label, physical_E=m.maps[3] & 127,
                     Playing=m[0x73cc], Pending=m[0x2fb],
                     queue=[m[0x4ae], m[0x4af]])
        stages.append(value)
        return value

    def main(m, pressed, *, stop_at_gate=False):
        m[0x7308] = pressed
        m.maps[1], m[0x145] = 0x8e, 0x8e
        m.clear()
        c = machine(m, 0xa2ec)
        c.stPushWord(0x5aff)
        minimum = c.sp
        for steps in range(4000000):
            if (c.pc, c.sp) == (0x5b00, 0xd7):
                return dict(returned=True, steps=steps, cycles=c.processorCycles,
                            minimum_SP=minimum)
            if stop_at_gate and c.pc == 0xe4d7:
                return dict(returned=False, steps=steps, cycles=c.processorCycles,
                            minimum_SP=minimum, physical_E=m.maps[3] & 127,
                            gate_bytes=bytes(m[0xe4d7+i] for i in range(9)).hex())
            c.step()
            minimum = min(minimum, c.sp)
        raise AssertionError(('E-bank Main bound', m.point, c.sp))

    def nmi(m):
        m[0x139] = 0
        x, result = vector(machine(m, 0x5b00), 'NMI', raw)
        result['E_writes'] = [dict(point=point, tag=value, physical=value & 127)
                              for point, address, value in x.writes if address == 0x5117]
        return x, result

    direct = seed()
    first = main(direct, 0x80)
    state('direct A returned', direct)
    direct, first_nmi = nmi(direct)
    state('direct A first NMI', direct)
    wrong = main(direct, 0, stop_at_gate=True)
    assert not wrong['returned'] and wrong['physical_E'] == 109
    assert wrong['gate_bytes'] == J.span(raw, 109, 0xe4d7, 9).hex()
    assert wrong['gate_bytes'] != J.span(raw, 127, 0xe4d7, 9).hex()

    stopped = seed()
    stop = main(stopped, 0x10)
    state('normal Stop/Changed returned', stopped)
    assert stopped.maps[3] & 127 == 127 and stopped[0x2fb] & 128
    stopped, stopped_nmi = nmi(stopped)
    state('first packet consumed', stopped)
    assert not stopped[0x4ae] and not stopped[0x4af] and stopped[0x2fb] & 128
    details = main(stopped, 0)
    state('normal idle queued deferred details', stopped)
    assert not stopped[0x2fb] & 128 and stopped[0x4ae]
    stopped, details_nmi = nmi(stopped)
    state('deferred details consumed', stopped)
    assert not stopped[0x4ae] and not stopped[0x4af] and not stopped[0x2fb] & 128
    play = main(stopped, 0x80)
    state('A after both phases returned', stopped)
    stopped, playing_nmi = nmi(stopped)
    state('first playing NMI', stopped)
    idle = main(stopped, 0)
    state('playing idle returned', stopped)
    return dict(passed=True, hero=27, background=0,
                original_E127_gate=J.span(raw, 127, 0xe4d7, 9).hex(),
                direct_A_counterexample=dict(first=first, NMI=first_nmi, wrong_gate=wrong),
                stopped_path=dict(stop=stop, first_NMI=stopped_nmi, details=details,
                                  details_NMI=details_nmi, play=play,
                                  playing_NMI=playing_nmi, idle=idle),
                stages=stages,
                contract='The original stopped Changed path maps E127 for Picture and deferred details. Queue-empty alone after its first NMI is insufficient: negative02FB still requires one ordinary idle input and another packet flush before A. Once playback begins, native AudioUpdate may retain DMC E109; this is safe only when the deferred E127 gate is no longer pending. No bank rewrite or synthetic callback is used.')


def interrupt_boundaries(raw):
    """Bind fixture ownership to the exact native symbols and live bytes."""
    import audit_lives_roster_names_1214 as Packet
    from check_tmnt_render_oa import address, location
    owner = Packet.Current.Cadence.Previous.Authority
    b = owner.scoped_load(owner.AUTHORITY)
    nmi_disable = address(b, 'NmiDisable')
    assert nmi_disable == 0x139
    game_at = location(b, 'GameLoop')
    game_pc = address(b, 'GameLoop')
    assert raw[game_at:game_at+5] == bytes.fromhex('a9ff8d3901')
    nmi = int.from_bytes(J.span(raw, 127, 0xfffa, 2), 'little')
    irq = int.from_bytes(J.span(raw, 127, 0xfffe, 2), 'little')
    nmi_head = J.span(raw, 127, nmi, 32)
    assert nmi_head.count(bytes.fromhex('ad390110')) == 1
    return dict(NmiDisable=nmi_disable,
                GameLoop=dict(PC=game_pc, physical_PRG=(game_at-16)//8192,
                              head5=raw[game_at:game_at+5].hex()),
                NMI=dict(PC=nmi, head32=nmi_head.hex()), IRQ=dict(PC=irq),
                authority='Scoped current symbol packet; every address is rebound to these E27 actual bytes.')


def gate_irq_cuts(raw):
    """Native nested IRQ at every reached rewritten audio-gate cut."""
    records, _ = J.plan(raw, promoted_aliases=(1,))
    image = J.apply(raw, records)
    rows = []
    minimum = 255
    heads = set()
    for menu in (3, 8):
        for clock in (0, 255):
            m = Bus(image)
            m[0x7307], m[0x139], m[J.RAM['Clock']] = menu, 255, clock
            c = machine(m, 0x5b00)
            c.nmi()
            checked = 0
            def probe(q):
                nonlocal checked, minimum
                if q.memory.maps[1] != 0x85 or not 0xb79f <= q.pc < 0xb7b4:
                    return
                assert not q.p & q.INTERRUPT, ('Actual lag NMI did not unmask IRQ', hex(q.pc), q.p)
                if q.pc == 0xb79f:
                    assert q.a == 0
                old, a = vector(q, 'IRQ', raw)
                new, b = vector(q, 'IRQ', image)
                assert b['steps'] > 0
                assert _persistent(old, q.sp) == _persistent(new, q.sp)
                assert old.IO == new.IO
                minimum = min(minimum, b['minimum_SP'])
                heads.add(q.pc)
                checked += 1
            result = until(c, (0x5b00, 0xd7), watch=probe)
            rows.append(dict(menu=menu, clock=clock, IRQ_cuts=checked, **result))
    assert minimum > 0x7a
    return dict(passed=True, IRQ_cuts=sum(row['IRQ_cuts'] for row in rows),
                distinct_gate_heads=len(heads), minimum_SP=minimum, rows=rows,
                scope='Complete actual lag NMI reaches the rewritten gate with A0 and IRQ unmasked by its native CLI. Every reached gate instruction cut executes the actual nested IRQ and returns with exact registers, live stack, SMC, maps, memory and ordered IO. Normal NMI paths with masked IRQ do not admit a nested IRQ. No physically impossible same-frame nested NMI is injected.')


def changed_cuts(raw):
    """Actual IRQ/lag-NMI returns at foreground helper instruction cuts."""
    records, info = J.plan(raw, promoted_aliases=(1,))
    image = J.apply(raw, records)
    spans = [tuple(row['A_half_open']) for row in info['placements']]
    cases = (
        ('initial_footer', {}),
        ('idle_empty', dict(Initialized=1)),
        ('enable_chord', dict(Initialized=1, Buttons=0xa0, Pressed=0xa0)),
        ('disable_chord', dict(Initialized=1, Flags=1, Buttons=0xa0, Pressed=0xa0)),
        ('timer_delta', dict(Initialized=1, Flags=1, Clock=37, Last=30, TimerLo=250, TimerHi=3)),
        ('random_stop', dict(Initialized=1, Flags=1, TimerHi=28, TimerLo=32, Clock=53, Last=53)),
        ('pending_details', dict(Initialized=1, Flags=1, TimerHi=255, Pending=255)),
        ('start_pending', dict(Initialized=1, Flags=1, TimerHi=255)),
        ('busy_offset', dict(Initialized=1, Flags=0x41, Offset=7, Buffer=0x23)),
        ('busy_head', dict(Initialized=1, Flags=0x81, Buffer=0x23)),
        ('manual_stop', dict(Initialized=1, Flags=1, Pressed=0x10)),
        ('B_exit', dict(Initialized=1, Flags=1, Pressed=0x40, Clock=216)),
    )
    checked, heads, summaries = Counter(), set(), []
    stack_min = 255
    for label, values in cases:
        m = Bus(image)
        m.maps[1], m[0x145] = 0xe2, 0xe2
        m[0x7307], m[0x771], m[0x139] = 8, 0, 255
        m[0x73c9], m[0x73ca], m[0x73cb], m[0x2ff] = 0, 0, 0, 0
        for name, value in values.items():
            m[J.RAM[name]] = value
        c = machine(m, info['symbols']['Hook'])
        c.stPushWord(0x5aff)
        seen = set()
        row_counts = Counter()
        def probe(q):
            nonlocal stack_min
            if q.memory.maps[1] != 0xe2 or not any(lo <= q.pc < hi for lo, hi in spans):
                return
            # Include every loop iteration with a distinct live X/Y.  Other
            # repeated paths are redundant for this finite return check.
            key = q.pc, q.x, q.y
            if key in seen:
                return
            seen.add(key)
            heads.add(q.pc)
            for kind in ('IRQ', 'NMI'):
                old, a = vector(q, kind, raw)
                new, b = vector(q, kind, image)
                assert _persistent(old, q.sp, omit_clock=True) == _persistent(new, q.sp, omit_clock=True), (label, hex(q.pc), kind, 'persistent state')
                assert old.IO == new.IO, (label, hex(q.pc), kind, 'ordered IO')
                expected = int(kind == 'NMI' and q.memory[J.RAM['Menu']] == 8)
                assert (new[J.RAM['Clock']] - old[J.RAM['Clock']]) & 255 == expected, (label, hex(q.pc), kind, 'Clock')
                if kind == 'IRQ':
                    assert b['steps'] > 0, ('IRQ unexpectedly masked', label, hex(q.pc), q.p)
                checked[kind] += 1
                row_counts[kind] += 1
                stack_min = min(stack_min, b['minimum_SP'])
        result = until(c, (0x5b00, 0xd7), bound=4000000, watch=probe)
        summaries.append(dict(case=label, cuts=dict(row_counts), **result))
    assert stack_min > 0x7a, ('IRQ/NMI stack reached native SMC code', stack_min)
    return dict(passed=True, cases=len(cases), cuts=dict(checked),
                distinct_foreground_instruction_heads=len(heads), minimum_SP=stack_min,
                rows=summaries, no_native_callback_intercepts=True,
                scope='Each evaluated changed helper cut executes the complete actual IRQ or lag-NMI return, compared with the parent ROM at the identical interrupted state. AXYP/SP/PC, live stack, native SMC, banks, all persistent memory and ordered hardware writes match except the sole Mode8 Clock increment. Actual A14/A99 foreground callbacks execute between the sampled helper cuts. Main owns NmiDisableFF; no normal-NMI partial-packet publication or physical raster schedule is claimed.')


def qualify(raw):
    before_source = J.H(Path(J.__file__).read_bytes())
    records, info = J.plan(raw, promoted_aliases=(1,))
    boundaries = interrupt_boundaries(raw)
    gate = gate_returns(raw)
    interrupts = changed_cuts(raw)
    gate_irq = gate_irq_cuts(raw)
    lifecycle = header_lifecycle(raw)
    browser = header_browser(raw, range(75), audio_ticks=3)
    cold = cold_gaps(raw)
    e_bank = e_bank_lifetime(raw)
    legacy = legacy_pointer_counterexample(raw)
    assert not legacy['passed'], 'Rejected pointer placement must remain demonstrably unsafe'
    assert J.H(Path(J.__file__).read_bytes()) == before_source, 'Component changed during qualification'
    all_checks = (gate, interrupts, gate_irq, lifecycle, browser, cold, e_bank)
    return dict(passed=all(row['passed'] for row in all_checks), source_only=True,
                Mesen=False, installed=False, files_written=0,
                parent_SHA256=J.H(raw), candidate_SHA256=info['candidate_SHA256'],
                component_source_SHA256=before_source,
                source_SHA256=J.H(Path(__file__).read_bytes()),
                boundaries=boundaries, gate=gate, changed_cuts=interrupts,
                gate_nested_IRQ=gate_irq, header_lifecycle=lifecycle,
                original75_browser_audio_exclusion=browser,
                public16_cold_clock_gaps=cold, E_bank_lifetime=e_bank,
                rejected_old_pointer_placement=legacy,
                temporal_grant=dict(half_open=[0x7383, 0x738b], HpValid=0,
                    root_conditional_grant='Root accepted menu8-only reuse after actual75 portrait/audio exclusion, stale native actor lifecycle, and unchanged pointer/phase buffers. No new RAM allocation.',
                    return_invariant='Every Hook return calls unconditional FooterDone, which resets Delta/HpSupport0 before native stale-actor release can interpretD8.',
                    resumption='Enter clears the loan; original Configure overwrites all91 owner bytes before gameplay resumes, with the explicitly proved Support0 release read.'),
                limits='Finite pure-CPU/peripheral source qualification. Original75 reader exclusion includes225 actual audio NMIs; it does not promote aliases, qualify Madeline identity/artwork, prove physical raster cadence, listen to music, or replace root native integration and delivery.')


if __name__ == '__main__':
    import json
    raw = Path.home().joinpath('Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    print(json.dumps(qualify(raw), separators=(',', ':')))
