"""Relocatable byte-preserving DK audio core with projected private RAM."""
from pathlib import Path
import re
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler

SOURCE_START = 0xFA48
SOURCE_STOP = 0xFFCC
DEST_START = 0xC52C
DEST_LIMIT = 0xCD17
PROJECTION_START = 0x7400
PROJECTION_STOP = 0x7503

# These are source RAM addresses actually read or written by the audio tick.
# Keep the 6502 hardware stack page in place; it is not state storage.
SOURCE_RAM_STATE = (
    0x0000, 0x00F0, 0x00F3, 0x00F7, 0x00F8, 0x00F9, 0x00FA,
    0x00FB, 0x00FC, 0x00FD, 0x00FE, 0x00FF, 0x0102, 0x068D,
    0x0691, 0x0695, 0x0696, 0x0698, 0x06A1, 0x06A3, 0x06A5,
    0x06F0, 0x06F1,
)
STATE_TO_PROJECTION = {
    source: PROJECTION_START + index
    for index, source in enumerate(SOURCE_RAM_STATE)
}


def relocate(prg, executed_pcs):
    """Copy the source window, rebasing executed internal absolute references."""
    assert len(prg) == 0x4000
    source = lambda address: prg[(address - 0x8000) & 0x3FFF]
    blob = bytearray(source(address) for address in range(SOURCE_START, SOURCE_STOP + 1))
    memory = [0] * 0x10000
    memory[0x8000:0x10000] = prg * 2
    dis = Disassembler(MPU(memory=memory))
    patched = []
    for pc in sorted(set(executed_pcs)):
        if not SOURCE_START <= pc <= SOURCE_STOP:
            continue
        size, text = dis.instruction_at(pc)
        match = re.search(r"(?<!#)\$([0-9a-fA-F]{4})", text)
        if not match or size != 3:
            continue
        target = int(match.group(1), 16)
        if SOURCE_START <= target <= SOURCE_STOP:
            offset = pc - SOURCE_START
            relocated = DEST_START + target - SOURCE_START
            blob[offset + 1] = relocated & 0xFF
            blob[offset + 2] = relocated >> 8
            patched.append((pc, target, relocated, text))

    # Descriptor pairs point to inline one-shot streams. Rebase every row,
    # including the ninth descriptor, though current source selectors reach 8.
    for index in range(9):
        descriptor = 0xFE62 + 5 * index
        offset = descriptor - SOURCE_START
        target = blob[offset + 1] | blob[offset + 2] << 8
        assert SOURCE_START <= target <= SOURCE_STOP, (index, hex(target))
        relocated = DEST_START + target - SOURCE_START
        blob[offset + 1] = relocated & 0xFF
        blob[offset + 2] = relocated >> 8
        patched.append((descriptor, target, relocated, "descriptor stream pointer"))

    assert DEST_START + len(blob) - 1 <= DEST_LIMIT
    return bytes(blob), patched


def projection_snapshot(bus):
    return bytes(bus[STATE_TO_PROJECTION[source]] for source in SOURCE_RAM_STATE)


def initialize_projection(bus):
    for source, projection in STATE_TO_PROJECTION.items():
        value = list.__getitem__(bus, source & 0x7FF)
        list.__setitem__(bus, projection, value)
    return projection_snapshot(bus)
