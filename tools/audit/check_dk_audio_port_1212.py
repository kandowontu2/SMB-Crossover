"""Bounded source-vs-relocated DK audio player comparison; no ROM output."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "audit")]
import check_original_dk_audio_1212 as oracle
import component_dk_audio_1212 as component
from verify_native_relocation import NesMPU

ROM_PATH = oracle.ROM_PATH
SENTINEL = 0x5FFF
CALLER = (0x1E, 2, 0, 0x24)


class ProjectedBus(oracle.SourceBus):
    def __init__(self, prg):
        super().__init__(prg)
        self.overlay = b""
        self.projected = False

    def __getitem__(self, address):
        if not isinstance(address, slice):
            address &= 0xFFFF
            if self.overlay and component.DEST_START <= address < component.DEST_START + len(self.overlay):
                return self.overlay[address - component.DEST_START]
            if self.projected and address in component.STATE_TO_PROJECTION:
                address = component.STATE_TO_PROJECTION[address]
        return super().__getitem__(address)

    def __setitem__(self, address, value):
        if not isinstance(address, slice):
            address &= 0xFFFF
            if self.overlay and component.DEST_START <= address < component.DEST_START + len(self.overlay):
                return
            if self.projected and address in component.STATE_TO_PROJECTION:
                address = component.STATE_TO_PROJECTION[address]
        return super().__setitem__(address, value)


def boot(bus):
    cpu = NesMPU(memory=bus, pc=None)
    for steps in range(40000):
        if cpu.pc == 0xC7E1:
            break
        cpu.step()
    else:
        raise AssertionError(("reset did not reach stable point", hex(cpu.pc)))
    cpu.nmi()
    steps = 0
    while not (cpu.pc == 0xC7E1 and steps > 0):
        cpu.step()
        steps += 1
        assert steps < 12000, (hex(cpu.pc), cpu.sp)
    return cpu


def call_tick(cpu, bus, entry):
    prior_sp = cpu.sp
    cpu.a, cpu.x, cpu.y, cpu.p = CALLER
    cpu.stPushWord(SENTINEL - 1)
    cpu.pc = entry
    steps = 0
    cycle_start = cpu.processorCycles
    bus.apu.clear()
    pc_trace = set()
    while cpu.pc != SENTINEL:
        pc_trace.add(cpu.pc)
        cpu.step()
        steps += 1
        assert steps < 8000, (hex(entry), hex(cpu.pc), cpu.sp)
    assert cpu.sp == prior_sp
    return (cpu.a, cpu.x, cpu.y, cpu.p), cpu.processorCycles - cycle_start, list(bus.apu), pc_trace


def raw_snapshot(bus):
    return bytes(list.__getitem__(bus, source & 0x7FF) for source in component.SOURCE_RAM_STATE)


def port_snapshot(bus):
    return bytes(list.__getitem__(bus, projected) for projected in component.STATE_TO_PROJECTION.values())


def main(output):
    image = ROM_PATH.read_bytes()
    assert hashlib.sha256(image).hexdigest() == oracle.ROM_SHA256
    prg = image[16:16 + 0x4000]
    pc_union = set()
    for mask in oracle.MASKS:
        bus = oracle.SourceBus(prg)
        cpu = boot(bus)
        bus[0x00FD] = mask
        while True:
            _, _, _, pcs = call_tick(cpu, bus, 0xFA48)
            pc_union.update(pcs)
            if not bus[0x0102]:
                break
    blob, patches = component.relocate(prg, pc_union)
    assert len(blob) == 1413
    assert all(component.DEST_START <= new <= component.DEST_LIMIT for _, _, new, _ in patches)

    rows = []
    for mask in oracle.MASKS:
        source_bus = oracle.SourceBus(prg)
        source_cpu = boot(source_bus)
        port_bus = ProjectedBus(prg)
        port_cpu = boot(port_bus)
        port_bus.overlay = blob
        port_bus.projected = True
        seed = raw_snapshot(source_bus)
        for offset, value in enumerate(seed):
            list.__setitem__(port_bus, component.PROJECTION_START + offset, value)
        source_bus[0x00FD] = mask
        port_bus[0x00FD] = mask
        frame = 0
        apu_count = 0
        digest = hashlib.sha256(bytes((mask,)))
        max_steps = 0
        total_cycles = 0
        while True:
            source_regs, source_cycles, source_apu, _ = call_tick(source_cpu, source_bus, 0xFA48)
            port_regs, port_cycles, port_apu, port_pcs = call_tick(port_cpu, port_bus, component.DEST_START)
            assert all(component.DEST_START <= pc < component.DEST_START + len(blob) for pc in port_pcs), (hex(mask), frame, [hex(pc) for pc in port_pcs if not component.DEST_START <= pc < component.DEST_START + len(blob)][:8])
            assert source_regs == port_regs, ("AXYP", hex(mask), frame, source_regs, port_regs)
            assert source_apu == port_apu, ("APU ordered writes", hex(mask), frame, source_apu, port_apu)
            source_state = raw_snapshot(source_bus)
            player_state = bytearray(port_snapshot(port_bus))
            for pointer_byte in (0xF7, 0xF8):
                index = component.SOURCE_RAM_STATE.index(pointer_byte)
                player_state[index] = list.__getitem__(port_bus, component.STATE_TO_PROJECTION[pointer_byte])
            pointer = list.__getitem__(port_bus, component.STATE_TO_PROJECTION[0x00F7])
            pointer |= list.__getitem__(port_bus, component.STATE_TO_PROJECTION[0x00F8]) << 8
            logical_pointer = component.SOURCE_START + pointer - component.DEST_START
            for pointer_byte, value in ((0xF7, logical_pointer & 255), (0xF8, logical_pointer >> 8)):
                player_state[component.SOURCE_RAM_STATE.index(pointer_byte)] = value
            player_state = bytes(player_state)
            assert source_state == player_state, (
                "projected RAM", hex(mask), frame,
                [(hex(address), source_state[i], player_state[i])
                 for i, address in enumerate(component.SOURCE_RAM_STATE)
                 if source_state[i] != player_state[i]],
            )
            digest.update(bytes((frame & 255, (frame >> 8) & 255)))
            for address, value in source_apu:
                digest.update(bytes((address & 255, address >> 8, value)))
            apu_count += len(source_apu)
            max_steps = max(max_steps, port_pcs.__len__())
            total_cycles += port_cycles
            frame += 1
            active = list.__getitem__(source_bus, 0x0102)
            if not active:
                break
            assert frame < 2400, (hex(mask), active)
        rows.append({
            "request_mask": mask,
            "source_stream": list.__getitem__(source_bus, 0x00F7) | list.__getitem__(source_bus, 0x00F8) << 8,
            "compared_ticks": frame,
            "ordered_apu_writes": apu_count,
            "port_total_cpu_cycles": total_cycles,
            "port_event_sha256": digest.hexdigest(),
            "AXYP_every_tick_exact": True,
            "all_ordered_apu_intents_exact": True,
            "all_projected_ram_bytes_exact": True,
            "execution_stayed_inside_relocated_blob": True,
        })
    receipt = {
        "source": str(ROM_PATH),
        "source_sha256": oracle.ROM_SHA256,
        "destination": [f"{component.DEST_START:04X}", f"{component.DEST_START + len(blob) - 1:04X}"],
        "allowed_destination": [f"{component.DEST_START:04X}", f"{component.DEST_LIMIT:04X}"],
        "relocated_source_span_bytes": len(blob),
        "private_state_projection": [f"{component.PROJECTION_START:04X}", f"{component.PROJECTION_START + len(component.SOURCE_RAM_STATE) - 1:04X}"],
        "source_state_addresses": [f"{address:04X}" for address in component.SOURCE_RAM_STATE],
        "patched_internal_operands_and_stream_pointers": len(patches),
        "executed_source_pc_count": len(pc_union),
        "full_source_window_bytes": 0xFFCC - 0xFA48 + 1,
        "unreserved_window_tail_bytes": component.DEST_LIMIT - (component.DEST_START + len(blob) - 1),
        "apu_shadow_intents_included": True,
        "source_4017_protocol": "FA48 writes $4017=$C0 each tick; exact ordered source writes are compared.",
        "rows": rows,
        "scope": "CPU-only source-vs-relocated-component; no host/ROM integration, emulator, or ROM output.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": str(output), "rows": len(rows), "source_pcs": len(pc_union), "relocated_bytes": len(blob)}))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: check_dk_audio_port_1212.py OUTPUT_JSON")
    main(Path(sys.argv[1]))
