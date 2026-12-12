"""Find exact post-update loop recurrences in Sunny's native 14-song driver."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import study_sunny_native_driver_1212 as native

ROOT = Path(__file__).resolve().parents[2]
MAX_UPDATES = 18_000
RAM_BYTES = 0x800
APU_RANGE = range(0x4000, 0x4018)


def canonical(cpu, memory):
    ram = bytes(memory[a] for a in range(RAM_BYTES))
    apu = bytes(memory[a] for a in APU_RANGE)
    mapper = bytes((memory.selected, memory.prg_mode, *memory.regs))
    regs = bytes((cpu.a, cpu.x, cpu.y, cpu.p & 0xFF, cpu.sp & 0xFF))
    return ram + apu + mapper + regs


def run_cue(raw, cue, bank, index, context):
    cpu, memory = native.make_cpu(raw, bank)
    list.__setitem__(memory, slice(0x0100, 0x019B), context["ram"])
    for address, value in context["scratch"].items():
        list.__setitem__(memory, address, value)
    for address, value in ((0x2A, bank), (0x40, index), (0x42, bank)):
        list.__setitem__(memory, address, value)
    init = native.call(cpu, memory, 0xAD17, a=0x80, x=0, y=0x80)
    assert memory[0x0174] == 0 and memory[0x0175] == 0x80
    for address, value in ((0x2A, bank), (0x40, index), (0x42, bank)):
        list.__setitem__(memory, address, value)
    play = native.call(cpu, memory, 0xADAD, a=index)

    seen = {}
    per_update = []
    replay = None
    first = None
    updates = 0
    while updates < MAX_UPDATES:
        memory.apu_phase_hash = sha256()
        writes_before = memory.apu_count
        native.call(cpu, memory, 0xAE69, budget=60_000)
        updates += 1
        event_digest = memory.apu_phase_hash.hexdigest()
        event_count = memory.apu_count - writes_before
        per_update.append((event_digest, event_count))
        state = canonical(cpu, memory)
        state_hash = sha256(state).hexdigest()
        if replay is not None:
            replay["events"].append((event_digest, event_count))
            if state_hash == replay["state_hash"] and state == replay["state"]:
                got = replay["events"]
                expected = replay["expected_events"]
                return dict(cue=cue, bank=bank, song_index=index, init=init, play=play,
                    status="exact_recurrence_replayed" if got == expected else "replay_mismatch",
                    updates_to_first_repeat=first[1], period=first[1] - first[0],
                    replay_updates=updates - first[1], updates_total=updates,
                    canonical_state_bytes=len(state), canonical_state_sha256=state_hash,
                    cycle_apu_write_count=sum(n for _, n in expected),
                    cycle_apu_events_sha256=sha256("".join(x for x, _ in expected).encode()).hexdigest(),
                    replay_apu_write_count=sum(n for _, n in got),
                    replay_apu_events_sha256=sha256("".join(x for x, _ in got).encode()).hexdigest())
        elif state_hash in seen and seen[state_hash][1] == state:
            start = seen[state_hash][0]
            period = updates - start
            cycle_events = per_update[start:updates]
            first = (start, updates)
            replay = dict(state=state, state_hash=state_hash,
                          expected_events=cycle_events, events=[])
        else:
            seen[state_hash] = (updates, state)
    return dict(cue=cue, bank=bank, song_index=index, init=init, play=play,
        status="no_exact_recurrence_within_budget" if first is None else "recurrence_found_replay_incomplete",
        updates_total=updates, unique_post_update_states=len(seen),
        first_repeat=None if first is None else dict(first_seen_at=first[0], repeated_at=first[1],
                                                       period=first[1] - first[0]))


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: study_sunny_song_recurrence_1212.py OUTPUT.json")
    raw = native.ROM_PATH.read_bytes()
    rom_hash = sha256(raw).hexdigest()
    assert rom_hash == native.EXPECTED_ROM_SHA
    context = native.native_play_context()
    rows = [run_cue(raw, cue, bank, index, context)
            for cue, (bank, index) in enumerate(zip(native.CUE_BANKS, native.CUE_INDICES))]
    result = dict(passed=True, ROM_SHA256=rom_hash,
        source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        native_proof_source_SHA256=sha256(Path(native.__file__).read_bytes()).hexdigest(),
        native_API_receipt_SHA256=context["receipt_sha256"],
        method="strict original CPU routines; compare full internal RAM, APU shadow, MMC3 registers and CPU registers after each update; replay one detected period",
        max_updates_per_cue=MAX_UPDATES, cues=rows,
        scope=dict(Mesen=False, ROM_modified=False, ROM_copied=False,
                   hardware_audio_mix_not_emulated=True,
                   exact_state_and_ordered_APU_request_recurrence_only=True))
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, receipt=str(out), cues=len(rows),
        statuses={s: sum(row["status"] == s for row in rows) for s in sorted({r["status"] for r in rows})},
        output_bytes=out.stat().st_size), separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
