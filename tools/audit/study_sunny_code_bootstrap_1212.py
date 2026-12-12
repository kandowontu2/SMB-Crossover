"""In-memory assemble and prove the packed Sunny cold-code bootstrap."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/audit"))
sys.path.insert(0, str(ROOT / "tools/reference"))
import check_sunny_cold_public_1212 as cold_public
import component_sunny_native_1212 as native_component
import study_sunny_music_archive_codec_1212 as codec
from verify_native_relocation import NesMPU

ROM_SHA = "b9487289afa9a2f2023886f1e5ffb9b5a32d4fe786eeca3b77350c87ac3622d2"
COMPONENT_SHA = "35788ed2c66142222752297db5d2db58f4125010f29a2d05d49aabc95f723596"
PUBLIC_SHA = "6289eafa2055b220412d453e96b42d64086631875ede04182cfe65b7554e14a9"
COMPONENT_RECEIPT = ROOT / "build/sunny-native-component-1212/receipt.json"
PUBLIC_RECEIPT = ROOT / "build/sunny-cold-public-1212/receipt.json"
DECODER_ORIGIN = 0xD800
DECODER_END = 0xD900
INPUT_FIRST = 0xC43D
INPUT_FIRST_END = 0xCD00
INPUT_SECOND = 0xD900
INPUT_SECOND_END = 0xE000
FIRST_CAPACITY = INPUT_FIRST_END - INPUT_FIRST
SECOND_CAPACITY = INPUT_SECOND_END - INPUT_SECOND
BANKS = (10, 11, 12, 14, 33)
DIRECTORY_BYTES = 2 + 5 * 6 + 2 + 4 * 6


def decoder_assembly_source():
    """Return the source-equivalent decoder at D800 with its cold-image hop."""
    return r'''
.segment "SY_DECODER"
PpLdDecode:
 ldx #0
DecDictionary:
 jsr DecReadByte
 sta Dict,x
 inx
 cpx #16
 bne DecDictionary
 lda #0
 sta BitsLeft
DecLoop:
 lda PpLdRemain
 ora PpLdRemain+1
 beq DecDone
 jsr ReadBit
 bcs Match
 jsr ReadBit
 bcs Indexed
 ldx #8
 jsr ReadBits
 jmp Literal
Indexed:
 ldx #4
 jsr ReadBits
 lsr
 lsr
 lsr
 lsr
 tax
 lda Dict,x
Literal:
 jsr WriteByte
 jmp DecLoop
Match:
 ldx #8
 jsr ReadBits
 sta OffsetLo
 ldx #8
 jsr ReadBits
 pha
 and #15
 clc
 adc #3
 sta MatchLeft
 pla
 lsr
 lsr
 lsr
 lsr
 sta OffsetHi
 lda PpLdStore+1
 sec
 sbc OffsetLo
 sta Back+1
 lda PpLdStore+2
 sbc OffsetHi
 sta Back+2
Copy:
Back:
 lda $ffff
 inc Back+1
 bne CopyNext
 inc Back+2
CopyNext:
 jsr WriteByte
 dec MatchLeft
 bne Copy
 jmp DecLoop
DecDone:
 rts
ReadBits:
 jsr ReadBit
 ror Value
 dex
 bne ReadBits
 lda Value
 rts
ReadBit:
 lda BitsLeft
 bne BitsReady
 jsr DecReadByte
 sta Flags
 lda #8
 sta BitsLeft
BitsReady:
 dec BitsLeft
 lsr Flags
 rts
DecReadByte:
PpLdLoad:
 lda $ffff
 inc PpLdLoad+1
 bne ReadDone
 inc PpLdLoad+2
 pha
 lda PpLdLoad+2
 cmp #$cd
 bne ReadNoHop
 lda #$00
 sta PpLdLoad+1
 lda #$d9
 sta PpLdLoad+2
ReadNoHop:
 pla
ReadDone:
 rts
WriteByte:
PpLdStore:
 sta $ffff
 inc PpLdStore+1
 bne StoreNoCarry
 inc PpLdStore+2
StoreNoCarry:
 lda PpLdRemain
 bne RemainLow
 dec PpLdRemain+1
RemainLow:
 dec PpLdRemain
 rts
BitsLeft:
 .byte 0
Flags:
 .byte 0
Value:
 .byte 0
OffsetLo:
 .byte 0
OffsetHi:
 .byte 0
MatchLeft:
 .byte 0
PpLdRemain:
 .byte 0,0
Dict:
 .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
PpLdEnd:
'''


def build_decoder_image():
    """Pure helper: assemble one RAM image without writing files or invoking a compiler."""
    source = decoder_assembly_source()
    assembler = native_component.Mixer.Joint.Kirby.V1.assemble
    assembled = assembler(source, {"SY_DECODER": (DECODER_ORIGIN, DECODER_END - DECODER_ORIGIN)})
    image = assembled["images"]["SY_DECODER"]
    symbols = assembled["symbols"]
    assert symbols["PpLdDecode"] == DECODER_ORIGIN
    assert len(image) <= DECODER_END - DECODER_ORIGIN
    return image, symbols


class Memory(list):
    def __init__(self):
        super().__init__([0] * 65536)
        self.archive_addresses = set()
        self.archive_reads = set()
        self.unread_overwrite = None
        self.monitor = False
        self.write_addresses = set()

    def __getitem__(self, key):
        if isinstance(key, int):
            address = key & 0xFFFF
            if self.monitor and address in self.archive_addresses:
                self.archive_reads.add(address)
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        if isinstance(key, int):
            address = key & 0xFFFF
            if self.monitor:
                self.write_addresses.add(address)
            if self.monitor and address in self.archive_addresses and address not in self.archive_reads:
                self.unread_overwrite = address
        return super().__setitem__(key, value)


def logical_to_cpu(offset):
    if offset < FIRST_CAPACITY:
        return INPUT_FIRST + offset
    return INPUT_SECOND + offset - FIRST_CAPACITY


def memory_image(assembly_image, code_images, packed_rows, *, load_images):
    """Load a cold-zero RAM image with nonoverlapping joined compressed inputs."""
    memory = Memory()
    memory[DECODER_ORIGIN:DECODER_ORIGIN + len(assembly_image)] = assembly_image
    snapshots = {}
    ranges = {}
    for name, (address, image) in code_images.items():
        end = address + len(image)
        assert end <= 0x10000
        assert not (max(address, DECODER_ORIGIN) < min(end, DECODER_ORIGIN + len(assembly_image))), name
        if load_images:
            memory[address:end] = image
        snapshots[name] = bytes(image)
        ranges[name] = (address, end)

    blob = b"".join(row["packed"] for row in packed_rows)
    assert len(blob) <= FIRST_CAPACITY + SECOND_CAPACITY
    first = blob[:FIRST_CAPACITY]
    second = blob[FIRST_CAPACITY:]
    memory[INPUT_FIRST:INPUT_FIRST + len(first)] = first
    if second:
        memory[INPUT_SECOND:INPUT_SECOND + len(second)] = second
    archive_addresses = set(range(INPUT_FIRST, INPUT_FIRST + len(first)))
    archive_addresses.update(range(INPUT_SECOND, INPUT_SECOND + len(second)))
    memory.archive_addresses = archive_addresses
    return memory, snapshots, ranges, blob


def decode_image(memory, symbols, archive_offset, packed, original, destination):
    source = logical_to_cpu(archive_offset)
    source_end = archive_offset + len(packed)
    assert source_end <= FIRST_CAPACITY + SECOND_CAPACITY
    def patch_word(label, value, operand_offset=0):
        address = symbols[label] + operand_offset
        memory[address:address + 2] = value.to_bytes(2, "little")
    patch_word("PpLdLoad", source, 1)
    patch_word("PpLdStore", destination, 1)
    patch_word("PpLdRemain", len(original))
    consumed_before = len(memory.archive_reads)
    writes_before = set(memory.write_addresses)
    cpu = NesMPU(memory=memory, pc=symbols["PpLdDecode"])
    cpu.sp = 0xE0
    cpu.stPushWord(0x5FFE)
    low_sp = cpu.sp
    for steps in range(2_000_000):
        if cpu.pc == 0x5FFF:
            break
        low_sp = min(low_sp, cpu.sp)
        assert DECODER_ORIGIN <= cpu.pc < DECODER_END, ("decoder PC", hex(cpu.pc), steps)
        cpu.step()
    else:
        raise AssertionError("component image decode instruction bound exceeded")
    output = bytes(memory[destination:destination + len(original)])
    assert output == original
    expected_addresses = set(logical_to_cpu(off) for off in range(archive_offset, source_end))
    new_reads = memory.archive_reads - set(memory._reads_before) if hasattr(memory, "_reads_before") else None
    # Archive payloads are adjacent and decoded in order; the newly observed
    # address count must equal this image's packed length.
    assert len(memory.archive_reads) - consumed_before == len(packed), (
        len(memory.archive_reads), consumed_before, len(packed))
    assert expected_addresses <= memory.archive_reads
    assert memory.unread_overwrite is None, memory.unread_overwrite
    assert cpu.sp == 0xE0
    allowed = (set(range(DECODER_ORIGIN, DECODER_END)) |
               set(range(destination, destination + len(original))) |
               set(range(0x100 + low_sp + 1, 0x200)))
    assert (memory.write_addresses - writes_before) <= allowed
    return dict(source_cpu=f"${source:04X}", source_logical_offset=archive_offset,
        compressed_bytes=len(packed), compressed_bytes_consumed=len(expected_addresses),
        destination=[destination, destination + len(original)],
        output_sha256=sha256(output).hexdigest(), cycles=cpu.processorCycles,
        steps=steps + 1, stack_bytes_used=0xE0 - low_sp,
        crossed_fragment_hop=archive_offset < FIRST_CAPACITY < source_end)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: study_sunny_code_bootstrap_1212.py OUTPUT.json")
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    rom = native_component.Source.ROM_PATH.read_bytes()
    assert sha256(rom).hexdigest() == ROM_SHA
    assert sha256(Path(native_component.__file__).read_bytes()).hexdigest() == COMPONENT_SHA
    public_source_sha = sha256(Path(cold_public.__file__).read_bytes()).hexdigest()
    assert public_source_sha == "bc51310ffaed96f5d17f4a19d9452e78316e6069f67978d424a8179c8e2cb2d2"
    component_receipt_bytes = COMPONENT_RECEIPT.read_bytes()
    public_receipt_bytes = PUBLIC_RECEIPT.read_bytes()
    component_receipt = json.loads(component_receipt_bytes)
    public_receipt = json.loads(public_receipt_bytes)
    assert component_receipt["passed"] and public_receipt["passed"]
    code_images = cold_public.component()["images"]
    expected_meta = {
        "SY_RAW": (0xC000, 676, "dd75520f35359a68ab6d91cdf86f48cd1db06f2a223ef2791838fcdc98df794d"),
        "SY_HELPERS": (0xC2A4, 409, "2fe96d13b703690a161d0f204a0b10f1910a5966bdd9c9f5ca5c07ed6746340f"),
        "SY_CORE": (0xCD17, 2640, "ebc4eb5877db5ec5b7e0be3f0d5a9c4cb5dc6d981280782808950fc34eba89be"),
        "SY_PUBLIC": (0xD780, 123, PUBLIC_SHA),
    }
    placed_images = {}
    for name, (address, expected_size, expected_hash) in expected_meta.items():
        image = code_images[name]
        assert len(image) == expected_size and sha256(image).hexdigest() == expected_hash
        placed_images[name] = (address, image)
    assert sum(len(image) for _, image in placed_images.values()) == 3848
    decoder, symbols = build_decoder_image()

    packed_rows = []
    archive_offset = 0
    for name, (address, original) in placed_images.items():
        packed = codec.encode(original)
        packed_rows.append(dict(name=name, address=address, original=original,
                                packed=packed, archive_offset=archive_offset))
        archive_offset += len(packed)
    component_packed_bytes = archive_offset
    assert component_packed_bytes == 2815
    memory, snapshots, image_ranges, blob = memory_image(decoder, placed_images, packed_rows,
                                                          load_images=False)
    memory.monitor = True
    component_rows = []
    for row in packed_rows:
        assert bytes(memory[row["address"]:row["address"] + len(row["original"])]) == bytes(len(row["original"]))
        result = decode_image(memory, symbols, row["archive_offset"], row["packed"],
                              row["original"], row["address"])
        name = row["name"]
        start, end = image_ranges[name]
        assert bytes(memory[start:end]) == snapshots[name]
        result.update(name=name, raw_bytes=len(row["original"]),
                      compressed_sha256=sha256(row["packed"]).hexdigest(),
                      raw_sha256=sha256(row["original"]).hexdigest(),
                      component_image_preserved=True)
        component_rows.append(result)
    assert memory.archive_reads == memory.archive_addresses
    assert memory.unread_overwrite is None

    # Continue from the cold bootstrap result: score-bank loads replace the
    # consumed bootstrap archive while the four reconstructed images remain.
    music_memory, music_snapshots, music_ranges = memory, snapshots, image_ranges
    score_rows = []
    packed_music_total = 0
    for bank in BANKS:
        original = codec.prg_bank(rom, bank)
        packed = codec.encode(original)
        score_blob = packed
        first = score_blob[:FIRST_CAPACITY]
        second = score_blob[FIRST_CAPACITY:]
        music_memory[INPUT_FIRST:INPUT_FIRST + len(first)] = first
        if second:
            music_memory[INPUT_SECOND:INPUT_SECOND + len(second)] = second
        music_memory.archive_addresses = set(range(INPUT_FIRST, INPUT_FIRST + len(first)))
        music_memory.archive_addresses.update(range(INPUT_SECOND, INPUT_SECOND + len(second)))
        music_memory.archive_reads = set()
        music_memory.unread_overwrite = None
        music_memory.write_addresses = set()
        music_memory.monitor = True
        score = decode_image(music_memory, symbols, 0, packed, original, 0xA000)
        assert bytes(music_memory[0xA000:0xC000]) == original
        assert all(bytes(music_memory[a:b]) == music_snapshots[n]
                   for n, (a, b) in music_ranges.items())
        score.update(bank=bank, output_sha256=sha256(original).hexdigest(),
                     input_bytes_read=len(music_memory.archive_reads),
                     component_and_public_images_preserved=True)
        score_rows.append(score)
        packed_music_total += len(packed)

    component_directory_bytes = 2 + 4 * 6
    music_directory_bytes = 2 + 5 * 6
    directory_total = component_directory_bytes + music_directory_bytes
    estimate = component_packed_bytes + packed_music_total + len(decoder) + directory_total
    assert packed_music_total == 15014
    assert estimate == 18136
    result = dict(passed=True, ROM_SHA256=ROM_SHA,
        source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        component_source_SHA256=COMPONENT_SHA, public_source_SHA256=public_source_sha,
        component_receipt_SHA256=sha256(component_receipt_bytes).hexdigest(),
        public_receipt_SHA256=sha256(public_receipt_bytes).hexdigest(),
        assembly_helper=dict(pure_in_memory=True, producer_side_effects_on_import=False,
            image_bytes=len(decoder), image_origin=f"${DECODER_ORIGIN:04X}",
            image_end_exclusive=f"${DECODER_ORIGIN + len(decoder):04X}",
            fits_before_input_fragment=True),
        input_layout=dict(first=[f"${INPUT_FIRST:04X}", f"${INPUT_FIRST_END:04X}", FIRST_CAPACITY],
            second=[f"${INPUT_SECOND:04X}", f"${INPUT_SECOND_END:04X}", SECOND_CAPACITY],
            hop="$CD00->$D900", total_capacity=FIRST_CAPACITY + SECOND_CAPACITY),
        cold_zero_component_bootstrap=dict(placed_component_images=[dict(name=n,
            destination=f"${a:04X}", bytes=len(b), raw_sha256=sha256(b).hexdigest())
            for n,(a,b) in placed_images.items()], compressed_bytes=component_packed_bytes,
            archive_bytes_read=len(memory.archive_reads), archive_bytes_expected=len(blob),
            all_archive_bytes_consumed=memory.archive_reads == memory.archive_addresses,
            overwritten_unread_source_bytes=memory.unread_overwrite,
            decoder_preserved=True, results=component_rows),
        music_score_load_after_bootstrap=dict(compressed_bank_bytes=packed_music_total,
            banks=score_rows, all_banks_fit_fragments=all(len(codec.encode(codec.prg_bank(rom,b))) <= FIRST_CAPACITY + SECOND_CAPACITY for b in BANKS)),
        archive_layout=dict(component_packed_bytes=component_packed_bytes,
            score_packed_bytes=packed_music_total, decoder_bytes=len(decoder),
            component_directory_bytes=component_directory_bytes,
            score_directory_bytes=music_directory_bytes, directory_bytes=directory_total,
            aggregate_bytes=estimate, raw_component_bytes=3848,
            component_encoder_savings=3848-component_packed_bytes,
            candidate_budget=19456, margin=19456-estimate,
            excludes_bootstrap_loader_and_runtime_lifecycle_costs=True),
        bounds=dict(cold_RAM_initialized_zero=True,
            component_and_public_images_byte_exact_before_score_load=True,
            all_compressed_source_bytes_read=True,
            writes_limited_to_destination_decoder_and_stack=True,
            NMI_coexistence_not_tested=True, ROM_modified=False,
            ROM_or_compressed_archive_written=False, game_or_PPU_execution=False,
            mixer_not_emulated=True))
    out.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, receipt=str(out), decoder_bytes=len(decoder),
        bootstrap_packed=component_packed_bytes, score_packed=packed_music_total,
        aggregate=estimate, margin=19456-estimate, output_bytes=out.stat().st_size), separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
