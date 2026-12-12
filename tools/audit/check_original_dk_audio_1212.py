"""Bounded CPU-only confirmation of the original Donkey Kong audio entries."""
from pathlib import Path
import hashlib
import json
import sys
from collections import Counter
from py65.disassembler import Disassembler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "audit"))
from verify_native_relocation import NesMPU

ROM_PATH = Path(r"C:/NES/Donkey Kong (World) (Rev 1).nes")
ROM_SHA256 = "226c6f698f60b0a07157bd031004820789469884615fef7bdd862c3157e89d27"
STOP_PC = 0xC7E1
MASKS = (1, 2, 4, 8, 16, 32, 64, 128)


def ranges(addresses):
    addresses = sorted(set(addresses))
    if not addresses:
        return []
    out = []
    start = previous = addresses[0]
    for address in addresses[1:]:
        if address != previous + 1:
            out.append([f"{start:04X}", f"{previous:04X}"])
            start = address
        previous = address
    out.append([f"{start:04X}", f"{previous:04X}"])
    return out


class SourceBus(list):
    def __init__(self, prg):
        super().__init__([0] * 0x10000)
        self[0x8000:0x10000] = prg * 2
        self.apu = []
        self.trace = False
        self.ram_reads = Counter()
        self.ram_writes = Counter()
        self.prg_reads = Counter()
        self.audio_ram_reads = Counter()
        self.audio_ram_writes = Counter()
        self.audio_prg_reads = Counter()
        self.audio_active = False
        self.track_ram_reads = Counter()
        self.track_ram_writes = Counter()
        self.track_prg_reads = Counter()
        self.audio_track_active = False

    def __getitem__(self, address):
        if isinstance(address, slice):
            return super().__getitem__(address)
        address &= 0xFFFF
        if self.trace:
            if address < 0x2000:
                self.ram_reads[address & 0x7FF] += 1
                if self.audio_active:
                    self.audio_ram_reads[address & 0x7FF] += 1
                    if self.audio_track_active:
                        self.track_ram_reads[address & 0x7FF] += 1
            elif address >= 0x8000:
                self.prg_reads[address] += 1
                if self.audio_active:
                    self.audio_prg_reads[address] += 1
                    if self.audio_track_active:
                        self.track_prg_reads[address] += 1
        if address < 0x2000:
            return super().__getitem__(address & 0x7FF)
        if 0x2000 <= address < 0x4000:
            return 0xC0 if address & 7 == 2 else 0
        return super().__getitem__(address)

    def __setitem__(self, address, value):
        if isinstance(address, slice):
            return super().__setitem__(address, value)
        address &= 0xFFFF
        value &= 0xFF
        if address < 0x2000:
            physical = address & 0x7FF
            if self.trace:
                self.ram_writes[physical] += 1
                if self.audio_active:
                    self.audio_ram_writes[physical] += 1
                    if self.audio_track_active:
                        self.track_ram_writes[physical] += 1
            return super().__setitem__(physical, value)
        if 0x4000 <= address <= 0x4017:
            self.apu.append((address, value))
            return
        if address < 0x8000:
            return super().__setitem__(address, value)


def one_machine(prg):
    bus = SourceBus(prg)
    cpu = NesMPU(memory=bus, pc=None)
    assert bytes(bus[0x8000:0xC000]) == bytes(bus[0xC000:0x10000])
    for steps in range(40000):
        if cpu.pc == STOP_PC:
            break
        cpu.step()
    else:
        raise AssertionError(("reset did not reach stable main-loop point", hex(cpu.pc)))

    def nmi_frame(prefix=False):
        bus.apu.clear()
        bus.audio_track_active = bool(
            list.__getitem__(bus, 0x00FD) or list.__getitem__(bus, 0x0102)
        )
        cycles_before = cpu.processorCycles
        cpu.nmi()
        steps = 0
        trace = []
        tick_cycles = []
        tick_start = None
        capture_prefix = prefix
        while not (cpu.pc == STOP_PC and steps > 0):
            if cpu.pc == 0xFA48:
                capture_prefix = False
                bus.audio_active = True
                tick_start = cpu.processorCycles
            elif cpu.pc == 0xC893 and tick_start is not None:
                bus.audio_active = False
                tick_cycles.append(cpu.processorCycles - tick_start)
                tick_start = None
            if capture_prefix:
                trace.append(cpu.pc)
            cpu.step()
            steps += 1
            assert steps < 12000, (hex(cpu.pc), cpu.sp)
        writes = [
            (address, value)
            for address, value in bus.apu
            if 0x4000 <= address <= 0x4013 or address == 0x4015
        ]
        bus.audio_track_active = False
        return steps, cpu.processorCycles - cycles_before, writes, trace, tick_cycles

    nmi_frame()  # genuine cold NMI establishes the source caller context
    return bus, cpu, nmi_frame


def main(output):
    image = ROM_PATH.read_bytes()
    rom_digest = hashlib.sha256(image).hexdigest()
    assert rom_digest == ROM_SHA256, rom_digest
    assert len(image) == 24592
    prg = image[16:16 + 0x4000]
    rows = []
    prefix_trace = None
    all_ram_reads = Counter()
    all_ram_writes = Counter()
    all_prg_reads = Counter()
    all_audio_ram_reads = Counter()
    all_audio_ram_writes = Counter()
    all_audio_prg_reads = Counter()
    all_track_ram_reads = Counter()
    all_track_ram_writes = Counter()
    all_track_prg_reads = Counter()
    for mask in MASKS:
        bus, cpu, nmi_frame = one_machine(prg)
        bus.trace = True
        # This is the source request byte written by the game's callers; the
        # normal NMI/FA48/FBF2 path consumes it on the next authentic NMI.
        bus.trace = False
        bus[0x00FD] = mask
        bus.trace = True
        first_instructions, first_cycles, first_writes, trace, ticks = nmi_frame(prefix=(prefix_trace is None))
        if prefix_trace is None:
            prefix_trace = trace
        stream = bus[0x00F7] | bus[0x00F8] << 8
        audio_writes = len(first_writes)
        audio_tick_cycles = sum(ticks)
        event_digest = hashlib.sha256()
        event_digest.update(bytes((mask,)))
        for address, value in first_writes:
            event_digest.update(bytes((address & 0xFF, address >> 8, value)))
        frames = 0
        last_cycles = first_cycles
        last_instructions = first_instructions
        while bus[0x0102] != 0:
            assert frames < 2400, (hex(mask), bus[0x0102])
            last_instructions, last_cycles, writes, _, ticks = nmi_frame()
            audio_writes += len(writes)
            audio_tick_cycles += sum(ticks)
            event_digest.update(bytes((frames & 0xFF, (frames >> 8) & 0xFF)))
            for address, value in writes:
                event_digest.update(bytes((address & 0xFF, address >> 8, value)))
            frames += 1
        assert bus[0x00F7] | bus[0x00F8] << 8 == stream
        assert bus[0x00F9] == 0 and bus[0x00FA] == 0
        post_stop_frames = 60
        post_stop_apu_writes = 0
        for _ in range(post_stop_frames):
            _, _, writes, _, _ = nmi_frame()
            post_stop_apu_writes += len(writes)
            assert bus[0x0102] == 0, (hex(mask), bus[0x0102])
            assert bus[0x00F7] | bus[0x00F8] << 8 == stream
        all_ram_reads.update(bus.ram_reads)
        all_ram_writes.update(bus.ram_writes)
        all_prg_reads.update(bus.prg_reads)
        all_audio_ram_reads.update(bus.audio_ram_reads)
        all_audio_ram_writes.update(bus.audio_ram_writes)
        all_audio_prg_reads.update(bus.audio_prg_reads)
        all_track_ram_reads.update(bus.track_ram_reads)
        all_track_ram_writes.update(bus.track_ram_writes)
        all_track_prg_reads.update(bus.track_prg_reads)
        rows.append({
            "request_mask": mask,
            "source_stream": stream,
            "frames_until_source_stop": frames,
            "source_active_flag_at_stop": bus[0x0102],
            "apu_writes_including_terminal_frame": audio_writes,
            "first_nmi_instructions": first_instructions,
            "last_nmi_instructions": last_instructions,
            "first_nmi_cpu_cycles": first_cycles,
            "last_nmi_cpu_cycles": last_cycles,
            "total_audio_tick_cpu_cycles": audio_tick_cycles,
            "ordered_apu_event_sha256": event_digest.hexdigest(),
            "terminated_by_source_zero_terminator": True,
            "post_stop_frames_checked": post_stop_frames,
            "post_stop_apu_writes": post_stop_apu_writes,
            "same_stream_retrigger_observed": False,
        })
    assert [r["source_stream"] for r in rows] == [
        0xFE8F, 0xFEB0, 0xFECF, 0xFF05, 0xFFAD, 0xFFBE, 0xFFC4, 0xFF20
    ]
    assert [r["frames_until_source_stop"] for r in rows] == [320, 144, 400, 192, 140, 45, 55, 874]
    disassembler = Disassembler(cpu)
    prefix_instructions = {}
    for pc in sorted(set(prefix_trace)):
        size, text = disassembler.instruction_at(pc)
        prefix_instructions[f"{pc:04X}"] = text
    receipt = {
        "source": str(ROM_PATH),
        "source_size": len(image),
        "source_sha256": rom_digest,
        "scope": "original ROM CPU execution only; no emulator, ROM output, or audio capture",
        "prg_mirror_verified": True,
        "nmi_entry": "C85F",
        "nmi_audio_path": "C890 -> FA48 -> FBF2",
        "nmi_return_pc": f"{STOP_PC:04X}",
        "captured_prefix_pc_trace_to_fa48": [f"{pc:04X}" for pc in prefix_trace],
        "prefix_instruction_disassembly": prefix_instructions,
        "prefix_trace_note": "Exact executed PC sequence from C85F through the call-site JSR at C890; PPU services use fixed C0 vblank reads.",
        "source_ram_read_counts": {f"{address:04X}": count for address, count in sorted(all_ram_reads.items())},
        "source_ram_write_counts": {f"{address:04X}": count for address, count in sorted(all_ram_writes.items())},
        "source_prg_read_ranges": ranges(all_prg_reads),
        "audio_tick_ram_read_counts": {f"{address:04X}": count for address, count in sorted(all_audio_ram_reads.items())},
        "audio_tick_ram_write_counts": {f"{address:04X}": count for address, count in sorted(all_audio_ram_writes.items())},
        "audio_tick_prg_read_ranges": ranges(all_audio_prg_reads),
        "one_shot_audio_tick_ram_read_counts": {f"{address:04X}": count for address, count in sorted(all_track_ram_reads.items())},
        "one_shot_audio_tick_ram_write_counts": {f"{address:04X}": count for address, count in sorted(all_track_ram_writes.items())},
        "one_shot_audio_tick_prg_read_ranges": ranges(all_track_prg_reads),
        "request_byte": "00FD, source one-hot values",
        "directory": "FE59..FE8E",
        "rows": rows,
        "limitations": [
            "Entries remain numeric selectors; no song-title mapping was established.",
            "Nine directory descriptors exist; the one-hot FA86 selector path reaches eight.",
            "Runtime environment supplies untimed PPU status; this is CPU-source timing, not a raster or waveform emulation.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": str(output), "rows": len(rows), "sha256": rom_digest}))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: check_original_dk_audio_1212.py OUTPUT_JSON")
    main(Path(sys.argv[1]))
