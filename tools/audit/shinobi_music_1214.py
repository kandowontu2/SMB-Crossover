"""Original Tengen Shinobi audio census; no emulator or ROM outputs."""
from pathlib import Path
from hashlib import sha256
import json
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('C:/NES/Shinobi (USA) (Unl).nes')
SOURCE_SHA = '24e1e425b84776ab2116b4dd1a85545f78e9a507caa8367a490cc77adab46874'
OUT = ROOT / 'build/shinobi-music-1214/proof.json'
SIZE = dict(imp=1, acc=1, imm=2, zpg=2, zpx=2, zpy=2, inx=2,
            iny=2, rel=2, abs=3, abx=3, aby=3, ind=3)
STATE = tuple(range(0xd3, 0xe2)) + tuple(range(0x753, 0x7e5))


def ranges(values):
    result = []
    for address in sorted(values):
        if result and result[-1][1] == address:
            result[-1][1] += 1
        else:
            result.append([address, address + 1])
    return result


def original():
    raw = SOURCE.read_bytes()
    assert sha256(raw).hexdigest() == SOURCE_SHA
    return raw[16 + 12 * 8192:16 + 14 * 8192]


class Bus(list):
    def __init__(self, prg=None):
        super().__init__([0] * 65536)
        list.__setitem__(self, slice(0x8000, 0xc000), original() if prg is None else prg)
        self.events = []
        self.reads = set()
        self.writes = set()
        self.heads = set()

    def __getitem__(self, address):
        if isinstance(address, int) and address >= 0x8000:
            self.reads.add(address)
        return list.__getitem__(self, address)

    def __setitem__(self, address, value):
        assert isinstance(address, int) and address < 0x8000, ('Store domain', hex(address), value)
        self.writes.add(address)
        if 0x4000 <= address <= 0x4017:
            self.events.append((address, value))
        list.__setitem__(self, address, value)


def call(cpu, pc, value=0):
    cpu.a = value
    cpu.pc = pc
    cpu.sp = 0xfd
    cpu.stPushWord(0x7eff)
    start = cpu.processorCycles
    memory = cpu.memory
    memory.events.clear()
    for _ in range(20000):
        if cpu.pc == 0x7f00:
            break
        assert 0x9eac <= cpu.pc < 0xa2ca, ('Audio PC', hex(cpu.pc))
        assert memory[cpu.pc] != 0, ('BRK', hex(cpu.pc))
        memory.heads.add(cpu.pc)
        cpu.step()
    else:
        raise AssertionError(('Call bound', hex(cpu.pc)))
    assert cpu.sp == 0xfd
    return cpu.processorCycles - start


def probe(cue, frames=32768):
    memory = Bus()
    cpu = MPU(memory=memory)
    call(cpu, 0x9eb2)
    call(cpu, 0x9eac, cue)
    seen = {}
    digest = sha256()
    writes = 0
    peak = 0
    low = 100000
    pitches = set()
    status = 'frame bound'
    repeat = None
    ended = None
    for frame in range(frames):
        cost = call(cpu, 0x9eaf)
        peak = max(peak, cost)
        low = min(low, cost)
        writes += len(memory.events)
        for address, value in memory.events:
            digest.update(bytes((address & 255, value)))
        digest.update(b'\xff')
        pitches.add(tuple(list.__getitem__(memory, a) for a in (0x4002, 0x4006, 0x400a)))
        state = bytes(list.__getitem__(memory, a) for a in STATE)
        if not memory[0xd8] and not memory[0xd3]:
            status = 'ended'
            ended = frame + 1
            break
        if state in seen:
            status = 'repeated driver state'
            repeat = [seen[state], frame + 1 - seen[state]]
            break
        seen[state] = frame + 1
    codebytes = {address for pc in memory.heads
                 for address in range(pc, pc + SIZE[MPU.disassemble[memory[pc]][1]])}
    data = memory.reads - codebytes
    return dict(cue=cue, frames=frame + 1, status=status, repeat=repeat, ended_at=ended,
                native_cycles=[low, peak], ordered_APU_writes=writes,
                ordered_APU_SHA256=digest.hexdigest(), pitch_tuples=len(pitches),
                executed_code_bytes=len(codebytes), sampled_data_bytes=len(data)), memory, codebytes


def main():
    tracks = []
    allreads = set()
    allcode = set()
    allwrites = set()
    apu = set()
    for cue in range(1, 11):
        row, memory, code = probe(cue)
        tracks.append(row)
        allreads.update(memory.reads)
        allcode.update(code)
        allwrites.update(memory.writes)
        apu.update(a for a in memory.writes if 0x4000 <= a <= 0x4017)
        print(json.dumps(row), flush=True)
    result = dict(passed=True, source_ROM_SHA256=SOURCE_SHA,
                  source_recipe_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  scope='Original CPU-only initialized ten-music-cue census. No DMC DMA, IRQ, host, emulator, integration or delivery claim.',
                  source_banks=[12, 13], source_window=[0x8000, 0xc000],
                  entries=dict(init=0x9eb2, queue=0x9eac, tick=0x9eaf),
                  music_cues=list(range(1, 11)), tracks=tracks,
                  executed_code_bytes=len(allcode), sampled_data_bytes=len(allreads - allcode),
                  sampled_ROM_ranges=ranges(allreads),
                  source_RAM_write_ranges=ranges(a for a in allwrites if a < 0x4000 and not 0x100 <= a < 0x200),
                  APU_registers=sorted(apu), uses_DMC=bool(apu.intersection(range(0x4010, 0x4014))),
                  native_integration_qualified=False)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
