"""Strict 6502 archive decode against frozen Sunny component memory layout."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import subprocess

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/audit"))
sys.path.insert(0, str(ROOT / "tools/reference"))
import component_sunny_native_1212 as component_source
import study_sunny_music_archive_codec_1212 as codec
from verify_native_relocation import NesMPU

ROM_SHA = "b9487289afa9a2f2023886f1e5ffb9b5a32d4fe786eeca3b77350c87ac3622d2"
COMPONENT_SHA = "35788ed2c66142222752297db5d2db58f4125010f29a2d05d49aabc95f723596"
COMPONENT_RECEIPT = ROOT / "build/sunny-native-component-1212/receipt.json"
DECODER_SOURCE = ROOT / "tools/reference/prince_lzdict_decoder_1102_v9.s"
CC65 = ROOT / "tools/Windows/cc65/bin"
BANKS = (10, 11, 12, 14, 33)
BANK_SIZE = 8192
DECODER_ORIGIN = 0xD780
DECODER_END_LIMIT = 0xD880
DESTINATION = 0xA000
INPUT_FIRST = 0xC43D
INPUT_FIRST_END = 0xCD00
INPUT_SECOND = 0xD880
INPUT_SECOND_END = 0xE000
FIRST_CAPACITY = INPUT_FIRST_END - INPUT_FIRST
SECOND_CAPACITY = INPUT_SECOND_END - INPUT_SECOND
MAX_PACKED = FIRST_CAPACITY + SECOND_CAPACITY
DIRECTORY_BYTES = 32
EXPECTED_IMAGE_META = {
    "SY_RAW": (0xC000, 676, "dd75520f35359a68ab6d91cdf86f48cd1db06f2a223ef2791838fcdc98df794d"),
    "SY_HELPERS": (0xC2A4, 409, "2fe96d13b703690a161d0f204a0b10f1910a5966bdd9c9f5ca5c07ed6746340f"),
    "SY_CORE": (0xCD17, 2640, "ebc4eb5877db5ec5b7e0be3f0d5a9c4cb5dc6d981280782808950fc34eba89be"),
}


class Memory(list):
    def __init__(self):
        super().__init__([0x5A] * 65536)
        self.input_addresses = set()
        self.input_reads = set()
        self.monitor = False
        self.unread_overwrite = None

    def __getitem__(self, key):
        if isinstance(key, int):
            addr = key & 0xFFFF
            if self.monitor and addr in self.input_addresses:
                self.input_reads.add(addr)
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        if isinstance(key, int):
            addr = key & 0xFFFF
            if self.monitor and addr in self.input_addresses and addr not in self.input_reads:
                self.unread_overwrite = addr
        return super().__setitem__(key, value)


def assemble_decoder(output):
    source = DECODER_SOURCE.read_text(encoding="ascii")
    old = """ lda PpLdLoad+2
 cmp #$dc
 bne :+
 lda #0
 sta PpLdLoad+1
 lda #$c2
 sta PpLdLoad+2
:"""
    new = """ lda PpLdLoad+2
 cmp #$cd
 bne :+
 lda #$80
 sta PpLdLoad+1
 lda #$d8
 sta PpLdLoad+2
:"""
    assert source.count(old) == 1
    asm = output / "sunny_layout_decoder.s"
    cfg = output / "sunny_layout_decoder.cfg"
    obj = output / "sunny_layout_decoder.o"
    binary = output / "sunny_layout_decoder.bin"
    labels_path = output / "sunny_layout_decoder.lbl"
    asm.write_text(source.replace(old, new), encoding="ascii")
    cfg.write_text(
        f"MEMORY {{ M: start = ${DECODER_ORIGIN:04X}, size = ${DECODER_END_LIMIT - DECODER_ORIGIN:04X}, file = %O; }}\n"
        "SEGMENTS { DECODER: load = M, type = ro; }\n", encoding="ascii")
    for command in ([CC65 / "ca65.exe", asm, "-o", obj],
                    [CC65 / "ld65.exe", "-C", cfg, obj, "-o", binary, "-Ln", labels_path]):
        run = subprocess.run(list(map(str, command)), cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        assert run.returncode == 0, run.stderr[-2000:]
    labels = {}
    for line in labels_path.read_text(encoding="ascii").splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0] == "al":
            labels[fields[2].lstrip(".")] = int(fields[1], 16)
    return binary.read_bytes(), labels, (asm, cfg, obj, binary, labels_path)


def decode_one(decoder, labels, packed, original, images):
    assert len(packed) <= MAX_PACKED
    first = packed[:FIRST_CAPACITY]
    second = packed[FIRST_CAPACITY:]
    first_range = (INPUT_FIRST, INPUT_FIRST + len(first))
    second_range = (INPUT_SECOND, INPUT_SECOND + len(second))
    assert first_range[1] <= INPUT_FIRST_END and second_range[1] <= INPUT_SECOND_END
    assert DESTINATION + len(original) <= INPUT_FIRST

    memory = Memory()
    component_before = {}
    component_spans = {}
    for name, image in images.items():
        address = EXPECTED_IMAGE_META[name][0]
        end = address + len(image)
        assert end <= 0x10000
        memory[address:end] = image
        component_spans[name] = (address, end)
        component_before[name] = bytes(memory[address:end])
    memory[DECODER_ORIGIN:DECODER_ORIGIN + len(decoder)] = decoder
    memory[first_range[0]:first_range[1]] = first
    if second:
        memory[second_range[0]:second_range[1]] = second
    def patch_word(label, value, offset=0):
        address = labels[label] + offset
        memory[address:address + 2] = value.to_bytes(2, "little")
    patch_word("PpLdLoad", INPUT_FIRST, 1)
    patch_word("PpLdStore", DESTINATION, 1)
    patch_word("PpLdRemain", len(original))
    assert first_range[1] <= 0xCD00 and first_range[0] >= 0xC43D
    assert not second or second_range[0] == 0xD880
    memory.input_addresses = set(range(*first_range)) | (set(range(*second_range)) if second else set())
    before = bytes(memory)
    memory.monitor = True

    cpu = NesMPU(memory=memory, pc=labels["PpLdDecode"])
    cpu.sp = 0xE0
    cpu.stPushWord(0x5FFE)
    low_sp = cpu.sp
    for steps in range(2_000_000):
        if cpu.pc == 0x5FFF:
            break
        low_sp = min(low_sp, cpu.sp)
        assert DECODER_ORIGIN <= cpu.pc < DECODER_ORIGIN + len(decoder), ("unmapped decode PC", hex(cpu.pc), steps)
        cpu.step()
    else:
        raise AssertionError("6502 decode exceeded instruction budget")

    output = bytes(memory[DESTINATION:DESTINATION + len(original)])
    assert output == original
    assert memory.unread_overwrite is None, memory.unread_overwrite
    assert memory.input_reads == memory.input_addresses, (
        len(memory.input_reads), len(memory.input_addresses),
        sorted(memory.input_addresses - memory.input_reads)[:8])
    assert cpu.sp == 0xE0
    for name, (address, end) in component_spans.items():
        assert bytes(memory[address:end]) == component_before[name], name

    decoder_span = set(range(DECODER_ORIGIN, DECODER_ORIGIN + len(decoder)))
    output_span = set(range(DESTINATION, DESTINATION + len(original)))
    stack_span = set(range(0x100 + low_sp + 1, 0x200))
    allowed = decoder_span | output_span | stack_span
    changed = {i for i, (old, new) in enumerate(zip(before, memory)) if old != new}
    assert changed <= allowed, sorted(changed - allowed)[:16]
    return dict(compressed_bytes=len(packed), compressed_sha256=sha256(packed).hexdigest(),
        input_first=[first_range[0], first_range[1]],
        input_second=[second_range[0], second_range[1]] if second else None,
        compressed_bytes_read=len(memory.input_reads), output_sha256=sha256(output).hexdigest(),
        output=[DESTINATION, DESTINATION + len(output)], cycles=cpu.processorCycles,
        steps=steps + 1, stack_low_water=f"${low_sp:02X}", stack_bytes_used=0xE0 - low_sp,
        component_images_preserved=True, unread_input_overwrite=False,
        other_writes_outside_destination_decoder_stack=0)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: study_sunny_component_archive_layout_1212.py OUTPUT.json")
    out = Path(sys.argv[1]).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    # Use the exact same explicit Downloads input path as the frozen source proof.
    rom = component_source.Source.ROM_PATH.read_bytes()
    rom_hash = sha256(rom).hexdigest()
    assert rom_hash == ROM_SHA
    assert sha256(Path(component_source.__file__).read_bytes()).hexdigest() == COMPONENT_SHA
    base_receipt_bytes = COMPONENT_RECEIPT.read_bytes()
    base_receipt = json.loads(base_receipt_bytes)
    assert base_receipt["passed"] and base_receipt["source_only"]
    p = component_source.component()
    images = p["images"]
    image_rows = []
    for name, (address, size, expected_hash) in EXPECTED_IMAGE_META.items():
        image = images[name]
        actual_hash = sha256(image).hexdigest()
        assert len(image) == size and actual_hash == expected_hash
        meta = base_receipt["images"][name]
        assert int(meta["PC"]) == address and meta["bytes"] == size and meta["SHA256"] == expected_hash
        image_rows.append(dict(name=name, address=f"${address:04X}", bytes=size, sha256=actual_hash))
    assert sum(len(v) for v in images.values()) == 3725
    decoder, labels, temporary = assemble_decoder(out.parent)
    try:
        assert labels["PpLdDecode"] == DECODER_ORIGIN and len(decoder) == 249
        assert DECODER_ORIGIN + len(decoder) <= DECODER_END_LIMIT
        assert max(end for start, end in ((a, a + len(image)) for a, image in
                   ((0xC000, images["SY_RAW"]), (0xC2A4, images["SY_HELPERS"]),
                    (0xCD17, images["SY_CORE"])))) == 0xD767
        bank_rows = []
        packed_total = 0
        for bank in BANKS:
            original = codec.prg_bank(rom, bank)
            packed = codec.encode(original)
            row = decode_one(decoder, labels, packed, original, images)
            row.update(bank=bank, uncompressed_bytes=len(original),
                       uncompressed_sha256=sha256(original).hexdigest())
            bank_rows.append(row)
            packed_total += len(packed)
        assert packed_total == 15014
        estimate = 3725 + packed_total + len(decoder) + DIRECTORY_BYTES
        result = dict(passed=True, ROM_SHA256=rom_hash,
            source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
            component_source_SHA256=COMPONENT_SHA,
            component_receipt_SHA256=sha256(base_receipt_bytes).hexdigest(),
            component_images=image_rows,
            decoder_source_SHA256=sha256(DECODER_SOURCE.read_bytes()).hexdigest(),
            decoder=dict(origin=f"${DECODER_ORIGIN:04X}", end_exclusive=f"${DECODER_ORIGIN + len(decoder):04X}",
                         max_end=f"${DECODER_END_LIMIT:04X}", bytes=len(decoder),
                         hop="when input pointer advances to $CD00, continue at $D880"),
            compressed_input=dict(first=[f"${INPUT_FIRST:04X}", f"${INPUT_FIRST_END:04X}"],
                                  first_capacity=FIRST_CAPACITY,
                                  second=[f"${INPUT_SECOND:04X}", f"${INPUT_SECOND_END:04X}"],
                                  second_capacity=SECOND_CAPACITY, total_capacity=MAX_PACKED),
            bank_rows=bank_rows, compressed_banks_bytes=packed_total,
            directory=dict(total_bytes=DIRECTORY_BYTES,
                layout="two-byte header; five six-byte rows (bank id, raw size, packed size, split size); component image offsets are fixed in the loader"),
            estimated_archive_bytes=estimate,
            thresholds=dict(celeste_13KiB_plus_six_blank_aliases_19456=estimate <= 19456,
                            remaining_margin=19456 - estimate,
                            all_banks_fit_fragment_capacity=all(r["compressed_bytes"] <= MAX_PACKED for r in bank_rows)),
            coexistence=dict(component_images_literal_and_preserved=True,
                source_and_decoder_gaps_untouched=True,
                plain_audio_shadow_state_untouched=True,
                NMI_music_coexistence_proven=False,
                component_ROM_WAM_or_allocator_grant=False),
            scope=dict(decoder_executed_6502=True, original_music_bank_bytes_roundtrip_exact=True,
                component_bytes_reconstructed_in_memory_from_frozen_source=True,
                no_component_or_archive_binary_written=True, ROM_modified=False,
                game_or_PPU_execution=False, mixer_not_emulated=True))
        out.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
        print(json.dumps(dict(passed=True, receipt=str(out), component_bytes=3725,
            compressed_bytes=packed_total, decoder_bytes=len(decoder), estimate_bytes=estimate,
            margin=19456 - estimate, output_bytes=out.stat().st_size), separators=(",", ":")), flush=True)
    finally:
        for path in temporary:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
