"""Finite cycle-driven reader and native interrupt controls, stdout only.

Run through run_bounded_build_v1.py.  This is a CPU/peripheral model, not a
Mesen, raster, audible playback, foreground-publication or delivery proof.
Only a stopped initialized Mode8 tuple (zero scroll/font7) is admitted.
"""
from collections import Counter, deque
from pathlib import Path
import json
import component_deferred_music_boot_1226 as C
import qualify_jukebox_interrupts_1226 as Native


class Bus(Native.Bus):
    def __init__(self, image, *, phase=0):
        super().__init__(image)
        # Keep one aggregate and bounded diagnostic tails, never a frame forest.
        self.IO, self.writes, self.reads, self.ctrl = (deque(maxlen=64) for _ in range(4))
        self.phase, self.physical = phase, True
        self.counts = Counter()
        self.bad_access = []
        self.pending = False
        self.nmi_line = False
        self.autovectors = []
        self.masked_irq_heads = set()
        self.unmasked_irq_heads = set()
        self.native_irq = []
        self.minimum_SP = 255
        self[0x7307], self[0x771], self[0x139] = 8, 0, 255
        self[0x73cc], self[0x73d0], self[0x6002] = 0, 0, 0
        self[0x4ae], self[0x4af], self[0x2fb] = 0, 0, 0
        self[0x742], self[0x743] = 0, 0
        self.chr[8:12] = (4, 5, 6, 7)
        self.chr[:8] = (700, 701, 702, 703, 19, 113, 60, 55)
        self.last, self.upper = 8, 0
        self.maps[:] = (0xfe, 0xbe, 0xe1, 0xff)
        self[0x145], self[0x7da1] = 0xbe, 0xe1
        self.clear()

    def timing(self):
        return divmod(self.phase + (self.clock + 3) * 3, Native.FRAME)

    def flag(self):
        frame, dot = self.timing()
        return Native.VSTART <= dot < Native.VEND and self.status_clear != frame

    def edge(self):
        line = bool(self.ppuctrl & 128 and self.flag())
        if line and not self.nmi_line:
            self.pending = True
        self.nmi_line = line

    def check_access(self, address, kind):
        self.counts[kind] += 1
        frame, dot = self.timing()
        # Rendering is enabled throughout the admitted Mode8 path.  PPUDATA
        # and address/scroll writes must finish within physical vblank.
        if self.ppumask & 24 and not Native.VSTART <= dot < Native.VEND:
            self.counts['outside_vblank_' + kind] += 1
            if len(self.bad_access) < 4:
                self.bad_access.append((self.point, address, frame, dot, kind))

    def __getitem__(self, at):
        if at == 0x2002:
            self.toggle = 0
            frame, _ = self.timing()
            value = 128 if self.flag() else 0
            if value:
                self.status_clear = frame
            self.nmi_line = False
            self.counts['status_reads'] += 1
            return value
        if at == 0x2007:
            self.check_access(at, 'data_reads')
        return super().__getitem__(at)

    def __setitem__(self, at, value):
        if hasattr(self, 'counts') and at in (0x2005, 0x2006, 0x2007):
            self.check_access(at, 'ppu_writes')
        super().__setitem__(at, value)
        if hasattr(self, 'counts') and at == 0x2000:
            self.edge()
        if hasattr(self, 'counts') and at == 0x2001:
            assert value & 24, ('Unexpected forced blank', self.point, value)
        if hasattr(self, 'counts') and 0x5120 <= at <= 0x5127:
            self.counts['sprite_CHR_writes'] += 1


class CPU(Native.CPU):
    def step(self):
        m = self.memory
        m.clock = self.processorCycles
        m.edge()
        if self.pc == 0xd900 and m.maps[2] == 4:
            m.counts['D900_entries'] += 1
        # Refuse an unready owner rather than executing poison as music code.
        if self.pc in (0xc43d, 0xac8f) and m.maps[(self.pc - 0x8000) // 8192] == 4:
            bit = 1 if self.pc == 0xc43d else 2
            m.counts['Sunny_host_entries' if bit == 1 else 'Zelda_host_entries'] += 1
            assert m.ram[4][0x1ff3] & bit, ('Unguarded unready owner', hex(self.pc))
        return super().step()


def machine(m, pc, *, request=0, status=0x71):
    c = CPU(memory=m, pc=pc)
    c.a, c.x, c.y, c.p, c.sp = 0x85, request, 0x67, status, 0xd7
    c.stPushWord(0x5aff)
    return c


def _vector(c, kind):
    m = c.memory
    before = Native.regs(c)
    maps, low = tuple(m.maps), m.low
    live = bytes(m[a] for a in range(0x101 + c.sp, 0x200))
    smc = bytes(m[0x15a:0x17b])
    scratch = bytes(m[:8])
    header = bytes(m.ram[4][0x1ff0:0x1ff4])
    c.nmi() if kind == 'NMI' else c.irq()
    minimum, nested = c.sp, 0
    seen = set()
    for steps in range(300000):
        if (c.pc, c.sp) == (before[-1], before[-2]):
            break
        # The actual lag-NMI's CLI admits the native IRQ.  Do not manufacture
        # another NMI inside its NMI-disabled interval.
        key = tuple(m.maps), c.pc
        if kind == 'NMI' and not c.p & c.INTERRUPT and key not in seen:
            seen.add(key)
            child, result = irq_fork(c)
            assert tuple(child.maps) == tuple(m.maps) and child.low == m.low
            minimum = min(minimum, result['minimum_SP'])
            nested += 1
        c.step()
        minimum = min(minimum, c.sp)
    else:
        raise AssertionError(('Native interrupt bound', kind, hex(c.pc), c.sp))
    after = Native.regs(c)
    real_before = before[:3] + (before[3] & 0xcf,) + before[4:]
    real_after = after[:3] + (after[3] & 0xcf,) + after[4:]
    # py65 represents the nonphysical B/U bits in P; its RTI sets both.  Every
    # real flag is compared, including all early NMI cuts before its PHP/PLP.
    assert real_after == real_before, (kind, 'AXYP/SP/PC', before, after)
    assert tuple(m.maps) == maps and m.low == low, (kind, 'mapper restoration')
    assert bytes(m[a] for a in range(0x101 + c.sp, 0x200)) == live
    assert bytes(m[0x15a:0x17b]) == smc
    assert bytes(m[:8]) == scratch, (kind, 'Borrowed ZP00..07')
    assert bytes(m.ram[4][0x1ff0:0x1ff4]) == header, (kind, 'Owner header')
    assert minimum > 0x7a, ('Native SMC arena reached by stack', minimum)
    return dict(kind=kind, steps=steps, minimum_SP=minimum,
                native_nested_IRQ_cuts=nested,
                returned_AXYP_SP_PC_maps_live_stack_SMC_ZP00_07_header=True)


def irq_fork(seed):
    m = seed.memory.fork()
    c = CPU(memory=m, pc=seed.pc)
    c.a, c.x, c.y, c.p, c.sp = seed.a, seed.x, seed.y, seed.p, seed.sp
    c.processorCycles = seed.processorCycles
    result = _vector(c, 'IRQ')
    return m, result


def run_call(image, symbols, request, *, banks=None, cookie=None,
             force_restore_edge=False, phase=0, status=0x71, probe_IRQ=True):
    m = Bus(image, phase=phase)
    if banks is not None:
        m.ram = list(map(bytearray, banks))
    m.ram[4][0x1ff0:0x1ff4] = cookie or bytes((0x5a,) * 4)
    if request:
        m[0x6002], m[0x73c9] = (23, 42) if request == 1 else (4, 47)
        m[0x73f8] = int(request == 2)
    m[0], m[1] = 0x37, 0x49
    c = machine(m, symbols['PrefixAction'], request=request, status=status)
    active, edges, minimum, forced = None, [], c.sp, False
    prefix_heads, irq_heads = set(), set()
    for steps in range(10000000):
        if (c.pc, c.sp) == (0x5b00, 0xd7):
            break
        m.clock = c.processorCycles
        if (force_restore_edge and not forced and m.maps[1] == 0xbe
                and bytes(m[c.pc + i] for i in range(3)) == bytes.fromhex('8d0020')
                and c.a & 128 and not m.ppuctrl & 128):
            # Conditional pending-edge control.  State/registers are those of
            # the actual final restore; only PPU phase selects an active vblank.
            m.phase = (Native.VSTART + 40 - (c.processorCycles + 3) * 3) % Native.FRAME
            m.status_clear, m.nmi_line = -1, False
            forced = True
        m.edge()
        if m.pending:
            m.pending = False
            event = dict(point=[m.maps[(c.pc - 0x8000) // 8192] if c.pc >= 0x8000 else -1, c.pc],
                         header=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
                         cycle=c.processorCycles, conditional_restore_phase=forced)
            event.update(_vector(c, 'NMI'))
            minimum = min(minimum, event['minimum_SP'])
            edges.append(event)
            continue
        tag = m.maps[(c.pc - 0x8000) // 8192] if c.pc >= 0x8000 else -1
        # All repeated loop iterations remain executed, while one IRQ attempt
        # per reached source instruction head is enough to bind I-mask behavior.
        if tag == 0xbe and C.START <= c.pc < C.STOP or tag == 4 and 0xd800 <= c.pc < 0xdc00:
            key = tag, c.pc
            prefix_heads.add(key)
            if probe_IRQ and key not in irq_heads:
                irq_heads.add(key)
                if c.p & c.INTERRUPT:
                    before = Native.regs(c)
                    c.irq()
                    assert Native.regs(c) == before
                    m.masked_irq_heads.add(key)
                else:
                    child, result = irq_fork(c)
                    assert tuple(child.maps) == tuple(m.maps) and child.low == m.low
                    m.unmasked_irq_heads.add(key)
                    minimum = min(minimum, result['minimum_SP'])
        c.step()
        minimum = min(minimum, c.sp)
    else:
        raise AssertionError(('PrefixAction bound', request, hex(c.pc), c.sp))
    assert (c.a, c.y, c.sp) == (0, 0x67, 0xd7)
    assert c.p & 0xcf == (status & 0x4d) | 2, ('Public C/I/D/V or LDA0 N/Z', status, c.p)
    assert tuple(m.maps) == (0xfe, 0xbe, 0xe1, 0xff) and m.low == 0
    assert tuple(m.chr) == (700, 701, 702, 703, 19, 113, 60, 55, 4, 5, 6, 7)
    assert not m.counts['sprite_CHR_writes']
    assert (m[0], m[1], m[0x742], m[0x743], m.ppuctrl, m.ppumask) == (0x37, 0x49, 0, 0, 0xa8, 0x1e)
    assert not m.bad_access, ('Outside-vblank access', m.bad_access)
    assert minimum > 0x7a
    assert not force_restore_edge or forced and edges
    return tuple(map(bytes, m.ram)), dict(request=request, steps=steps,
        initial_PPU_dot=phase,
        cycles=c.processorCycles, minimum_SP=minimum,
        header=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
        counters=dict(m.counts), instruction_heads=len(prefix_heads),
        masked_IRQ_heads=len(m.masked_irq_heads), unmasked_native_IRQ_heads=len(m.unmasked_irq_heads),
        actual_NMI_returns=edges, conditional_restore_edge_exercised=forced)


def reader_phases(image):
    rows = []
    for phase in (0, 240 * 341, Native.VSTART - 20, Native.VSTART + 20,
                  Native.VEND - 20, Native.FRAME - 20):
        m = Bus(image, phase=phase)
        m.maps[2], m[0x7da1] = 4, 4
        m.ppuctrl = 0x28
        m.ram[4][0x1800:0x1c00] = image[C.PREFIX[0]:C.PREFIX[1]]
        for at, value in ((0, 0), (1, 128), (2, 248),
                          (0xda2a, 231), (0xda2b, 2), (0xda26, 128), (0xda27, 0)):
            m[at] = value
        c = machine(m, 0xd9e1)
        result = Native.until(c, (0x5b00, 0xd7), bound=60000)
        assert c.a == image[C.PREFIX[0]] and (c.x, c.y) == (0, 0x67)
        assert bytes(m.ram[4][0x1f68:0x1fe8]) == image[C.PREFIX[0]:C.PREFIX[0] + 128]
        assert m.counts['data_reads'] == 129 and not m.bad_access
        assert m.chr[11] == 7 and m.upper == 0 and m.ppuctrl == 0x28
        assert tuple(m.chr[:8]) == (700, 701, 702, 703, 19, 113, 60, 55)
        assert not m.counts['sprite_CHR_writes']
        rows.append(dict(initial_PPU_dot=phase, counters=dict(m.counts), **result))
    return rows


def warm_statuses(image, symbols, banks):
    cases = 0
    for request in range(3):
        for status in range(256):
            _, row = run_call(image, symbols, request, banks=banks,
                cookie=bytes.fromhex('53590b83'), status=status, probe_IRQ=False)
            assert row['header'] == '53590b83' and not row['actual_NMI_returns']
            assert not row['counters'].get('data_reads', 0)
            assert not row['counters'].get('D900_entries', 0)
            cases += 1
    return dict(cases=cases, requests=[0, 1, 2], all256_input_P=True,
                returned_A0_Y_SP_CIDV=True, output_N0_Z1=True,
                PPU_reads=0, owner_producer_entries=0)


def qualify(*, image=None):
    paths = (Path(C.__file__), Path(__file__), Path(Native.__file__),
             Path(C.__file__).with_name('component_music_owner_groups_1226.py'),
             Path(C.__file__).with_name('verify_native_relocation.py'))
    sources = {str(p.name): C.H(p.read_bytes()) for p in paths}
    installed = (Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    parent = C.source_parent(installed)
    proposal = C.plan(parent)
    if image is None:
        out = bytearray(installed)
        for row in proposal['records']:
            at, before, after = row['offset'], row['before'], row['after']
            assert out[at:at + len(before)] == before
            out[at:at + len(after)] = after
        image = bytes(out)
    for row in proposal['records']:
        assert image[row['offset']:row['offset'] + len(row['after'])] == row['after']
    boundaries = Native.interrupt_boundaries(image)
    symbols = proposal['object']['symbols']
    phases = reader_phases(image)
    prefix, reset = run_call(image, symbols, 0)
    zelda, zfirst = run_call(image, symbols, 2, banks=prefix, cookie=C.PREFIX_READY)
    sunny, sun = run_call(image, symbols, 1, banks=zelda, cookie=bytes.fromhex('00590b82'),
        force_restore_edge=True, phase=Native.VSTART + 100)
    both, zsecond = run_call(image, symbols, 2, banks=sunny, cookie=bytes.fromhex('53590b81'), force_restore_edge=True)
    warm = warm_statuses(image, symbols, both)
    assert [row['header'] for row in (reset, zfirst, sun, zsecond)] == ['00590b80', '00590b82', '53590b81', '53590b83']
    assert all(C.H(p.read_bytes()) == sources[p.name] for p in paths), 'Source changed during qualification'
    return dict(passed=True, source_only=True, Mesen=False, installed=False, files_written=0,
        tested_candidate_SHA256=C.H(image), installed_parent_SHA256=C.H(installed),
        E27_source_parent_SHA256=C.H(parent), sources=sources,
        actual_native_interrupt_boundaries=boundaries,
        reader_phase_controls=phases, PrefixAction=[reset, zfirst, sun, zsecond],
        private_warm_status_contract=warm,
        scope='Real placed A62/CHR743/CachedRead/decoder/group and installed NMI/IRQ/mapper/SMC instructions; cycle-driven buffered CHR/vblank model with six reader entry phases, actual stopped Mode8 NMI and nested IRQ returns, masked foreground IRQ attempts, and conditional pending-NMI edges at actual final PPUCTRL restore. Native publication/first-consumer/UI/audio/campaign behavior is outside this direct private API fixture.',
        limits='Constant89342-dot NTSC frame model and instruction-level +3-cycle bus approximation; no DMA/DMC stalls, odd-frame skip, NMI suppression race, complete PPUv/t rendering model or physical console claim. Complete full-foreground caller, ordinary blank-screen reset and fault/retry controls are separate. Only normal initialized Mode8 zero-scroll/font7 stopped tuples are admitted.')


if __name__ == '__main__':
    print(json.dumps(qualify(), separators=(',', ':')), flush=True)
