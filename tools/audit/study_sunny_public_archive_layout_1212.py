"""Strict 6502 cold-public + Sunny native component + music decode layout."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import subprocess

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/audit"))
sys.path.insert(0, str(ROOT / "tools/reference"))
import check_sunny_cold_public_1212 as cold_public
import component_sunny_native_1212 as native_component
import study_sunny_music_archive_codec_1212 as codec
from verify_native_relocation import NesMPU

ROM_SHA = "b9487289afa9a2f2023886f1e5ffb9b5a32d4fe786eeca3b77350c87ac3622d2"
COMPONENT_SHA = "35788ed2c66142222752297db5d2db58f4125010f29a2d05d49aabc95f723596"
COLD_PUBLIC_SOURCE_SHA = "bc51310ffaed96f5d17f4a19d9452e78316e6069f67978d424a8179c8e2cb2d2"
COMPONENT_RECEIPT = ROOT / "build/sunny-native-component-1212/receipt.json"
COLD_PUBLIC_RECEIPT = ROOT / "build/sunny-cold-public-1212/receipt.json"
DECODER_SOURCE = ROOT / "tools/reference/prince_lzdict_decoder_1102_v9.s"
CC65 = ROOT / "tools/Windows/cc65/bin"
BANKS = (10, 11, 12, 14, 33)
DECODER_ORIGIN = 0xD800
DECODER_END_LIMIT = 0xD900
DESTINATION = 0xA000
INPUT_FIRST = 0xC43D
INPUT_FIRST_END = 0xCD00
INPUT_SECOND = 0xD900
INPUT_SECOND_END = 0xE000
FIRST_CAPACITY = INPUT_FIRST_END - INPUT_FIRST
SECOND_CAPACITY = INPUT_SECOND_END - INPUT_SECOND
MAX_PACKED = FIRST_CAPACITY + SECOND_CAPACITY
DIRECTORY_BYTES = 32
BASE_IMAGE_META = {
    "SY_RAW": (0xC000, 676, "dd75520f35359a68ab6d91cdf86f48cd1db06f2a223ef2791838fcdc98df794d"),
    "SY_HELPERS": (0xC2A4, 409, "2fe96d13b703690a161d0f204a0b10f1910a5966bdd9c9f5ca5c07ed6746340f"),
    "SY_CORE": (0xCD17, 2640, "ebc4eb5877db5ec5b7e0be3f0d5a9c4cb5dc6d981280782808950fc34eba89be"),
}
PUBLIC_META = (0xD780, 123, "6289eafa2055b220412d453e96b42d64086631875ede04182cfe65b7554e14a9")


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
 lda #0
 sta PpLdLoad+1
 lda #$d9
 sta PpLdLoad+2
:"""
    assert source.count(old) == 1
    asm = output / "sunny_public_decoder.s"
    cfg = output / "sunny_public_decoder.cfg"
    obj = output / "sunny_public_decoder.o"
    binary = output / "sunny_public_decoder.bin"
    labels_path = output / "sunny_public_decoder.lbl"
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
    snapshots = {}
    spans = {}
    for name, (address, image) in images.items():
        end = address + len(image)
        memory[address:end] = image
        spans[name] = (address, end)
        snapshots[name] = bytes(memory[address:end])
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
        assert DECODER_ORIGIN <= cpu.pc < DECODER_ORIGIN + len(decoder), ("decode PC", hex(cpu.pc), steps)
        cpu.step()
    else:
        raise AssertionError("6502 decoder instruction bound exceeded")
    output = bytes(memory[DESTINATION:DESTINATION + len(original)])
    assert output == original
    assert memory.unread_overwrite is None
    assert memory.input_reads == memory.input_addresses, (
        len(memory.input_reads), len(memory.input_addresses),
        sorted(memory.input_addresses - memory.input_reads)[:8])
    assert cpu.sp == 0xE0
    for name, (address, end) in spans.items():
        assert bytes(memory[address:end]) == snapshots[name], name
    allowed = (set(range(DECODER_ORIGIN, DECODER_ORIGIN + len(decoder))) |
               set(range(DESTINATION, DESTINATION + len(original))) |
               set(range(0x100 + low_sp + 1, 0x200)))
    changed = {i for i, (old, new) in enumerate(zip(before, memory)) if old != new}
    assert changed <= allowed, sorted(changed - allowed)[:16]
    return dict(compressed_bytes=len(packed), compressed_sha256=sha256(packed).hexdigest(),
        input_first=[first_range[0], first_range[1]],
        input_second=[second_range[0], second_range[1]] if second else None,
        compressed_bytes_read=len(memory.input_reads), output_sha256=sha256(output).hexdigest(),
        component_and_public_images_preserved=True, unread_input_overwrite=False,
        writes_outside_output_decoder_stack=0, cycles=cpu.processorCycles, steps=steps + 1,
        stack_low_water=f"${low_sp:02X}", stack_bytes_used=0xE0 - low_sp)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: study_sunny_public_archive_layout_1212.py OUTPUT.json")
    out = Path(sys.argv[1]).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    rom = native_component.Source.ROM_PATH.read_bytes()
    rom_hash = sha256(rom).hexdigest()
    assert rom_hash == ROM_SHA
    component_source_hash = sha256(Path(native_component.__file__).read_bytes()).hexdigest()
    public_source_hash = sha256(Path(cold_public.__file__).read_bytes()).hexdigest()
    assert component_source_hash == COMPONENT_SHA and public_source_hash == COLD_PUBLIC_SOURCE_SHA
    component_receipt_bytes = COMPONENT_RECEIPT.read_bytes()
    public_receipt_bytes = COLD_PUBLIC_RECEIPT.read_bytes()
    component_receipt = json.loads(component_receipt_bytes)
    public_receipt = json.loads(public_receipt_bytes)
    assert component_receipt["passed"] and public_receipt["passed"]
    assert public_receipt["public_code_bytes"] == PUBLIC_META[1]
    assert public_receipt["public_code_SHA256"] == PUBLIC_META[2]

    images = cold_public.component()["images"]
    image_rows = []
    image_addresses = {}
    for name, (address, size, expected_hash) in BASE_IMAGE_META.items():
        image = images[name]
        assert len(image) == size and sha256(image).hexdigest() == expected_hash
        meta = component_receipt["images"][name]
        assert (meta["PC"], meta["bytes"], meta["SHA256"]) == (address, size, expected_hash)
        image_addresses[name] = (address, image)
        image_rows.append(dict(name=name, address=f"${address:04X}", bytes=size, sha256=expected_hash))
    public_address, public_size, public_hash = PUBLIC_META
    public_image = images["SY_PUBLIC"]
    assert len(public_image) == public_size and sha256(public_image).hexdigest() == public_hash
    image_addresses["SY_PUBLIC"] = (public_address, public_image)
    image_rows.append(dict(name="SY_PUBLIC", address=f"${public_address:04X}",
                           bytes=public_size, sha256=public_hash))
    total_component_bytes = sum(len(image) for _, image in image_addresses.values())
    assert total_component_bytes == 3848

    decoder, labels, temporary = assemble_decoder(out.parent)
    try:
        assert labels["PpLdDecode"] == DECODER_ORIGIN and len(decoder) == 249
        assert DECODER_ORIGIN + len(decoder) == 0xD8F9 <= DECODER_END_LIMIT
        rows = []
        compressed_total = 0
        for bank in BANKS:
            original = codec.prg_bank(rom, bank)
            packed = codec.encode(original)
            row = decode_one(decoder, labels, packed, original, image_addresses)
            row.update(bank=bank, uncompressed_bytes=len(original),
                       uncompressed_sha256=sha256(original).hexdigest())
            rows.append(row)
            compressed_total += len(packed)
        assert compressed_total == 15014

        component_compression = []
        compressed_component_total = 0
        for name, (address, image) in image_addresses.items():
            packed = codec.encode(image)
            compressed_component_total += len(packed)
            component_compression.append(dict(name=name, raw_bytes=len(image),
                compressed_bytes=len(packed), saved_bytes=len(image) - len(packed),
                raw_sha256=sha256(image).hexdigest(), compressed_sha256=sha256(packed).hexdigest()))
        directory_extra = 32
        full_raw_component_estimate = total_component_bytes + compressed_total + len(decoder) + directory_extra
        compressed_component_estimate = compressed_component_total + compressed_total + len(decoder) + directory_extra
        result = dict(passed=True, ROM_SHA256=rom_hash,
            source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
            component_source_SHA256=component_source_hash,
            cold_public_source_SHA256=public_source_hash,
            component_receipt_SHA256=sha256(component_receipt_bytes).hexdigest(),
            cold_public_receipt_SHA256=sha256(public_receipt_bytes).hexdigest(),
            component_images=image_rows, component_bytes=total_component_bytes,
            decoder=dict(origin=f"${DECODER_ORIGIN:04X}", end_exclusive=f"${DECODER_ORIGIN + len(decoder):04X}",
                bytes=len(decoder), max_end=f"${DECODER_END_LIMIT:04X}",
                input_hop="$CD00→$D900"),
            compressed_input=dict(first=[f"${INPUT_FIRST:04X}", f"${INPUT_FIRST_END:04X}", FIRST_CAPACITY],
                second=[f"${INPUT_SECOND:04X}", f"${INPUT_SECOND_END:04X}", SECOND_CAPACITY],
                total_capacity=MAX_PACKED),
            music_banks=rows, compressed_music_bytes=compressed_total,
            component_compression=dict(per_image=component_compression,
                raw_component_bytes=total_component_bytes,
                compressed_component_bytes=compressed_component_total,
                measured_savings=total_component_bytes - compressed_component_total,
                runtime_component_decompression_proven=False),
            directory=dict(bytes=directory_extra,
                meaning="two-byte header and five fixed-layout six-byte music-bank rows; component image slots are fixed loader constants"),
            archive_estimates=dict(component_and_public_literal=full_raw_component_estimate,
                component_and_public_compressed_payload_only=compressed_component_estimate,
                candidate_budget=19456,
                literal_component_margin=19456 - full_raw_component_estimate,
                compressed_component_margin=19456 - compressed_component_estimate,
                compressed_component_saving_ignores_any_extra_bootstrap_directory_or_loader_bytes=True),
            bounds=dict(all_music_banks_fit=(max(len(codec.encode(codec.prg_bank(rom,b))) for b in BANKS) <= MAX_PACKED),
                component_and_public_images_preserved_during_music_decode=True,
                source_and_decoder_gaps_untouched=True, audio_shadow_state_untouched=True,
                decoder_writes_outside_output_decoder_stack=0, NMI_music_coexistence_proven=False,
                component_allocation_or_ROMWAM_grant=False),
            scope=dict(strict_6502_decode=True, source_ROM_modified=False,
                archived_binary_written=False, game_or_PPU_execution=False,
                mixer_not_emulated=True, source_ROM_copied=False))
        out.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
        print(json.dumps(dict(passed=True, receipt=str(out), music_compressed=compressed_total,
            component_raw=total_component_bytes, component_compressed=compressed_component_total,
            literal_estimate=full_raw_component_estimate,
            compressed_payload_estimate=compressed_component_estimate,
            output_bytes=out.stat().st_size), separators=(",", ":")), flush=True)
    finally:
        for path in temporary:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
