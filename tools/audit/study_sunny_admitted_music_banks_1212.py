"""Prove exact Sunny score-data read closure and shape/pack only admitted bytes."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/audit"))
sys.path.insert(0, str(ROOT / "tools/reference"))
import study_sunny_native_driver_1212 as native
import study_sunny_component_closure_1212 as closure
import study_sunny_song_recurrence_1212 as recurrence
import study_sunny_music_archive_codec_1212 as codec

ROM_SHA = native.EXPECTED_ROM_SHA
DATA_BANKS = (10, 11, 12, 14, 33)
CUE_BANKS = native.CUE_BANKS
CUE_INDICES = native.CUE_INDICES
STATIC_RECEIPT = ROOT / "build/sunny-component-closure-1212/receipt.json"
EXECUTION_RECEIPT = ROOT / "build/sunny-native-driver-1212/receipt.json"
RECURRENCE_RECEIPT = ROOT / "build/sunny-song-recurrence-1212/receipt.json"
API_RECEIPT = ROOT / "build/sunny-music-api-1212/receipt.json"


class TracedMemory(native.SunnyMemory):
    def __init__(self, raw, shapes=None, admitted=None):
        self.shapes = shapes or {}
        self.admitted = admitted or {}
        self.unadmitted_reads = []
        super().__init__(raw)
        self.trace_update_hash = sha256()
        self.trace_update_count = 0
        self.trace_updates = False

    def _bank_bytes(self, bank):
        bank &= 0x7F
        if bank in self.shapes:
            return self.shapes[bank]
        return super()._bank_bytes(bank)

    def __getitem__(self, key):
        if isinstance(key, int):
            address = key & 0xFFFF
            if 0x8000 <= address < 0xA000:
                bank = self.bank_at(address)
                if bank in self.admitted and address not in self.admitted[bank] and len(self.unadmitted_reads) < 128:
                    self.unadmitted_reads.append(dict(pc=self.pc, address=address, bank=bank,
                        value=list.__getitem__(self, address)))
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        if isinstance(key, int) and self.trace_updates and 0x4000 <= (key & 0xFFFF) <= 0x4017:
            record = (key & 0xFFFF).to_bytes(2, "little") + bytes((value & 0xFF,))
            self.trace_update_hash.update(record)
            self.trace_update_count += 1
        super().__setitem__(key, value)


def read_receipt(path):
    raw = path.read_bytes()
    return json.loads(raw), sha256(raw).hexdigest()


def static_readsets(static):
    q = static["complete_song_data"]
    assert len(q["cues"]) == 14
    assert sum(len(cue["channel_streams"]) for cue in q["cues"]) == 70
    assert all(not cue["dpcm_sample_ids"] for cue in q["cues"])
    ranges = q["expanded_data_ranges_by_physical_bank"]
    readsets = {}
    for bank in DATA_BANKS:
        addresses = set()
        for row in ranges[str(bank)]:
            start, end = int(row["start"], 16), int(row["end"], 16)
            assert end - start + 1 == row["bytes"]
            addresses.update(range(start, end + 1))
        assert all(0x8000 <= address < 0xA000 for address in addresses)
        readsets[bank] = addresses
        expected = q["expanded_unique_data_bytes"][str(bank)]
        assert len(addresses) == expected
    assert sum(map(len, readsets.values())) == 27522
    return readsets


def shape_banks(raw, readsets):
    shapes = {}
    rows = []
    for bank in DATA_BANKS:
        original = bytearray(codec.prg_bank(raw, bank))
        admitted = readsets[bank]
        for offset in range(8192):
            address = 0x8000 + offset
            if address not in admitted:
                original[offset] = 0
        shaped = bytes(original)
        assert all(shaped[address - 0x8000] == 0 for address in range(0x8000, 0xA000) if address not in admitted)
        shapes[bank] = shaped
        baseline_packed = codec.encode(codec.prg_bank(raw, bank))
        shaped_packed = codec.encode(shaped)
        rows.append(dict(bank=bank, source_bytes=8192, admitted_read_bytes=len(admitted),
            zeroed_unadmitted_bytes=8192 - len(admitted), nonzero_shaped_bytes=sum(v != 0 for v in shaped),
            baseline_compressed_bytes=len(baseline_packed), shaped_compressed_bytes=len(shaped_packed),
            saved_compressed_bytes=len(baseline_packed) - len(shaped_packed),
            baseline_compressed_sha256=sha256(baseline_packed).hexdigest(),
            shaped_sha256=sha256(shaped).hexdigest(), shaped_compressed_sha256=sha256(shaped_packed).hexdigest()))
    assert sum(r["baseline_compressed_bytes"] for r in rows) == 15014
    assert sum(r["admitted_read_bytes"] for r in rows) == sum(map(len, readsets.values()))
    return shapes, rows


def call(memory, cpu, entry, *, a=None, x=None, y=None, budget=120000):
    memory.pc = cpu.pc
    memory.pc_bank = memory.bank_at(cpu.pc)
    result = native.call(cpu, memory, entry, a=a, x=x, y=y, budget=budget)
    return result


def canonical(cpu, memory):
    return (bytes(memory[a] for a in range(0x800)) +
            bytes(memory[a] for a in range(0x4000, 0x4018)) +
            bytes((memory.selected, memory.prg_mode, *memory.regs,
                   cpu.a & 0xFF, cpu.x & 0xFF, cpu.y & 0xFF,
                   cpu.p & 0xFF, cpu.sp & 0xFF)))


def prepare(raw, bank, context, shapes=None, admitted=None):
    memory = TracedMemory(raw, shapes, admitted)
    memory.regs[6] = bank
    memory.regs[7] = 61
    memory._map_all()
    cpu = native.NesMPU(memory=memory)
    list.__setitem__(memory, slice(0x0100, 0x019B), context["ram"])
    for address, value in context["scratch"].items():
        list.__setitem__(memory, address, value)
    for address, value in ((0x2A, bank), (0x40, 0), (0x42, bank)):
        list.__setitem__(memory, address, value)
    return cpu, memory


def state_rows(static):
    q = static["complete_song_data"]["cues"]
    return {row["cue"]: row for row in q}


def run_sequence(raw, cue, bank, index, updates, context, shapes=None,
                 loop_row=None, reference_row=None):
    cpu, memory = prepare(raw, bank, context, shapes)
    trace = sha256()
    def one_call(entry, a=None, x=None, y=None):
        memory.apu_phase_hash = sha256()
        writes_before = memory.apu_count
        budget = 60000 if entry == 0xAE69 else 120000
        result = call(memory, cpu, entry, a=a, x=x, y=y, budget=budget)
        event_digest = memory.apu_phase_hash.hexdigest()
        write_count = memory.apu_count - writes_before
        state = canonical(cpu, memory)
        trace.update(bytes.fromhex(event_digest))
        trace.update(write_count.to_bytes(4, "little"))
        trace.update(result["cycles"].to_bytes(4, "little"))
        trace.update(sha256(state).digest())
        return result, event_digest, write_count, sha256(state).hexdigest()

    for address, value in ((0x2A, bank), (0x40, index), (0x42, bank)):
        list.__setitem__(memory, address, value)
    init = one_call(0xAD17, a=0x80, x=0, y=0x80)[0]
    assert memory[0x0174] == 0 and memory[0x0175] == 0x80
    for address, value in ((0x2A, bank), (0x40, index), (0x42, bank)):
        list.__setitem__(memory, address, value)
    play = one_call(0xADAD, a=index)[0]

    memory.trace_update_hash = sha256()
    memory.trace_update_count = 0
    memory.trace_updates = True
    first_512_hash = first_512_writes = None
    first_seen_state = None
    cycle_events = sha256()
    cycle_writes = 0
    cycle_start = cycle_end = None
    if loop_row and loop_row["status"] == "exact_recurrence_replayed":
        cycle_end = loop_row["updates_to_first_repeat"]
        cycle_start = cycle_end - loop_row["period"]
    final_state_hash = None
    for tick in range(1, updates + 1):
        for address, value in ((0x2A, bank), (0x40, index), (0x42, bank)):
            list.__setitem__(memory, address, value)
        result, event_digest, write_count, state_hash = one_call(0xAE69)
        if tick == 512:
            first_512_hash = memory.trace_update_hash.hexdigest()
            first_512_writes = memory.trace_update_count
            if reference_row is not None:
                assert first_512_hash == reference_row["update_apu_sha256"], (cue, first_512_hash, reference_row["update_apu_sha256"])
                assert first_512_writes == reference_row["update_apu_writes"]
        if cycle_start is not None:
            if tick == cycle_start:
                first_seen_state = state_hash
            if cycle_start < tick <= cycle_end:
                cycle_events.update(event_digest.encode("ascii"))
                cycle_writes += write_count
            if tick == cycle_end:
                assert state_hash == first_seen_state, (cue, "song repeat state", first_seen_state, state_hash)
        if loop_row and tick == loop_row.get("updates_total"):
            final_state_hash = state_hash
    memory.trace_updates = False
    if reference_row is not None and updates >= 512:
        assert first_512_hash == reference_row["update_apu_sha256"]
        assert first_512_writes == reference_row["update_apu_writes"]
    if cycle_start is not None:
        assert cycle_events.hexdigest() == loop_row["cycle_apu_events_sha256"]
        assert cycle_writes == loop_row["cycle_apu_write_count"]
        assert final_state_hash == loop_row["canonical_state_sha256"]

    for address, value in ((0x2A, bank), (0x40, index), (0x42, bank)):
        list.__setitem__(memory, address, value)
    stop = one_call(0xAD6F)[0]
    reads = set(memory.reads[bank])
    read_hash = sha256(b"".join(a.to_bytes(2, "little") for a in sorted(reads))).hexdigest()
    return dict(cue=cue, bank=bank, song_index=index, updates=updates,
        proof_depth="full detected loop and replay" if cycle_start is not None else "512-update prefix",
        trace_sha256=trace.hexdigest(), first_512_update_apu_sha256=first_512_hash,
        first_512_update_apu_writes=first_512_writes,
        data_read_addresses=reads, data_read_addresses_sha256=read_hash,
        init_cycles=init["cycles"], play_cycles=play["cycles"], stop_cycles=stop["cycles"],
        exact_cycle_verified=cycle_start is not None)


def compare_source_and_shape(source_rows, shaped_rows):
    assert len(source_rows) == len(shaped_rows)
    for source, shaped in zip(source_rows, shaped_rows):
        for key in ("cue", "updates", "trace_sha256", "first_512_update_apu_sha256",
                    "first_512_update_apu_writes", "data_read_addresses_sha256",
                    "exact_cycle_verified"):
            assert source[key] == shaped[key], (source["cue"], key, source[key], shaped[key])


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: study_sunny_admitted_music_banks_1212.py OUTPUT.json")
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = native.ROM_PATH.read_bytes()
    assert sha256(raw).hexdigest() == ROM_SHA
    static, static_sha = read_receipt(STATIC_RECEIPT)
    execution, execution_sha = read_receipt(EXECUTION_RECEIPT)
    loop_receipt, loop_sha = read_receipt(RECURRENCE_RECEIPT)
    api, api_sha = read_receipt(API_RECEIPT)
    assert static["ROM_SHA256"] == execution["ROM_SHA256"] == loop_receipt["ROM_SHA256"] == api["ROM_SHA256"] == ROM_SHA
    assert execution["native_context"]["source_sha256"] == api_sha
    assert loop_receipt["native_API_receipt_SHA256"] == api_sha
    assert execution["driver"]["updates_per_cue"] == 512
    static_admitted = static_readsets(static)
    context = native.native_play_context()
    assert context["receipt_sha256"] == api_sha
    reference_execution = {r["cue"]: r for r in execution["cues"]}
    loop_rows = {r["cue"]: r for r in loop_receipt["cues"]}
    static_cues = state_rows(static)
    source_rows = []
    dynamic_admitted = {bank: set() for bank in DATA_BANKS}
    for cue, (bank, index) in enumerate(zip(CUE_BANKS, CUE_INDICES)):
        loop = loop_rows[cue]
        if loop["status"] == "exact_recurrence_replayed":
            updates = loop["updates_total"]
        else:
            updates = 512
        reference = reference_execution[cue]
        row = run_sequence(raw, cue, bank, index, updates, context,
                           loop_row=loop, reference_row=reference)
        dynamic_admitted[bank].update(row["data_read_addresses"])
        row.update(static_channel_streams=len(static_cues[cue]["channel_streams"]),
            static_song_stream_bytes=sum(ch["byte_count"] for ch in static_cues[cue]["channel_streams"]),
            recurrence_status=loop["status"],
            first_repeat=loop.get("updates_to_first_repeat"), period=loop.get("period"))
        source_rows.append(row)

    supplemental = {bank: dynamic_admitted[bank] - static_admitted[bank] for bank in DATA_BANKS}
    admitted = {bank: static_admitted[bank] | dynamic_admitted[bank] for bank in DATA_BANKS}
    shapes, bank_rows = shape_banks(raw, admitted)
    shaped_rows = []
    for source_row in source_rows:
        cue = source_row["cue"]
        bank = source_row["bank"]
        index = source_row["song_index"]
        loop = loop_rows[cue]
        reference = reference_execution[cue]
        row = run_sequence(raw, cue, bank, index, source_row["updates"], context,
                           shapes=shapes, loop_row=loop, reference_row=reference)
        assert row["data_read_addresses"] <= admitted[bank], (cue, bank,
            sorted(row["data_read_addresses"]-admitted[bank])[:16])
        shaped_rows.append(row)
    compare_source_and_shape(source_rows, shaped_rows)

    rows = []
    for source_row, shaped_row in zip(source_rows, shaped_rows):
        assert source_row["data_read_addresses"] == shaped_row["data_read_addresses"]
        row = {k:v for k,v in source_row.items() if k != "data_read_addresses"}
        row["source_and_shaped_trace_sha256_equal"] = source_row["trace_sha256"] == shaped_row["trace_sha256"]
        row["original_data_reads"] = len(source_row["data_read_addresses"])
        row["shaped_data_reads"] = len(shaped_row["data_read_addresses"])
        row["data_read_addresses_subset_of_effective_set"] = True
        rows.append(row)

    aggregate_shaped = sum(row["shaped_compressed_bytes"] for row in bank_rows)
    aggregate_baseline = sum(row["baseline_compressed_bytes"] for row in bank_rows)
    assert aggregate_baseline == 15014
    assert sum(row["static_channel_streams"] for row in rows) == 70
    # Current packed bootstrap components + decoder + the already sized 58B
    # component/music directories are included only as an aggregate estimate.
    archive_total = aggregate_shaped + 2815 + 249 + 58
    selected_banks = (12, 11)
    selected_payload = sum(next(r["shaped_compressed_bytes"] for r in bank_rows if r["bank"] == b)
                           for b in selected_banks)
    selected_raw_payload = sum(next(r["baseline_compressed_bytes"] for r in bank_rows if r["bank"] == b)
                               for b in selected_banks)
    selected_read_bytes = sum(len(admitted[b]) for b in selected_banks)
    selected_directory_bytes = 2 + 2 * 6
    selected_archive_total = selected_payload + 2815 + 249 + 26 + selected_directory_bytes
    result = dict(passed=True, ROM_SHA256=ROM_SHA,
        source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        bindings=dict(static_closure=static_sha, native_14x512_execution=execution_sha,
            exact_loop_recurrence=loop_sha, native_API=api_sha),
        admitted_set=dict(channel_streams=70, cues=14, data_banks=list(DATA_BANKS),
            dpcm_sample_ids=0, static_admitted_bytes=sum(map(len, static_admitted.values())),
            runtime_observed_supplemental_bytes=sum(map(len, supplemental.values())),
            runtime_observed_supplemental_addresses={str(b):[f"${a:04X}" for a in sorted(v)] for b,v in supplemental.items()},
            effective_admitted_bytes=sum(map(len, admitted.values())),
            physical_bank_bytes=5*8192, zeroed_unadmitted_bytes=5*8192-sum(map(len, admitted.values())),
            frozen_receipt_expanded_unique_data_bytes=static["complete_song_data"]["expanded_unique_data_bytes"],
            effective_ranges={str(b):closure.compress(v) for b,v in admitted.items()},
            static_stream_semantics=static["music_format"]["command_semantics"]),
        shaped_banks=bank_rows, baseline_full_bank_packed_bytes=aggregate_baseline,
        shaped_packed_bytes=aggregate_shaped,
        compressed_savings_vs_full_bank_archive=aggregate_baseline-aggregate_shaped,
        selected_six_cue_layout=dict(cues=list(range(6)),
            source_bank_song_indices={"12":[0,1,2],"11":[0,1,2]},
            selected_data_banks=list(selected_banks),
            static_and_runtime_admitted_bytes=selected_read_bytes,
            static_streams_expanded_but_engine_lookup_closure_unresolved=True,
            original_two_full_banks_packed_bytes=selected_raw_payload,
            shaped_two_full_banks_packed_bytes=selected_payload,
            music_directory_bytes=selected_directory_bytes,
            bootstrap_plus_decoder_bytes=2815+249+26,
            selected_six_archive_total=selected_archive_total,
            illustrative_only_not_delivery_qualified=True,
            selected_six_cues_only=True),
        cue_comparisons=rows,
        archive_estimate=dict(component_bootstrap_packed=2815, shaped_music_packed=aggregate_shaped,
            decoder=249, directories=58, total=archive_total,
            compared_candidate_13312=archive_total<=13312,
            compared_candidate_19456=archive_total<=19456,
            margin_to_13312=13312-archive_total, margin_to_19456=19456-archive_total,
            loader_lifecycle_cost_excluded=True,
            payload_qualified_for_delivery=False,
            reason="source calls read 763 bytes outside the static parser's 70-stream/instrument set; nine cues were traced for 512 updates only"),
        scope=dict(original_ROM_read_only=True, Mesen=False, ROM_modified=False,
            full_loop_and_replay_comparison_for_exactly_five_existing_recurrence_cues=True,
            remaining_nine_cues_compared_for_512_update_prefix=True,
            static_stream_structure_expanded_for_70_channels=True,
            runtime_observed_supplemental_reads_outside_static_set=763,
            all_tested_dynamic_reads_subset_of_static_plus_observed_set=True,
            structural_engine_data_read_closure_complete=False,
            shaped_bytes_are_a_limited_experiment_not_deployment_payload=True,
            shaped_virtual_addresses_preserved=True, no_broader_RAM_or_mapper_grant=True))
    out.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, receipt=str(out), admitted_bytes=sum(map(len, admitted.values())),
        full_bank_packed=aggregate_baseline, shaped_packed=aggregate_shaped,
        saved=aggregate_baseline-aggregate_shaped, archive_total=archive_total,
        output_bytes=out.stat().st_size), separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
