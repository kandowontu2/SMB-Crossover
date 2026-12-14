"""Profile Shatterhand's original 16 KiB sound bank without emitting ROMs.

Run this artifact producer only through run_bounded_build_v1.py. The public
functions keep source bytes, coverage and sparse candidates in memory.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('C:/NES/Shatterhand (USA).nes')
SHA = 'fbdfaab40aedda270d7473be37566b59e68811d932740c105d84fa6b1a7f19e1'
OUT = ROOT / 'build/steve-music-1214/proof.json'
RECEIPT = ROOT / 'docs/qa/steve-music-1214.json'
ENTRY = 0x8001
STATE = (0x3d0, 0x538)
CHANNELS = tuple(range(0x3d0, 0x4e8, 40))
MUSIC = tuple(range(1, 15))
RAM_DELTA = 0x9100
PRIVATE_STATE = (STATE[0] + RAM_DELTA, STATE[1] + RAM_DELTA)
GATE_ENTRY = 0x9700
GAME_ZP = 0x9780
DRIVER_ZP = 0x97a0
# A=0 advances once. A=1..14 selects a cue and advances once; 15 stops
# music and 16 stops everything. All 31 bytes of foreground ZP are restored.
GATE = bytes.fromhex('''
 a8 a2 1e b5 e0 9d 80 97 ca 10 f8
 a2 1e bd a0 97 95 e0 ca 10 f8
 98 f0 02 85 f0 20 01 80
 a2 1e b5 e0 9d a0 97 ca 10 f8
 a2 1e bd 80 97 95 e0 ca 10 f8 60
''')
H = lambda value: sha256(value).hexdigest()


def original():
    raw = SOURCE.read_bytes()
    assert len(raw) == 262160 and H(raw) == SHA, 'Unexpected supplied ROM revision'
    return raw


def body(raw=None):
    raw = original() if raw is None else raw
    assert H(raw) == SHA
    return raw[16:16 + 16384]


def pointer(song, bank=None):
    assert song in MUSIC
    bank = body() if bank is None else bank
    at = 0x1ed5 + 2 * (song - 1)
    return int.from_bytes(bank[at:at + 2], 'little')


class Bus(list):
    def __init__(self, bank):
        super().__init__([0] * 65536)
        list.__setitem__(self, slice(0x8000, 0xc000), bank)
        self.events = []
        self.reads = set()
        self.writes = set()
        self.heads = set()
        self.regions = (STATE,)
        self.executing = 0

    def __getitem__(self, address):
        if isinstance(address, int):
            self.reads.add(address)
        return list.__getitem__(self, address)

    def __setitem__(self, address, value):
        if isinstance(address, int):
            self.writes.add(address)
            assert (0xe0 <= address <= 0xfe or 0x100 <= address < 0x200
                    or any(a <= address < b for a, b in self.regions)
                    or 0x4000 <= address <= 0x4017), ('Unexpected source write', hex(address), hex(self.executing))
            if 0x4000 <= address <= 0x4017:
                self.events.append((address, value))
        return list.__setitem__(self, address, value)


class CPU(MPU):
    def step(self):
        self.memory.heads.add(self.pc)
        self.memory.executing = self.pc
        return super().step()


def call(cpu, pc=ENTRY):
    assert cpu.sp == 0xff
    cpu.pc = pc
    cpu.stPushWord(0x5fff)
    started = cpu.processorCycles
    cpu.memory.events = []
    while cpu.pc != 0x6000:
        assert 0x8000 <= cpu.pc < 0xc000, ('Source escaped bank', hex(cpu.pc))
        assert cpu.processorCycles - started <= 50000, ('Source call bound', hex(cpu.pc))
        cpu.step()
    assert cpu.sp == 0xff
    return cpu.processorCycles - started, tuple(cpu.memory.events)


def machine(bank=None):
    memory = Bus(body() if bank is None else bank)
    cpu = CPU(memory=memory)
    memory[0xf0] = 16
    call(cpu)
    memory.events = []
    return cpu


def profile(song, frames=16000, bank=None):
    assert song in MUSIC
    cpu = machine(bank)
    memory = cpu.memory
    memory[0xf0] = song
    seen = {}
    pitches = set()
    digest = sha256()
    peak = writes = 0
    dmc = set()
    repeated = None
    # FD counts source EF markers for gameplay; it is never read by the
    # sound bank. Excluding only that external output exposes music loops.
    for frame in range(frames):
        cycles, events = call(cpu)
        peak = max(peak, cycles)
        writes += len(events)
        dmc.update(events_ for events_ in events if 0x4010 <= events_[0] <= 0x4013)
        digest.update(bytes(q for a, v in events for q in (a & 255, v)) + b'\xff')
        pitches.update((a, v) for a, v in events if a in (0x4002, 0x4006, 0x400a))
        if not any(memory[a] for a in CHANNELS):
            status = 'ended'
            break
        key = bytes(memory[STATE[0]:STATE[1]] + memory[0xf0:0xfd] + memory[0xfe:0xff])
        if key in seen:
            first = seen[key]
            repeated = [first + 1, frame - first]
            status = 'repeated driver state'
            break
        seen[key] = frame
    else:
        status = 'limit'
    return dict(song=song, pointer=hex(pointer(song)), status=status,
                frames=frame + 1, repeat=repeated, peak_cycles=peak,
                apu_writes=writes, pitch_values=len(pitches),
                apu_write_hash=digest.hexdigest(), dmc_requests=sorted(dmc)), cpu


def sparse(bank, reads):
    return bytes(value if 0x8000 + i in reads else 0 for i, value in enumerate(bank))


def relocate(bank, heads, reads):
    """Leave code/score addresses literal; move only native audio RAM."""
    assert not any(PRIVATE_STATE[0] <= a < PRIVATE_STATE[1] or
                   GATE_ENTRY <= a < DRIVER_ZP + 31 for a in reads)
    image = bytearray(sparse(bank, reads))
    patches = []
    for pc in sorted(heads):
        offset = pc - 0x8000
        opcode = bank[offset]
        name, mode = MPU.disassemble[opcode]
        if mode in ('abs', 'abx', 'aby', 'ind'):
            value = int.from_bytes(bank[offset + 1:offset + 3], 'little')
            if STATE[0] <= value < STATE[1]:
                image[offset + 1:offset + 3] = (value + RAM_DELTA).to_bytes(2, 'little')
                patches.append([pc, value, value + RAM_DELTA])
        elif (name, mode) == ('LDA', 'imm') and bank[offset + 1] in (3, 4, 5):
            if bank[offset + 2] == 0x85 and bank[offset + 3] in (0xe1, 0xe3, 0xe5):
                image[offset + 1] += RAM_DELTA >> 8
                patches.append([pc, bank[offset + 1], image[offset + 1]])
    image[GATE_ENTRY - 0x8000:GATE_ENTRY - 0x8000 + len(GATE)] = GATE
    return bytes(image), patches


def runs(addresses):
    result = []
    for address in sorted(addresses):
        if result and result[-1][1] == address:
            result[-1][1] += 1
        else:
            result.append([address, address + 1])
    return result


def prepared(plan=None):
    """Reconstruct the qualified pair cheaply from its checked read ranges."""
    plan = json.loads(RECEIPT.read_bytes()) if plan is None else plan
    assert plan['passed'] and plan['source'] == SHA
    assert plan['source_recipe_SHA256'] == H(Path(__file__).read_bytes())
    bank = body()
    image = bytearray(16384)
    for left, right in plan['source_read_ranges']:
        assert 0x8000 <= left < right <= 0xc000
        image[left - 0x8000:right - 0x8000] = bank[left - 0x8000:right - 0x8000]
    for pc, old, new in plan['patches']:
        length = 1 if old < 256 else 2
        at = pc + 1 - 0x8000
        assert int.from_bytes(image[at:at + length], 'little') == old
        image[at:at + length] = new.to_bytes(length, 'little')
    image[GATE_ENTRY - 0x8000:GATE_ENTRY - 0x8000 + len(GATE)] = GATE
    banks = [bytes(image[:8192]), bytes(image[8192:])]
    assert list(map(H, banks)) == plan['hashes']
    return banks, plan


def gate_call(cpu, song=0):
    assert 0 <= song <= 16
    cpu.a = song
    return call(cpu, GATE_ENTRY)


def qualify(bank, rows):
    """Compare every full catalog cue against the source, without DMA."""
    result = {}
    for song, row in rows.items():
        source = machine()
        port = CPU(memory=Bus(bank))
        port.memory.regions = (PRIVATE_STATE, (GAME_ZP, DRIVER_ZP + 31))
        # Equivalent source reset, before the foreground scratch pattern.
        gate_call(port, 16)
        source.memory[0xf0] = song
        digest = sha256()
        peak = 0
        for frame in range(row['frames']):
            game = bytes((frame * 13 + i * 37 + song) & 255 for i in range(31))
            port.memory[0xe0:0xff] = game
            _, expected = call(source)
            cycles, actual = gate_call(port, song if not frame else 0)
            peak = max(peak, cycles)
            assert expected == actual, ('Ordered APU mismatch', song, frame, expected, actual)
            assert bytes(port.memory[0xe0:0xff]) == game, ('Foreground ZP', song, frame)
            assert source.memory[STATE[0]:STATE[1]] == port.memory[PRIVATE_STATE[0]:PRIVATE_STATE[1]], ('Private state', song, frame)
            assert source.memory[0xf0:0xff] == port.memory[DRIVER_ZP + 16:DRIVER_ZP + 31], ('Persistent ZP', song, frame)
            digest.update(bytes(q for a, v in actual for q in (a & 255, v)) + b'\xff')
        assert digest.hexdigest() == row['apu_write_hash']
        result[song] = dict(frames=row['frames'], hash=digest.hexdigest(), peak_cycles=peak)
        print('gate', song, row['frames'], peak, flush=True)
    return result


def transitions(bank):
    source = machine()
    port = CPU(memory=Bus(bank))
    port.memory.regions = (PRIVATE_STATE, (GAME_ZP, DRIVER_ZP + 31))
    gate_call(port, 16)
    digest = sha256()
    calls = peak = 0
    for left in MUSIC:
        for right in MUSIC:
            for song, frames in ((left, 19), (right, 37), (15, 1), (16, 1)):
                for frame in range(frames):
                    cue = song if not frame else 0
                    if cue:
                        source.memory[0xf0] = cue
                    game = bytes((calls * 19 + i * 29) & 255 for i in range(31))
                    port.memory[0xe0:0xff] = game
                    _, expected = call(source)
                    cycles, actual = gate_call(port, cue)
                    assert expected == actual, ('Transition APU', left, right, song, frame)
                    assert bytes(port.memory[0xe0:0xff]) == game
                    assert source.memory[STATE[0]:STATE[1]] == port.memory[PRIVATE_STATE[0]:PRIVATE_STATE[1]], ('Transition state', left, right, song, frame, [(hex(STATE[0] + i), a, b) for i, (a, b) in enumerate(zip(source.memory[STATE[0]:STATE[1]], port.memory[PRIVATE_STATE[0]:PRIVATE_STATE[1]])) if a != b][:12])
                    assert source.memory[0xf0:0xff] == port.memory[DRIVER_ZP + 16:DRIVER_ZP + 31]
                    digest.update(bytes(q for a, v in actual for q in (a & 255, v)) + b'\xff')
                    calls += 1
                    peak = max(peak, cycles)
        print('transitions', left, flush=True)
    return dict(pairs=len(MUSIC) ** 2, calls=calls, peak_cycles=peak,
                apu_write_hash=digest.hexdigest(), stop_controls=[15, 16])


def transition_coverage():
    cpu = machine()
    for left in MUSIC:
        for right in MUSIC:
            for song, frames in ((left, 19), (right, 37), (15, 1), (16, 1)):
                cpu.memory[0xf0] = song
                for frame in range(frames):
                    call(cpu)
    return cpu.memory


def package(cues=MUSIC, frames=16000, verify=True):
    """Return two in-memory WRAM banks and a compact proof; never writes files."""
    bank = body()
    rows, reads, heads, writes = {}, set(), set(), set()
    for control in (15, 16):
        cpu = machine()
        cpu.memory[0xf0] = control
        call(cpu)
        reads.update(cpu.memory.reads)
        heads.update(cpu.memory.heads)
        writes.update(cpu.memory.writes)
    for song in cues:
        row, cpu = profile(song, frames)
        assert row['status'] != 'limit', ('Incomplete cue', song)
        rows[song] = row
        reads.update(cpu.memory.reads)
        heads.update(cpu.memory.heads)
        writes.update(cpu.memory.writes)
    warm = transition_coverage()
    reads.update(warm.reads)
    heads.update(warm.heads)
    writes.update(warm.writes)
    image, patches = relocate(bank, heads, reads)
    checked = qualify(image, rows) if verify else None
    changed = transitions(image) if verify else None
    from component_fast_music_1214 import encode
    banks = [image[:8192], image[8192:]]
    info = dict(passed=verify, source=SHA, cues=rows, patches=patches,
                source_recipe_SHA256=H(Path(__file__).read_bytes()),
                source_read_ranges=runs(a for a in reads if a >= 0x8000),
                state=list(PRIVATE_STATE), gate=GATE_ENTRY,
                game_zp=GAME_ZP, driver_zp=DRIVER_ZP,
                compressed_sizes=[len(encode(b)) for b in banks],
                hashes=list(map(H, banks)), comparisons=checked,
                transitions=changed,
                source_code_heads=len(heads),
                source_rom_reads=sum(a >= 0x8000 for a in reads),
                external_reads=sorted(a for a in reads if 0x2000 <= a < 0x8000),
                source_zp_writes=sorted(a for a in writes if a < 0x100),
                scope='Sparse original code/score, private-state relocation, and foreground-ZP gate; exact ordered APU/source state through all catalog stop points. CPU only; no IRQ, mapper, host, or listening qualification.')
    return banks, info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames', type=int, default=16000)
    parser.add_argument('--songs', type=int, nargs='+', default=MUSIC)
    parser.add_argument('--package', action='store_true')
    parser.add_argument('--publish-receipt', action='store_true')
    args = parser.parse_args()
    if args.package:
        _, report = package(args.songs, args.frames)
        OUT.parent.mkdir(exist_ok=True, parents=True)
        OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        if args.publish_receipt:
            RECEIPT.write_bytes(OUT.read_bytes())
        print('compressed', report['compressed_sizes'], flush=True)
        return
    bank = body()
    rows = {}
    reads = set()
    writes = set()
    heads = set()
    for song in args.songs:
        row, cpu = profile(song, args.frames)
        rows[song] = row
        reads.update(cpu.memory.reads)
        writes.update(cpu.memory.writes)
        heads.update(cpu.memory.heads)
        print(song, row['status'], row['frames'], row['repeat'], row['peak_cycles'], flush=True)
    from component_fast_music_1214 import encode
    candidate = sparse(bank, reads)
    sizes = [len(encode(candidate[i:i + 8192])) for i in (0, 8192)]
    report = dict(source=SHA, passed=True, entry=ENTRY,
                  source_bank=[0, 1], state=list(STATE), zp=[0xe0, 0xff],
                  cues=rows, code_heads=len(heads), cpu_rom_bytes=sum(a >= 0x8000 for a in reads),
                  external_reads=sorted(a for a in reads if 0x2000 <= a < 0x8000),
                  ram_writes=sorted(a for a in writes if a < 0x100),
                  sparse_sha256=H(candidate), compressed_sizes=sizes,
                  scope='Original source sound-bank CPU execution. No DMA, IRQ, mapper, host, or listening qualification.')
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('compressed', sizes, 'total', sum(sizes), flush=True)


if __name__ == '__main__':
    main()
