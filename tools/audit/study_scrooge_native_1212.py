"""Private DuckTales source profiling; one numeric aggregate, no game payload.

Executes only authenticated retained cartridge code in an in-memory 6502 arena.
No ROM, emulator, network, asset, Downloads or Git writer is present.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import traceback

from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('C:/NES/DuckTales (USA).nes')
EXPECTED = '23f395b26644e9fce38b02973f16d8de2a69c358fd7934ec63404acafa1cfeb3'
OUT = ROOT / 'build/scrooge-native-music-1212/receipt.json'
H = lambda value: sha256(value).hexdigest()
SIZE = dict(imp=1, acc=1, imm=2, zpg=2, zpx=2, zpy=2, inx=2, iny=2,
            rel=2, abs=3, abx=3, aby=3, ind=3)
READS = {'LDA', 'LDX', 'LDY', 'ADC', 'SBC', 'AND', 'ORA', 'EOR',
         'BIT', 'CMP', 'CPX', 'CPY'}


def ranges(values):
    result = []
    for at in sorted(values):
        if result and result[-1][1] == at:
            result[-1][1] += 1
        else:
            result.append([at, at + 1])
    return result


class Bus(list):
    def __init__(self, raw):
        super().__init__([0] * 65536)
        list.__setitem__(self, slice(0x8000, 0xc000), raw[16 + 3 * 16384:16 + 4 * 16384])
        list.__setitem__(self, slice(0xc000, 0x10000), raw[16 + 7 * 16384:])
        self.apu = bytearray(24)
        self.events = []
        self.ram_reads, self.ram_writes, self.rom_reads = set(), set(), set()
        self.bad_writes, self.io_reads = [], []
        self.direct, self.indirect, self.dispatches = {}, {}, {}
        self.fetch = None
        self.meta = None
        self.current_pc = None
        self.sample_ranges = set()

    def peek(self, at):
        return list.__getitem__(self, at)

    def __getitem__(self, at):
        if not isinstance(at, int):
            return list.__getitem__(self, at)
        if at < 0x2000:
            at &= 0x7ff
            self.ram_reads.add(at)
        elif 0x8000 <= at < 0x10000:
            if self.fetch and not self.fetch[0] <= at < self.fetch[1]:
                self.rom_reads.add(at)
                name, mode, value = self.meta
                if name in READS:
                    group = self.indirect if mode in ('inx', 'iny') else self.direct
                    group.setdefault((self.current_pc, value, mode), set()).add(at)
        else:
            self.io_reads.append(at)
        return list.__getitem__(self, at)

    def __setitem__(self, at, value):
        assert isinstance(at, int)
        value &= 255
        if at < 0x2000:
            at &= 0x7ff
            self.ram_writes.add(at)
            list.__setitem__(self, at, value)
        elif 0x4000 <= at <= 0x4017:
            self.events.append((at, value))
            self.apu[at - 0x4000] = value
            if at == 0x4015 and value & 16:
                start = 0xc000 + self.apu[18] * 64
                self.sample_ranges.update((start + i) & 65535
                                          for i in range(self.apu[19] * 16 + 1))
        else:
            self.bad_writes.append((at, value))


def state(memory):
    return bytes(list.__getitem__(memory, slice(0, 0x100))) + bytes(
        list.__getitem__(memory, slice(0x200, 0x800))) + bytes(memory.apu)


def frame_hash(events):
    return sha256(bytes(value for at, value in events for value in (at & 255, value))).digest()


def invoke(cpu, entry, request=0, profile=None, regs=(0, 0), flags=0x24):
    m = cpu.memory
    cpu.pc, cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = entry, request, *regs, flags, 0xfd
    list.__setitem__(m, 0x1fe, 0xff)
    list.__setitem__(m, 0x1ff, 0x7e)
    m.events = []
    before = cpu.processorCycles
    minimum_sp = cpu.sp
    cache = profile['code'] if profile is not None else {}
    for _ in range(30000):
        pc = cpu.pc
        if pc == 0x7f00:
            break
        assert 0x8000 <= pc < 0x896b, ('Unexpected source PC', hex(pc))
        row = cache.get(pc)
        if row is None:
            name, mode = MPU.disassemble[m.peek(pc)]
            assert name not in ('BRK', '???'), (hex(pc), name)
            n = SIZE[mode]
            value = m.peek(pc + 1) if n == 2 else m.peek(pc + 1) | m.peek(pc + 2) << 8 if n == 3 else None
            row = (name, mode, value, n)
            cache[pc] = row
        name, mode, value, n = row
        m.fetch, m.meta, m.current_pc = (pc, pc + n), (name, mode, value), pc
        if name == 'JMP' and mode == 'ind':
            target = m.peek(value) | m.peek((value & 0xff00) | ((value + 1) & 255)) << 8
            m.dispatches.setdefault(pc, set()).add(target)
        cpu.step()
        minimum_sp = min(minimum_sp, cpu.sp)
    else:
        raise AssertionError(('Bounded source call', hex(entry), hex(cpu.pc)))
    m.fetch = None
    assert cpu.sp == 255 and not m.bad_writes and not m.io_reads, (m.bad_writes[:2], m.io_reads[:2])
    if profile is not None:
        profile['minimum_sp'] = min(profile['minimum_sp'], minimum_sp)
        profile['calls'] += 1
    return tuple(m.events), cpu.processorCycles - before


def fundamental(values):
    table = [0] * len(values)
    for i in range(1, len(values)):
        j = table[i - 1]
        while j and values[i] != values[j]:
            j = table[j - 1]
        if values[i] == values[j]:
            j += 1
        table[i] = j
    n = len(values) - table[-1]
    return n if len(values) % n == 0 else len(values)


def profile_track(raw, request, shared):
    m = Bus(raw)
    cpu = NesMPU(memory=m)
    invoke(cpu, 0x8003, request, shared)
    seen, frames, costs, pitch = {}, [], [], []
    for frame in range(32769):
        key = state(m)
        if key in seen:
            first = seen[key]
            break
        seen[key] = frame
        writes, cost = invoke(cpu, 0x8000, profile=shared)
        frames.append(frame_hash(writes))
        costs.append(cost)
        pitch.append(tuple((at, value) for at, value in writes
                           if at < 0x400c and at & 3 in (2, 3)))
    else:
        raise AssertionError(('No complete source state closure', request))
    del seen
    loop = frames[first:]
    assert loop
    for expected in loop:
        writes, _ = invoke(cpu, 0x8000, profile=shared)
        assert frame_hash(writes) == expected
    assert state(m) == key
    period = fundamental(loop)
    loop_pitch = pitch[first:]
    row = dict(request=request, first=first, full_state_period=len(loop),
               APU_period=period, play_calls=len(frames) + len(loop),
               mean_cycles=sum(costs) / len(costs), peak_cycles=max(costs),
               verified_second_period=True, full_nonstack_RAM_and_APU_repeat=True,
               loop_pitch_writes=sum(map(len, loop_pitch)),
               loop_pitch_patterns=len(set(loop_pitch)),
               loop_SHA256=H(b''.join(loop[:period])),
               RAM_read_ranges=ranges(m.ram_reads - set(range(0x100, 0x200))),
               RAM_write_ranges=ranges(m.ram_writes - set(range(0x100, 0x200))),
               data_ranges=ranges(m.rom_reads), data_bytes=len(m.rom_reads),
               DMC_bytes=len(m.sample_ranges),
               indirect_dispatch_targets={str(pc): sorted(targets) for pc, targets in m.dispatches.items()})
    row['sustained'] = period >= 128 and row['loop_pitch_writes'] > 80 and row['loop_pitch_patterns'] > 5
    return row, m


def combine(profile, memories):
    code = profile['code']
    occupied = {at for pc, row in code.items() for at in range(pc, pc + row[3])}
    assert len(occupied) == sum(row[3] for row in code.values())
    data = set().union(*(m.rom_reads for m in memories))
    direct, indirect = {}, {}
    for m in memories:
        for source, target in ((m.direct, direct), (m.indirect, indirect)):
            for key, values in source.items():
                target.setdefault(key, set()).update(values)
    return dict(instructions=len(code), executable_bytes=len(occupied),
                executable_ranges=ranges(occupied), data_bytes=len(data - occupied),
                code_data_overlap_bytes=len(data & occupied),
                code_and_data_union_bytes=len(data | occupied),
                data_ranges=ranges(data - occupied),
                minimum_source_sp=profile['minimum_sp'],
                RAM_bytes=len(set().union(*(m.ram_reads | m.ram_writes for m in memories)) - set(range(0x100, 0x200))),
                RAM_ranges=ranges(set().union(*(m.ram_reads | m.ram_writes for m in memories)) - set(range(0x100, 0x200))),
                APU_registers=sorted(set(at for m in memories for at, value in m.events)),
                DMC_bytes=len(set().union(*(m.sample_ranges for m in memories))),
                direct_read_sites=len(direct), indirect_read_sites=len(indirect),
                indirect_read_pointers=sorted({key[1] for key in indirect}),
                direct_read_ranges=ranges(set().union(*direct.values()) if direct else set()),
                indirect_read_ranges=ranges(set().union(*indirect.values()) if indirect else set()))


def run():
    raw = SOURCE.read_bytes()
    assert len(raw) == 131088 and H(raw) == EXPECTED
    assert raw[4] == 8 and ((raw[6] >> 4) | (raw[7] & 0xf0)) == 2
    shared = dict(code={}, minimum_sp=255, calls=0)
    tracks, memories = [], []
    first_five = None
    for request in range(12):
        row, m = profile_track(raw, request, shared)
        tracks.append(row)
        memories.append(m)
        print('SCROOGE_TRACK ' + json.dumps({key: row[key] for key in
              ('request', 'first', 'full_state_period', 'APU_period', 'mean_cycles', 'sustained')}, separators=(',', ':')), flush=True)
        if request == 4:
            first_five = combine(shared, memories)
    combined = combine(shared, memories)
    sustained = [row for row in tracks if row['sustained']]
    assert len(sustained) >= 5 and len({row['loop_SHA256'] for row in sustained}) == len(sustained)
    result = dict(passed=True, source_only=True, ROM_files=0, Mesen=False, Git=False,
                  source_SHA256=EXPECTED, source_bytes=len(raw),
                  bindings={str(Path(__file__).relative_to(ROOT)): H(Path(__file__).read_bytes())},
                  tracks=tracks, sustained_tracks=len(sustained),
                  first_five=first_five, all_twelve=combined,
                  source_calls=shared['calls'],
                  numeric_only=True, source_payload_retained=False,
                  qualification_pending=['Static CFG completeness', 'Relocation and adapter',
                                         'SFX/pause/restore', 'Host IRQ/lifecycle', 'Native playback'])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('SCROOGE_DONE ' + json.dumps(dict(tracks=len(tracks), sustained=len(sustained),
          first_five_union_bytes=first_five['code_and_data_union_bytes'],
          all_twelve_union_bytes=combined['code_and_data_union_bytes'],
          receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    try:
        run()
    except Exception:
        traceback.print_exc()
        raise
