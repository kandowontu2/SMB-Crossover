"""Expand Sunny FamiTone2 song data and static code closure from the ROM."""
from collections import defaultdict, deque
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parents[2]
ROM_PATH = Path(r"C:\Users\kando\Downloads\sunny_rc_1_0_2026_04_26.nes")
EXPECTED_ROM_SHA = "b9487289afa9a2f2023886f1e5ffb9b5a32d4fe786eeca3b77350c87ac3622d2"
NATIVE_API = ROOT / "build/sunny-music-api-1212/receipt.json"
NATIVE_EXEC = ROOT / "build/sunny-native-driver-1212/receipt.json"
CUE_BANKS = (12, 12, 12, 11, 11, 11, 10, 10, 10, 14, 14, 14, 14, 33)
CUE_INDEX = (0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 3, 0)
BRANCHES = {"BCC", "BCS", "BEQ", "BMI", "BNE", "BPL", "BVC", "BVS"}
ROM_WINDOWS = ((0x8000, 0xA000), (0xA000, 0xC000),
               (0xC000, 0xE000), (0xE000, 0x10000))


def bank_for(address, data_bank=None):
    if 0x8000 <= address < 0xA000:
        return data_bank
    if 0xA000 <= address < 0xC000:
        return 61
    if 0xC000 <= address < 0xE000:
        return 62
    if 0xE000 <= address < 0x10000:
        return 63
    return None


def read_rom(raw, address, data_bank=None):
    bank = bank_for(address, data_bank)
    assert bank is not None, (hex(address), data_bank)
    offset = 16 + bank * 8192 + (address & 0x1FFF)
    assert offset + 1 <= len(raw), (bank, hex(address), len(raw))
    return raw[offset], bank


def compress(values):
    ordered = sorted(values)
    if not ordered:
        return []
    out = []
    start = prior = ordered[0]
    for value in ordered[1:]:
        if value != prior + 1:
            out.append(dict(start=f"{start:04X}", end=f"{prior:04X}", bytes=prior-start+1))
            start = value
        prior = value
    out.append(dict(start=f"{start:04X}", end=f"{prior:04X}", bytes=prior-start+1))
    return out


def static_stream(raw, bank, start, channel):
    """Expand FamiTone2 note, repeat, speed, loop, and one-level ref tokens."""
    cursor = start
    reference = None
    seen = set()
    addresses = set()
    instrument_ids = {0} if channel < 4 else set()
    sample_ids = set()
    loop_targets = set()
    ref_targets = set()
    nested_refs = 0
    steps = 0
    while steps < 250000:
        steps += 1
        state = (cursor, reference)
        if state in seen:
            break
        seen.add(state)
        value, physical = read_rom(raw, cursor, bank)
        assert physical == bank, (bank, hex(cursor), physical)
        addresses.add(cursor)
        row = False
        if value < 0x80:
            if channel == 4 and value:
                sample_ids.add(value >> 1)
            cursor = (cursor + 1) & 0xFFFF
            row = True
        else:
            command = value & 0x7F
            if not (command & 1):
                if channel < 4:
                    instrument_ids.add(command >> 1)
                cursor = (cursor + 1) & 0xFFFF
                continue
            code = command >> 1
            if code < 0x3D:
                cursor = (cursor + 1) & 0xFFFF
                row = True
            elif code == 0x3D:
                addresses.add(cursor + 1)
                cursor = (cursor + 2) & 0xFFFF
                continue
            elif code == 0x3E:
                addresses.update((cursor + 1, cursor + 2))
                lo, _ = read_rom(raw, cursor + 1, bank)
                hi, _ = read_rom(raw, cursor + 2, bank)
                cursor = lo | (hi << 8)
                loop_targets.add(cursor)
                continue
            else:
                if reference is not None:
                    nested_refs += 1
                addresses.update((cursor + 1, cursor + 2, cursor + 3))
                length, _ = read_rom(raw, cursor + 1, bank)
                lo, _ = read_rom(raw, cursor + 2, bank)
                hi, _ = read_rom(raw, cursor + 3, bank)
                target = lo | (hi << 8)
                ref_targets.add(target)
                reference = ((cursor + 4) & 0xFFFF, length)
                cursor = target
                continue
        if row and reference is not None:
            return_address, rows_left = reference
            rows_left -= 1
            if rows_left <= 0:
                reference = None
                cursor = return_address
            else:
                reference = (return_address, rows_left)
    else:
        raise AssertionError((bank, hex(start), hex(cursor), steps))
    assert nested_refs == 0, (bank, hex(start), nested_refs)
    return dict(addresses=addresses, instruments=instrument_ids, samples=sample_ids,
                loops=loop_targets, references=ref_targets, steps=steps,
                nested_references=nested_refs)


def expand_song_data(raw):
    all_reads = defaultdict(set)
    bank_rows = {}
    cue_rows = []
    for cue, (bank, index) in enumerate(zip(CUE_BANKS, CUE_INDEX)):
        count, _ = read_rom(raw, 0x8000, bank)
        assert index < count
        header = 0x8005 + 14 * index
        header_values = [read_rom(raw, header + i, bank)[0] for i in range(14)]
        channel_ptrs = [header_values[i] | (header_values[i+1] << 8)
                        for i in range(0, 10, 2)]
        stream_results = [static_stream(raw, bank, ptr, ch)
                          for ch, ptr in enumerate(channel_ptrs)]
        track_reads = set(range(0x8000, 0x8005)) | set(range(header, header + 14))
        instruments = {0}
        samples = set()
        for ch, stream in enumerate(stream_results):
            track_reads |= stream["addresses"]
            instruments |= stream["instruments"]
            samples |= stream["samples"]
        for address in track_reads:
            physical = bank_for(address, bank)
            assert physical is not None
            all_reads[physical].add(address)

        instrument_table = (read_rom(raw, 0x8001, bank)[0]
                            | (read_rom(raw, 0x8002, bank)[0] << 8))
        sample_table = (read_rom(raw, 0x8003, bank)[0]
                        | (read_rom(raw, 0x8004, bank)[0] << 8))
        instrument_reads = set()
        envelope_reads = defaultdict(set)
        instrument_rows = []
        for instrument in sorted(instruments):
            entry = (instrument_table + instrument * 2) & 0xFFFF
            lo, _ = read_rom(raw, entry, bank)
            hi, _ = read_rom(raw, (entry + 1) & 0xFFFF, bank)
            instrument_reads.update((entry, (entry + 1) & 0xFFFF))
            envelope = lo | (hi << 8)
            ptr = envelope
            envelope_length = 0
            for envelope_length in range(1, 257):
                value, physical = read_rom(raw, ptr, bank)
                envelope_reads[physical].add(ptr)
                if value == 0:
                    next_address = (ptr + 1) & 0xFFFF
                    _, next_bank = read_rom(raw, next_address, bank)
                    envelope_reads[next_bank].add(next_address)
                    break
                ptr = (ptr + 1) & 0xFFFF
            else:
                raise AssertionError((bank, instrument, hex(envelope), "envelope terminator absent in 256 bytes"))
            instrument_rows.append(dict(index=instrument, table_entry=f"{entry:04X}",
                envelope_pointer=f"{envelope:04X}", envelope_bytes=envelope_length + 1))
        for address in instrument_reads:
            physical = bank_for(address, bank)
            all_reads[physical].add(address)
        for physical, addresses in envelope_reads.items():
            all_reads[physical].update(addresses)

        sample_table_reads = set()
        sample_rows = []
        for sample in sorted(samples):
            pointer = (sample_table + sample * 3) & 0xFFFF
            values = [read_rom(raw, pointer + i, bank)[0] for i in range(3)]
            for i in range(3):
                sample_table_reads.add((pointer + i) & 0xFFFF)
            sample_rows.append(dict(index=sample, descriptor=f"{pointer:04X}", bytes=values))
        for address in sample_table_reads:
            all_reads[bank_for(address, bank)].add(address)

        cue_rows.append(dict(cue=cue, data_bank=bank, song_index=index,
            header=f"{header:04X}", header_bytes=header_values,
            channel_streams=[dict(channel=ch, pointer=f"{channel_ptrs[ch]:04X}",
                byte_count=len(stream["addresses"]), parser_steps=stream["steps"],
                loop_targets=[f"{x:04X}" for x in sorted(stream["loops"])],
                reference_targets=[f"{x:04X}" for x in sorted(stream["references"])])
                for ch, stream in enumerate(stream_results)],
            unique_music_stream_bytes=len(track_reads),
            instrument_ids=sorted(instruments), instruments=instrument_rows,
            dpcm_sample_ids=sorted(samples), dpcm_descriptors=sample_rows,
            bank_read_bytes=len(track_reads | instrument_reads | sample_table_reads |
                set().union(*(s["addresses"] for s in stream_results)))))

        q = bank_rows.setdefault(bank, dict(song_count=count, instrument_table=f"{instrument_table:04X}",
            sample_table=f"{sample_table:04X}", instruments=set(), samples=set(),
            streams=set(), headers=set(), instrument_bytes=set(), envelope_bytes=defaultdict(set),
            sample_table_bytes=set()))
        q["instruments"].update(instruments)
        q["samples"].update(samples)
        q["headers"].update(range(header, header + 14))
        q["streams"].update(track_reads)
        q["instrument_bytes"].update(instrument_reads)
        q["sample_table_bytes"].update(sample_table_reads)
        for physical, addresses in envelope_reads.items():
            q["envelope_bytes"][physical].update(addresses)

    rows = []
    for bank, q in sorted(bank_rows.items()):
        q["instrument_count_required"] = max(q["instruments"], default=-1) + 1
        q["instrument_ids"] = sorted(q.pop("instruments"))
        q["dpcm_sample_ids"] = sorted(q.pop("samples"))
        q["reachable_stream_ranges"] = compress(q.pop("streams"))
        q["song_header_ranges"] = compress(q.pop("headers"))
        q["instrument_table_ranges"] = compress(q.pop("instrument_bytes"))
        q["sample_table_ranges"] = compress(q.pop("sample_table_bytes"))
        q["envelope_ranges_by_physical_bank"] = {
            str(b): compress(vals) for b, vals in sorted(q.pop("envelope_bytes").items())}
        q["static_unique_data_bytes"] = sum(r["bytes"] for r in q["reachable_stream_ranges"] +
            q["song_header_ranges"] + q["instrument_table_ranges"] + q["sample_table_ranges"]) + sum(
            r["bytes"] for spans in q["envelope_ranges_by_physical_bank"].values() for r in spans)
        rows.append(dict(bank=bank, **q))
    return dict(cues=cue_rows, bank_rows=rows,
        expanded_data_ranges_by_physical_bank={str(b): compress(v) for b, v in sorted(all_reads.items())},
        expanded_unique_data_bytes={str(b): len(v) for b, v in sorted(all_reads.items())},
        dpcm_payload_needed=any(row["dpcm_sample_ids"] for row in cue_rows))


def static_code_closure(raw):
    memory = [0] * 65536
    for bank, start in ((61, 0xA000), (62, 0xC000), (63, 0xE000)):
        offset = 16 + bank * 8192
        memory[start:start + 8192] = raw[offset:offset + 8192]
    d = Disassembler(MPU(memory=memory))
    roots = (0xAD17, 0xAD6F, 0xADAD, 0xAE69,
             0xF12C, 0xF770, 0xF784, 0xF799, 0xF45D)
    queue = deque(roots)
    seen = set()
    code_bytes = defaultdict(set)
    instructions = defaultdict(dict)
    unresolved = []
    fixups = []
    while queue:
        pc = queue.popleft()
        if pc in seen:
            continue
        bank = bank_for(pc)
        if bank not in (61, 62, 63):
            unresolved.append(dict(from_pc=f"{pc:04X}", reason="target is banked $8000 data window"))
            continue
        steps = 0
        while pc not in seen and steps < 20000:
            steps += 1
            bank = bank_for(pc)
            if bank not in (61, 62, 63):
                unresolved.append(dict(from_pc=f"{pc:04X}", reason="sequential path leaves mapped code"))
                break
            seen.add(pc)
            length, text = d.instruction_at(pc)
            mnemonic = text.split()[0].upper()
            if mnemonic == "???" or length < 1 or length > 3:
                unresolved.append(dict(from_pc=f"{pc:04X}", reason="unofficial/invalid opcode", text=text))
                break
            code_bytes[bank].update(range(pc, pc + length))
            instructions[bank][pc] = dict(length=length, text=text, mnemonic=mnemonic)
            operands = re.findall(r"\$([0-9A-Fa-f]{4})", text)
            if length == 3 and operands:
                target = int(operands[-1], 16)
                if 0xA000 <= target < 0xC000:
                    fixups.append(dict(bank=bank, at=f"{pc+1:04X}", instruction=f"{pc:04X}",
                                       target=f"{target:04X}", relocated_target=f"{target+0x2000:04X}",
                                       text=text))
            next_pc = (pc + length) & 0xFFFF
            branch_target = None
            if operands and mnemonic in BRANCHES:
                branch_target = int(operands[-1], 16)
                queue.append(branch_target)
            elif mnemonic == "JSR":
                if operands:
                    queue.append(int(operands[-1], 16))
                pc = next_pc
                continue
            elif mnemonic == "JMP":
                if "(" in text:
                    unresolved.append(dict(from_pc=f"{pc:04X}", reason="indirect jump", text=text))
                    break
                if operands:
                    queue.append(int(operands[-1], 16))
                break
            elif mnemonic in ("RTS", "RTI", "BRK"):
                break
            pc = next_pc
        assert steps < 20000, (hex(pc), steps)
    bank61 = code_bytes[61]
    if bank61:
        first, last = min(bank61), max(bank61) + 1
    else:
        first = last = 0
    span = last - first
    return dict(root_entries=[f"{x:04X}" for x in roots],
        executed_code_ranges={str(b): compress(a) for b, a in sorted(code_bytes.items())},
        decoded_instruction_count={str(b): len(v) for b, v in sorted(instructions.items())},
        decoded_code_bytes={str(b): len(v) for b, v in sorted(code_bytes.items())},
        source_bank61_copy_span=dict(source_start=f"{first:04X}", source_end=f"{last-1:04X}" if last else None,
            bytes=span, relocated_start=f"{first+0x2000:04X}" if first else None,
            relocated_end=f"{last-1+0x2000:04X}" if last else None,
            fits_8KiB_C000_window=span <= 8192,
            preserve_intra_bank_offsets=True,
            conditional_relative_branches_need_no_fixup=True),
        absolute_self_references=fixups, absolute_self_reference_count=len(fixups),
        unresolved_edges=unresolved,
        scope="CFG from init/play/update/stop plus known fixed-bank wrappers; absolute indirect data loads are covered only when their tables are included by full source-bank span. Indirect jumps are reported unresolved.")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: study_sunny_component_closure_1212.py OUTPUT.json")
    raw = ROM_PATH.read_bytes()
    rom_sha = sha256(raw).hexdigest()
    assert rom_sha == EXPECTED_ROM_SHA
    api_bytes = NATIVE_API.read_bytes()
    api = json.loads(api_bytes)
    assert api["ROM_SHA256"] == rom_sha
    exec_bytes = NATIVE_EXEC.read_bytes()
    execution = json.loads(exec_bytes)
    assert execution["ROM_SHA256"] == rom_sha
    data = expand_song_data(raw)
    code = static_code_closure(raw)
    assert all(not row["dpcm_sample_ids"] for row in data["cues"]), "DPCM sample payload needs extra closure"
    result = dict(passed=True, ROM_SHA256=rom_sha, source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        bound_receipts={"native_API_sha256": sha256(api_bytes).hexdigest(),
                        "14_cue_execution_sha256": sha256(exec_bytes).hexdigest()},
        music_format=dict(engine="FamiTone2-compatible", instrument_record_bytes=8,
            song_header_bytes=14, channels=5,
            command_semantics="note/rest, instrument, repeat rows, speed, absolute loop, one-level reference",
            dpcm_streams_have_no_nonzero_sample_notes=True),
        cue_map=[dict(cue=i, bank=CUE_BANKS[i], song_index=CUE_INDEX[i],
            song_record=f"{0x8005 + CUE_INDEX[i] * 14:04X}") for i in range(14)],
        complete_song_data=data, code_closure=code,
        footprint=dict(original_driver_state_ranges=["$0100-$019A", "$0300-$0318"],
            observed_zp_write_addresses=["$1B", "$1C", "$1D"],
            native_host_wrapper_scratch=["$2A", "$40", "$42", "$43", "$44", "$4C"],
            standard_FamiTone2_RAM_claim="186 other RAM bytes plus 3 zero-page bytes; source upstream footprint only, not allocator admission",
            candidate_RAM7400_admission="unverified; root allocator must verify before integration",
            candidate_C000_admission="unverified; root bank allocator must verify before integration",
            data_strategy="keep complete song records, pattern streams, instrument records, envelopes and sample descriptors in original banked PRG; select each cue bank through host MMC3 wrapper"),
        limits=dict(Mesen=False, ROM_modified=False, source_downloaded_or_copied=False,
            no_component_binary_written=True,
            music_data_closure_follows_all_static_stream_loops_and_one_level_references=True,
            dynamic_entry_receipt_had_512_updates_per_cue_but_this_receipt_expands_data_statistically=True,
            samples_empty_for_these_14_themes=True))
    output = Path(sys.argv[1])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, receipt=str(output), ROM_SHA256=rom_sha,
        cues=len(data["cues"]), data_bytes=data["expanded_unique_data_bytes"],
        code_bytes=code["decoded_code_bytes"], bank61_span=code["source_bank61_copy_span"],
        unresolved_edges=len(code["unresolved_edges"]), output_bytes=output.stat().st_size),
        separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
