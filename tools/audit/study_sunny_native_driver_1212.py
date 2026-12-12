"""Execute Sunny's original FamiTone-style routines against its ROM banks.

This is a bounded source-level closure study. It does not launch an emulator,
modify the ROM, or write anything except the one requested compact receipt.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from verify_native_relocation import NesMPU

ROOT = Path(__file__).resolve().parents[2]
ROM_PATH = Path(r"C:\Users\kando\Downloads\sunny_rc_1_0_2026_04_26.nes")
EXPECTED_ROM_SHA = "b9487289afa9a2f2023886f1e5ffb9b5a32d4fe786eeca3b77350c87ac3622d2"
CUE_BANKS = (12, 12, 12, 11, 11, 11, 10, 10, 10, 14, 14, 14, 14, 33)
CUE_INDICES = (0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 3, 0)
LIST_COUNTS = {10: 3, 11: 3, 12: 3, 14: 4, 33: 1}
STOP_PC = 0x5AFF
NATIVE_API_RECEIPT = ROOT / "build/sunny-music-api-1212/receipt.json"


class SunnyMemory(list):
    """Small MMC3 PRG model with real ROM windows and compact access logs."""
    def __init__(self, raw):
        super().__init__([0] * 65536)
        self.raw = raw
        self.prg = raw[16:16 + raw[4] * 16384]
        self.selected = 0
        self.regs = [0] * 8
        self.prg_mode = 0
        self.pc = 0
        self.pc_bank = -1
        self.reads = defaultdict(set)
        self.executed = defaultdict(set)
        self.ram_writes = Counter()
        self.apu = Counter()
        self.apu_hash = sha256()
        self.apu_phase_hash = sha256()
        self.apu_count = 0
        self.map_writes = []
        self._map_all()

    def _bank_bytes(self, bank):
        bank &= 0x7f
        lo = 16 + bank * 8192
        assert lo + 8192 <= 16 + len(self.prg), (bank, len(self.prg))
        return self.raw[lo:lo + 8192]

    def _set_window(self, start, bank):
        list.__setitem__(self, slice(start, start + 8192), self._bank_bytes(bank))

    def _map_all(self):
        r6, r7 = self.regs[6] & 0x3f, self.regs[7] & 0x3f
        last, penultimate = self.raw[4] * 2 - 1, self.raw[4] * 2 - 2
        if self.prg_mode == 0:
            mapping = ((0x8000, r6), (0xA000, r7),
                       (0xC000, penultimate), (0xE000, last))
        else:
            mapping = ((0x8000, penultimate), (0xA000, r7),
                       (0xC000, r6), (0xE000, last))
        for start, bank in mapping:
            self._set_window(start, bank)

    def bank_at(self, address):
        if 0x8000 <= address < 0xA000:
            return ((self.raw[4] * 2 - 2) if self.prg_mode else self.regs[6] & 0x3f) & 0x7f
        if 0xA000 <= address < 0xC000:
            return self.regs[7] & 0x3f
        if 0xC000 <= address < 0xE000:
            return ((self.regs[6] & 0x3f) if self.prg_mode else self.raw[4] * 2 - 2) & 0x7f
        if 0xE000 <= address:
            return self.raw[4] * 2 - 1
        return -1

    def __getitem__(self, key):
        if isinstance(key, int):
            address = key & 0xffff
            if address >= 0x8000:
                bank = self.bank_at(address)
                self.reads[bank].add(address)
            return list.__getitem__(self, address)
        return list.__getitem__(self, key)

    def __setitem__(self, key, value):
        if isinstance(key, slice):
            list.__setitem__(self, key, value)
            return
        address = key & 0xffff
        value &= 0xff
        if address == 0x8000:
            self.selected = value & 7
            self.prg_mode = (value >> 6) & 1
            self._map_all()
            self.map_writes.append((address, value))
            return
        if address == 0x8001:
            self.regs[self.selected] = value
            self._map_all()
            self.map_writes.append((address, value))
            return
        if 0x4000 <= address <= 0x4017:
            self.apu[address] += 1
            record = address.to_bytes(2, "little") + bytes((value,))
            self.apu_hash.update(record)
            self.apu_phase_hash.update(record)
            self.apu_count += 1
            list.__setitem__(self, address, value)
            return
        if address < 0x2000:
            self.ram_writes[address & 0x07ff] += 1
        list.__setitem__(self, address, value)


def digest_now(memory):
    return memory.apu_hash.copy().hexdigest()


def ranges(values):
    ordered = sorted(values)
    if not ordered:
        return []
    out = []
    start = prior = ordered[0]
    for value in ordered[1:]:
        if value != prior + 1:
            out.append([start, prior])
            start = value
        prior = value
    out.append([start, prior])
    return out


def range_rows(items):
    return [dict(start=f"{a:04X}", end=f"{b:04X}", bytes=b - a + 1)
            for a, b in ranges(items)]


def make_cpu(raw, data_bank):
    memory = SunnyMemory(raw)
    memory.regs[6] = data_bank
    memory.regs[7] = 61
    memory._map_all()
    cpu = NesMPU(memory=memory)
    return cpu, memory


def native_play_context():
    """Use the exact live RAM inputs captured immediately before original ADAD."""
    receipt_bytes = NATIVE_API_RECEIPT.read_bytes()
    receipt = json.loads(receipt_bytes)
    assert receipt["ROM_SHA256"] == EXPECTED_ROM_SHA
    rows = receipt["observation"]["APIs"]["calls"]
    row = next(c for c in rows if c["pc"] == 0xADAD and c["a"] == 0
               and c["data_bank"] == 12)
    assert len(row["ram"]) == 0x9b
    assert row["header"][:5] == [3, 0x2f, 0x80, 0xdc, 0x80]
    return dict(ram=bytes(row["ram"]), scratch={a: v for a, v in row["scratch"]},
                api_frame=row["frame"], receipt_sha256=sha256(receipt_bytes).hexdigest())


def call(cpu, memory, entry, a=None, x=None, y=None, budget=120000):
    if a is not None:
        cpu.a = a
    if x is not None:
        cpu.x = x
    if y is not None:
        cpu.y = y
    cpu.sp = 0xfd
    cpu.stPushWord(STOP_PC - 1)
    cpu.pc = entry
    start_cycles = cpu.processorCycles
    steps = 0
    while cpu.pc != STOP_PC:
        memory.pc = cpu.pc
        memory.pc_bank = memory.bank_at(cpu.pc)
        memory.executed[memory.pc_bank].add(cpu.pc)
        cpu.step()
        steps += 1
        assert steps <= budget, (hex(entry), hex(cpu.pc), steps,
            list(memory[0x1b:0x1d]), cpu.a, cpu.x, cpu.y,
            list(memory[0x0100:0x0110]), list(memory[0x011c:0x012b]),
            list(memory[0x012a:0x0139]))
    return dict(cycles=cpu.processorCycles - start_cycles, steps=steps,
                A=cpu.a, X=cpu.x, Y=cpu.y, P=cpu.p)


def run_init_wrapper(raw):
    """Run the fixed-bank $F770 init tail with its documented stack contract."""
    cpu, memory = make_cpu(raw, 12)
    memory[0] = 0x80
    cpu.sp = 0xfd
    cpu.stPushWord(STOP_PC - 1)
    cpu.stPush(0)  # caller's saved previous data bank consumed by the wrapper
    cpu.a = 12
    cpu.pc = 0xF770
    cycles, steps = cpu.processorCycles, 0
    while cpu.pc != STOP_PC:
        memory.pc = cpu.pc
        memory.pc_bank = memory.bank_at(cpu.pc)
        memory.executed[memory.pc_bank].add(cpu.pc)
        cpu.step()
        steps += 1
        assert steps < 120000, (hex(cpu.pc), steps)
    return dict(passed=True, entry="F770", reached="AD17", mode=memory[0],
                cycles=cpu.processorCycles - cycles, steps=steps,
                synthetic_caller_previous_data_bank=0, mapped_data_bank_after_return=memory.bank_at(0x8000),
                apu_writes=memory.apu_count,
                apu_sha256=digest_now(memory),
                executed_ranges={str(bank): range_rows(pcs)
                                 for bank, pcs in sorted(memory.executed.items())})


def run_cue(raw, cue, bank, index, native_context):
    cpu, memory = make_cpu(raw, bank)
    list.__setitem__(memory, slice(0x0100, 0x019b), native_context["ram"])
    for address, value in native_context["scratch"].items():
        list.__setitem__(memory, address, value)
    list.__setitem__(memory, 0x2a, bank)
    list.__setitem__(memory, 0x40, index)
    list.__setitem__(memory, 0x42, bank)
    init = call(cpu, memory, 0xAD17, a=0x80, x=0x00, y=0x80)
    assert memory[0x0174] == 0 and memory[0x0175] == 0x80, (cue, memory[0x0174:0x0176])
    list.__setitem__(memory, 0x2a, bank)
    list.__setitem__(memory, 0x40, index)
    list.__setitem__(memory, 0x42, bank)
    play = call(cpu, memory, 0xADAD, a=index)
    before_update_digest = digest_now(memory)
    before_update_writes = memory.apu_count
    before_update_cycles = cpu.processorCycles
    memory.apu_phase_hash = sha256()
    update_steps = 0
    update_cycles = 0
    for _ in range(512):
        result = call(cpu, memory, 0xAE69, budget=60000)
        update_cycles += result["cycles"]
        update_steps += result["steps"]
    update_writes = memory.apu_count - before_update_writes
    update_digest = memory.apu_phase_hash.hexdigest()
    update_cycles_actual = cpu.processorCycles - before_update_cycles
    after_updates_total_hash = digest_now(memory)
    stop = call(cpu, memory, 0xAD6F)
    return dict(cue=cue, data_bank=bank, song_index=index,
        list_count=LIST_COUNTS[bank], list_header=f"{0x8000:04X}",
        song_header=f"{0x8005 + 14 * index:04X}", song_header_bytes=14,
        init=init, play=play,
        updates=512, update_cpu_cycles=update_cycles_actual,
        update_instruction_steps=update_steps, update_apu_writes=update_writes,
        apu_writes_total=memory.apu_count, apu_sha256=digest_now(memory),
        apu_sha256_before_updates=before_update_digest,
        update_apu_sha256=update_digest, apu_sha256_after_updates=after_updates_total_hash, stop=stop,
        apu_writes_by_register={f"{a:04X}": n for a, n in sorted(memory.apu.items())},
        executed_rom_ranges={str(bank): range_rows(pcs)
                             for bank, pcs in sorted(memory.executed.items())},
        read_rom_ranges={str(bank): range_rows(addrs)
                         for bank, addrs in sorted(memory.reads.items())},
        ram_touched={"zero_page": [a for a, n in sorted(memory.ram_writes.items()) if a < 0x100],
                     "internal_ram": [a for a, n in sorted(memory.ram_writes.items()) if 0x100 <= a < 0x800],
                     "write_counts_by_page": {f"{(a >> 8):02X}": sum(n for p, n in memory.ram_writes.items() if p >> 8 == a >> 8)
                                              for a in sorted(memory.ram_writes)}},
        mapper_write_count=len(memory.map_writes))


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: study_sunny_native_driver_1212.py OUTPUT.json")
    raw = ROM_PATH.read_bytes()
    rom_hash = sha256(raw).hexdigest()
    assert rom_hash == EXPECTED_ROM_SHA, (rom_hash, EXPECTED_ROM_SHA)
    assert raw[:4] == b"NES\x1a" and raw[4] == 32 and raw[5] == 0x20
    native_context = native_play_context()
    wrapper = run_init_wrapper(raw)
    rows = [run_cue(raw, cue, bank, index, native_context)
            for cue, (bank, index) in enumerate(zip(CUE_BANKS, CUE_INDICES))]
    state_pages = sorted({int(page, 16) for row in rows
                          for page in row["ram_touched"]["write_counts_by_page"]})
    result = dict(passed=True, ROM_SHA256=rom_hash, source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        CPU="strict NesMPU (binary ADC/SBC; decimal flag retained)",
        mapper="MMC3 PRG mode 0; R6=$8000 data bank, R7=$A000 bank61, fixed banks62/63 at $C000/$E000",
        driver=dict(init="AD17", play="ADAD", update="AE69", stop="AD6F", updates_per_cue=512,
                    data_list_format="count, 16-bit instrument pointer, 16-bit sample pointer, then 14-byte song records",
                    upstream_identification="FamiTone2-compatible code fingerprint; composer tool unknown"),
        native_context=dict(source=str(NATIVE_API_RECEIPT.relative_to(ROOT)),
            source_sha256=native_context["receipt_sha256"], api="first live ADAD entry before original song 0",
            frame=native_context["api_frame"], RAM_seed_range="$0100-$019A",
            seeded_scratch={f"${a:02X}": v for a, v in sorted(native_context["scratch"].items())},
            source_ROM_verified=True),
        native_init_wrapper_F770=wrapper,
        cue_bank_map=[dict(cue=i, bank=CUE_BANKS[i], song_index=CUE_INDICES[i],
                           song_header=f"{0x8005 + 14 * CUE_INDICES[i]:04X}")
                      for i in range(14)],
        cues=rows,
        aggregate=dict(cue_count=len(rows), executed_physical_banks=sorted(
            {int(b) for row in rows for b in row["executed_rom_ranges"]}),
            read_physical_banks=sorted({int(b) for row in rows for b in row["read_rom_ranges"]}),
            ram_write_pages=[f"{p:02X}" for p in state_pages],
            observed_zero_page_writes=sorted({a for row in rows for a in row["ram_touched"]["zero_page"]}),
            apu_write_counts={f"{a:04X}": sum(row["apu_writes_by_register"].get(f"{a:04X}", 0) for row in rows)
                              for a in sorted({int(k, 16) for row in rows for k in row["apu_writes_by_register"]})},
            data_fragments=[dict(bank=b, song_records=[f"{0x8005 + 14 * i:04X}" for i in range(LIST_COUNTS[b])])
                            for b in (10, 11, 12, 14, 33)]),
        scope=dict(Mesen=False, ROM_modified=False, ROM_copied=False, captures=0,
                   hardware_audio_mix_not_emulated=True, asynchronous_IRQ_and_PPU_timing_not_emulated=True,
                   data_ranges_are_observed_CPU_reads_not_static_whole_track_proof=True,
                   compact_port_requires_preserving_bank_windows=["$8000 selected data bank", "$A000 bank61 driver",
                                                                  "$C000 bank62", "$E000 fixed bank63"],
                   likely_ram_lease="FamiTone2 standard footprint is 3 ZP bytes + 186 other bytes; this execution records exact written addresses"))
    output = Path(sys.argv[1])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, receipt=str(output), ROM_SHA256=rom_hash,
                          cues=len(rows), updates_per_cue=512,
                          wrapper_F770=wrapper["passed"],
                          output_bytes=output.stat().st_size), separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
