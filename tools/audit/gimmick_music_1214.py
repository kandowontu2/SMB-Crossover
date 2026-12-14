"""Bounded original PAL Mr. Gimmick soundtrack/mapper/DMC census."""
from pathlib import Path
from hashlib import sha256
import json
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('C:/NES/Mr. Gimmick (Europe).nes')
SHA = '61be90519a54af61dd9969e46d21832eed06ee04b450d06074bc3bb118297afd'
OUT = ROOT / 'build/gimmick-music-1214/proof.json'
CUES = (*range(13), 26, 43, 44, 60, 61, 62, 63, 67, 110)
STATE = (*range(0x70, 0x85), *range(0x600, 0x800))
SIZE = dict(imp=1, acc=1, imm=2, zpg=2, zpx=2, zpy=2, inx=2,
            iny=2, rel=2, abs=3, abx=3, aby=3, ind=3)


def original():
    raw = SOURCE.read_bytes()
    assert sha256(raw).hexdigest() == SHA
    assert raw[7] & 12 == 8 and raw[12] & 3 == 1, 'Expected NES2 PAL timing'
    return raw[16:16+raw[4]*16384]


def ranges(addresses):
    result = []
    for address in sorted(addresses):
        if result and result[-1][1] == address:
            result[-1][1] += 1
        else:
            result.append([address, address+1])
    return result


class Bus(list):
    def __init__(self):
        super().__init__([0]*65536)
        self.prg = original()
        list.__setitem__(self, slice(0x8000, 0xa000), self.prg[7*8192:8*8192])
        list.__setitem__(self, slice(0xe000, 0x10000), self.prg[-8192:])
        self.mapper = 0
        self.banks = {10: 0, 11: 0}
        self.bank_events = []
        self.ay = 0
        self.events = []
        self.expansion = []
        self.reads = set()
        self.writes = set()
        self.heads = set()
        self.samples = set()
        self.sample_events = set()
        self.data_reads = set()
        self.data_by_pc = {}
        self.dispatches = set()
        self.executing = None

    def __getitem__(self, address):
        if isinstance(address, int) and address >= 0x8000:
            bank = 7 if address < 0xa000 else self.banks[10] if address < 0xc000 else self.banks[11] if address < 0xe000 else 31
            self.reads.add(bank*8192+(address & 8191))
            if self.executing is not None and not self.executing[0] <= address < self.executing[1]:
                self.data_reads.add(bank*8192+(address & 8191))
                self.data_by_pc.setdefault(self.executing[0], set()).add(bank*8192+(address & 8191))
        return list.__getitem__(self, address)

    def __setitem__(self, address, value):
        assert isinstance(address, int)
        self.writes.add(address)
        if address == 0x8000:
            self.mapper = value & 15
            return
        if address == 0xa000:
            assert self.mapper in (10, 11), ('Mapper command', self.mapper, value)
            self.bank_events.append((self.mapper, value & 31))
            self.banks[self.mapper] = value & 31
            start = 0xa000 if self.mapper == 10 else 0xc000
            list.__setitem__(self, slice(start, start+8192), self.prg[(value & 31)*8192:((value & 31)+1)*8192])
            return
        if address == 0xc000:
            self.ay = value & 15
            return
        if address == 0xe000:
            self.expansion.append((self.ay, value))
            return
        assert address < 0x8000, ('Store domain', hex(address), value)
        if 0x4000 <= address <= 0x4017:
            self.events.append((address, value))
            if address == 0x4015 and value & 16:
                start = 0xc000+list.__getitem__(self, 0x4012)*64
                count = list.__getitem__(self, 0x4013)*16+1
                self.sample_events.add((self.banks[11], start, count, list.__getitem__(self, 0x4010) & 15))
                for a in range(start, start+count):
                    a = a if a <= 0xffff else a-0x8000
                    bank = self.banks[11] if 0xc000 <= a < 0xe000 else 31 if a >= 0xe000 else 7
                    self.samples.add(bank*8192+(a & 8191))
        list.__setitem__(self, address, value)


def call(cpu, pc, cue=0):
    cpu.a = cue
    cpu.pc = pc
    cpu.sp = 0xfd
    cpu.stPushWord(0x7eff)
    start = cpu.processorCycles
    memory = cpu.memory
    memory.events.clear()
    memory.expansion.clear()
    memory.bank_events.clear()
    for _ in range(30000):
        if cpu.pc == 0x7f00:
            break
        assert 0x8000 <= cpu.pc < 0x8f8f and memory[cpu.pc], ('Source PC', hex(cpu.pc))
        memory.heads.add(cpu.pc)
        op, mode = MPU.disassemble[memory[cpu.pc]]
        if op == 'JMP' and mode == 'ind':
            memory.dispatches.add(cpu.WordAt(cpu.WordAt(cpu.pc+1)))
        memory.executing = (cpu.pc, cpu.pc+SIZE[mode])
        cpu.step()
        memory.executing = None
    else:
        raise AssertionError(('Call bound', hex(cpu.pc)))
    assert cpu.sp == 0xfd
    return cpu.processorCycles-start


def probe(cue, limit=32768):
    memory = Bus()
    cpu = NesMPU(memory=memory)
    call(cpu, 0x8000)
    memory.samples.clear()
    memory.sample_events.clear()
    call(cpu, 0x8006, cue)
    seen = {}
    digest = sha256()
    stores = 0
    expansion = set()
    lo, hi = 100000, 0
    repeat = None
    ended = None
    status = 'frame bound'
    for frame in range(limit):
        cost = call(cpu, 0x8009)
        lo, hi = min(lo, cost), max(hi, cost)
        for address, value in memory.events:
            digest.update(bytes((address & 255, value)))
        digest.update(b'\xff')
        stores += len(memory.events)
        expansion.update(memory.expansion)
        state = bytes(memory[a] for a in STATE)
        if not any(memory[0x602:0x60a]) and not any(memory[0x6da:0x6de]) and not memory[0x752]:
            ended = frame+1
            status = 'ended'
            break
        if state in seen:
            repeat = [seen[state], frame+1-seen[state]]
            status = 'repeated driver state'
            break
        seen[state] = frame+1
    if status == 'ended':
        # Include the subsequent quiescent mixer path in the component closure.
        for _ in range(32):
            call(cpu, 0x8009)
    code = {7*8192+(a & 8191) for pc in memory.heads
            for a in range(pc, pc+SIZE[MPU.disassemble[memory[pc]][1]])}
    return dict(cue=cue, ticks=frame+1, status=status, repeat=repeat, ended_at=ended,
                native_cycles=[lo, hi], ordered_APU_writes=stores,
                ordered_APU_SHA256=digest.hexdigest(), sampled_code_bytes=len(code),
                sampled_ROM_data_bytes=len(memory.reads-code),
                Sunsoft5B_tick_writes=sorted(expansion), DMC_sample_bytes=len(memory.samples),
                DMC_sample_events=sorted(memory.sample_events),
                score_bank=memory[0x600]), memory, code


def main():
    tracks = []
    reads, code, writes, samples = set(), set(), set(), set()
    for cue in CUES:
        row, memory, heads = probe(cue)
        tracks.append(row)
        reads.update(memory.reads)
        code.update(heads)
        writes.update(memory.writes)
        samples.update(memory.samples)
        print(json.dumps(row), flush=True)
    result = dict(passed=True, source_ROM_SHA256=SHA,
                  source_recipe_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  entries=dict(init=0x8000, cue=0x8006, tick=0x8009),
                  scope='Original PAL CPU/mapper ordered-intent census. DMC sample ranges are mapped byte footprints, not DMA/mixer playback qualification. No projected component, current host, Mesen or delivery claim.',
                  music_cues=CUES, tracks=tracks, sampled_code_bytes=len(code),
                  sampled_ROM_data_bytes=len(reads-code), ROM_ranges=ranges(reads),
                  source_RAM_write_ranges=ranges(a for a in writes if a < 0x4000 and not 0x100 <= a < 0x200),
                  DMC_sample_bytes=len(samples), DMC_sample_ranges=ranges(samples),
                  timing=dict(source_header='NES2 PAL',
                      native_NMI_cadence='Fixed31:EA92..EAAB advances counter and calls tick twice on every fourth NMI: five driver ticks per four PAL frames.',
                      source_tick_ratio_per_PAL_frame=[5, 4],
                      NTSC_adaptation_required=True,
                      consequence='Running one tick per NTSC frame changes source tempo; PAL APU timer/DMC pitches also require explicit conversion for an NTSC host.'),
                  native_integration_qualified=False)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
