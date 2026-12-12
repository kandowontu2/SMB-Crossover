"""Bounded lossless archive sizing and assembled 6502 decode proof for Sunny."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import shutil
import subprocess
import sys

from verify_native_relocation import NesMPU

ROOT = Path(__file__).resolve().parents[2]
ROM = Path(r"C:\Users\kando\Downloads\sunny_rc_1_0_2026_04_26.nes")
ROM_SHA = "b9487289afa9a2f2023886f1e5ffb9b5a32d4fe786eeca3b77350c87ac3622d2"
DECODER_SOURCE = ROOT / "tools/reference/prince_lzdict_decoder_1102_v9.s"
REFERENCE_ENCODER = ROOT / "tools/audit/measure_prince_lzdict_1102_v9.py"
CC65 = ROOT / "tools/Windows/cc65/bin"
BANKS = (10, 11, 12, 14, 33)
BANK_SIZE = 8192
DRIVER_BANK = 61
DRIVER_START = 0xAD17
DRIVER_END_EXCLUSIVE = 0xB9A4
DECODER_ORIGIN = 0xD9A4
DECODER_END_LIMIT = 0xDD00
SOURCE_FIRST_CAPACITY = 0x0D00  # $C000..$CCFF
SOURCE_SECOND = 0xDD00          # remaining bytes at $DD00..$DFFF
DESTINATION = 0xA000
SPLIT_STORAGE_LIMIT = 0x1000
DIRECTORY_HEADER_BYTES = 2
DIRECTORY_ENTRY_BYTES = 6


def encode(data):
    """Pure copy of the v9 encoder; no recovery/build imports."""
    positions = defaultdict(list)
    matches = []
    for i in range(len(data)):
        best = (0, 0)
        for at in reversed(positions[data[i:i + 3]]):
            distance = i - at
            if distance > 4095:
                break
            n = 0
            while n < 18 and i + n < len(data) and data[at + n] == data[i + n]:
                n += 1
            if n > best[0]:
                best = (n, distance)
            if n == 18:
                break
        matches.append(best)
        positions[data[i:i + 3]].append(i)

    dictionary = [value for value, _ in Counter(data).most_common(16)]
    dictionary += list(range(256))[:16 - len(dictionary)]
    for iteration in range(3):
        lookup = {value: i for i, value in enumerate(dictionary)}
        n = len(data)
        cost = [0] * (n + 1)
        choice = [1] * n
        for i in range(n - 1, -1, -1):
            best_cost = (6 if data[i] in lookup else 10) + cost[i + 1]
            step = 1
            for size in range(3, matches[i][0] + 1):
                candidate = 17 + cost[i + size]
                if candidate < best_cost:
                    best_cost, step = candidate, size
            cost[i], choice[i] = best_cost, step
        literals = Counter()
        i = 0
        while i < n:
            size = choice[i]
            if size == 1:
                literals[data[i]] += 1
            i += size
        if iteration < 2:
            dictionary = [value for value, _ in literals.most_common(16)]
            dictionary += list(range(16 - len(dictionary)))

    bits = []
    def emit(value, count):
        bits.extend((value >> bit) & 1 for bit in range(count))

    i = 0
    while i < n:
        size = choice[i]
        if size == 1:
            emit(0, 1)
            value = data[i]
            if value in lookup:
                emit(1, 1)
                emit(lookup[value], 4)
            else:
                emit(0, 1)
                emit(value, 8)
        else:
            distance = matches[i][1]
            emit(1, 1)
            emit(distance & 255, 8)
            emit(((distance >> 8) << 4) | (size - 3), 8)
        i += size
    assert len(bits) == cost[0]
    packed = bytearray(dictionary)
    for start in range(0, len(bits), 8):
        packed.append(sum(value << bit for bit, value in enumerate(bits[start:start + 8])))
    return bytes(packed)


def prg_bank(raw, bank):
    start = 16 + bank * BANK_SIZE
    end = start + BANK_SIZE
    assert end <= 16 + raw[4] * 16384
    return raw[start:end]


class TrackedMemory(list):
    def __init__(self):
        super().__init__([0x5A] * 65536)
        self.source_addresses = set()
        self.source_seen = set()
        self.unread_overwrite = None
        self.watch = False

    def __getitem__(self, key):
        if isinstance(key, int):
            addr = key & 0xFFFF
            if self.watch and addr in self.source_addresses:
                self.source_seen.add(addr)
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        if isinstance(key, int):
            addr = key & 0xFFFF
            if self.watch and addr in self.source_addresses and addr not in self.source_seen:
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
 lda #$dd
 sta PpLdLoad+2
:"""
    assert source.count(old) == 1
    patched_source = source.replace(old, new)
    asm = output / "sunny_decoder.s"
    cfg = output / "sunny_decoder.cfg"
    obj = output / "sunny_decoder.o"
    binary = output / "sunny_decoder.bin"
    labels_path = output / "sunny_decoder.lbl"
    asm.write_text(patched_source, encoding="ascii")
    cfg.write_text(
        f"MEMORY {{ M: start = ${DECODER_ORIGIN:04X}, size = ${DECODER_END_LIMIT - DECODER_ORIGIN:04X}, file = %O; }}\n"
        "SEGMENTS { DECODER: load = M, type = ro; }\n", encoding="ascii")
    ca65, ld65 = CC65 / "ca65.exe", CC65 / "ld65.exe"
    for command in ([ca65, asm, "-o", obj],
                    [ld65, "-C", cfg, obj, "-o", binary, "-Ln", labels_path]):
        run = subprocess.run(list(map(str, command)), cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        assert run.returncode == 0, run.stderr[-2000:]
    labels = {}
    for line in labels_path.read_text(encoding="ascii").splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0] == "al":
            labels[fields[2].lstrip(".")] = int(fields[1], 16)
    return binary.read_bytes(), labels, (asm, cfg, obj, binary, labels_path)


def roundtrip(decoder, labels, packed, original):
    assert len(packed) <= SPLIT_STORAGE_LIMIT
    first = packed[:SOURCE_FIRST_CAPACITY]
    second = packed[SOURCE_FIRST_CAPACITY:]
    source_addrs = list(range(0xC000, 0xC000 + len(first)))
    source_addrs += list(range(SOURCE_SECOND, SOURCE_SECOND + len(second)))
    assert len(source_addrs) == len(packed)
    assert DESTINATION + len(original) <= 0xC000

    memory = TrackedMemory()
    memory[DECODER_ORIGIN:DECODER_ORIGIN + len(decoder)] = decoder
    memory[0xC000:0xC000 + len(first)] = first
    memory[SOURCE_SECOND:SOURCE_SECOND + len(second)] = second
    memory.source_addresses = set(source_addrs)
    def patch_word(label, value, offset=0):
        at = labels[label] + offset
        memory[at:at + 2] = value.to_bytes(2, "little")
    patch_word("PpLdLoad", 0xC000, 1)
    patch_word("PpLdStore", DESTINATION, 1)
    patch_word("PpLdRemain", len(original))
    before = bytes(memory)
    memory.watch = True
    cpu = NesMPU(memory=memory, pc=labels["PpLdDecode"])
    cpu.sp = 0xE0
    cpu.stPushWord(0x5FFE)
    low_sp = cpu.sp
    for steps in range(2_000_000):
        if cpu.pc == 0x5FFF:
            break
        low_sp = min(low_sp, cpu.sp)
        assert DECODER_ORIGIN <= cpu.pc < DECODER_ORIGIN + len(decoder), ("execute-unmapped", hex(cpu.pc), steps)
        cpu.step()
    else:
        raise AssertionError("decoder instruction bound exceeded")

    decoded = bytes(memory[DESTINATION:DESTINATION + len(original)])
    assert decoded == original
    assert memory.unread_overwrite is None, memory.unread_overwrite
    assert memory.source_seen == memory.source_addresses, (
        len(memory.source_seen), len(memory.source_addresses),
        sorted(memory.source_addresses - memory.source_seen)[:8])
    assert cpu.sp == 0xE0
    write_allowed = (set(range(DECODER_ORIGIN, DECODER_ORIGIN + len(decoder))) |
                     set(range(DESTINATION, DESTINATION + len(original))) |
                     set(range(0x100 + low_sp + 1, 0x200)))
    changed = {i for i, (a, b) in enumerate(zip(before, memory)) if a != b}
    assert changed <= write_allowed, sorted(changed - write_allowed)[:16]
    return dict(compressed_bytes=len(packed), compressed_sha256=sha256(packed).hexdigest(),
        destination=[DESTINATION, DESTINATION + len(original)],
        compressed_input_ranges=[[0xC000, 0xC000 + len(first)],
                                 [SOURCE_SECOND, SOURCE_SECOND + len(second)] if second else None],
        all_compressed_bytes_read=len(memory.source_seen),
        output_sha256=sha256(decoded).hexdigest(),
        cycles=cpu.processorCycles, steps=steps + 1,
        stack_low_water=f"${low_sp:02X}", stack_bytes_used=0xE0 - low_sp,
        unread_input_overwrite=False, caller_writes_outside_destination_decoder_stack=0)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: study_sunny_music_archive_codec_1212.py OUTPUT.json")
    raw = ROM.read_bytes()
    digest = sha256(raw).hexdigest()
    assert digest == ROM_SHA and raw[:4] == b"NES\x1a" and raw[4] == 32
    assert len(prg_bank(raw, DRIVER_BANK)) == BANK_SIZE
    driver = prg_bank(raw, DRIVER_BANK)[DRIVER_START - 0xA000:DRIVER_END_EXCLUSIVE - 0xA000]
    assert len(driver) == 3213
    out = Path(sys.argv[1]).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    decoder, labels, temporary = assemble_decoder(out.parent)
    try:
        assert decoder and labels["PpLdDecode"] == DECODER_ORIGIN
        assert DECODER_ORIGIN + len(decoder) <= DECODER_END_LIMIT
        rows = []
        all_packed = 0
        for bank in BANKS:
            original = prg_bank(raw, bank)
            packed = encode(original)
            row = roundtrip(decoder, labels, packed, original)
            row.update(bank=bank, uncompressed_bytes=len(original),
                       uncompressed_sha256=sha256(original).hexdigest())
            rows.append(row)
            all_packed += len(packed)

        directory_bytes = DIRECTORY_HEADER_BYTES + len(BANKS) * DIRECTORY_ENTRY_BYTES
        total = len(driver) + all_packed + len(decoder) + directory_bytes
        result = dict(passed=True, ROM_SHA256=digest,
            source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
            encoder_reference_SHA256=sha256(REFERENCE_ENCODER.read_bytes()).hexdigest(),
            decoder_source_SHA256=sha256(DECODER_SOURCE.read_bytes()).hexdigest(),
            decoder_assembly_patch="change original split read hop from $DC00->$C200 to $CD00->$DD00",
            decoder=dict(origin=f"${DECODER_ORIGIN:04X}", end_exclusive=f"${DECODER_ORIGIN + len(decoder):04X}",
                         bytes=len(decoder), max_end=f"${DECODER_END_LIMIT:04X}", labels={k: f"${v:04X}" for k,v in labels.items()}),
            raw_audio_driver=dict(bank=DRIVER_BANK, source_start=f"${DRIVER_START:04X}",
                                  source_end_exclusive=f"${DRIVER_END_EXCLUSIVE:04X}", bytes=len(driver),
                                  sha256=sha256(driver).hexdigest()),
            bank_rows=rows, compressed_banks_bytes=all_packed,
            directory=dict(header_bytes=DIRECTORY_HEADER_BYTES,
                           entry_bytes_each=DIRECTORY_ENTRY_BYTES, entries=len(BANKS),
                           total_bytes=directory_bytes,
                           assumed_entry_fields="bank id, uncompressed length, compressed length, split length"),
            estimated_archive_bytes=total,
            thresholds=dict(celeste_candidate_13312=total <= 13312,
                            plus_blank_alias_candidates_22528=total <= 22528,
                            source_limit_each_bank_4096=all(r["compressed_bytes"] <= SPLIT_STORAGE_LIMIT for r in rows)),
            layout=dict(output_window="A000..BFFF", input_first="C000..CCFF",
                        input_second="DD00..DFFF", input_max_bytes=SPLIT_STORAGE_LIMIT,
                        decoder="D9A4..DCFF", driver_raw_core_bytes=3213,
                        raw_core_in_total=True),
            scope=dict(decoder_executed_6502=True, ROM_modified=False, ROM_copied=False,
                       game_or_PPU_execution=False, mixer_not_emulated=True,
                       compressed_bank_bytes_generated_in_memory=True,
                       compressed_archive_file_written=False,
                       writes_allowed_only_to_decoder_output_and_stack=True))
        out.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
        print(json.dumps(dict(passed=True, receipt=str(out), compressed_bytes=all_packed,
                              decoder_bytes=len(decoder), archive_estimate_bytes=total,
                              per_bank={str(r['bank']): r['compressed_bytes'] for r in rows},
                              output_bytes=out.stat().st_size), separators=(",", ":")), flush=True)
    finally:
        for path in temporary:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
