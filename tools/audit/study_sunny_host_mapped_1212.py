"""Verify Sunny's crossover dispatch component against cold native calls."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/audit"))
sys.path.insert(0, str(ROOT / "tools/reference"))
import check_sunny_cold_public_1212 as cold_public
import component_sunny_native_1212 as Native
import component_sunny_host_mapped_1212 as Host

ROM_SHA = Native.Source.EXPECTED_ROM_SHA
PUBLIC_RECEIPT = ROOT / "build/sunny-cold-public-1212/receipt.json"
BASE_RECEIPT = ROOT / "build/sunny-native-component-1212/receipt.json"
HOST_SIZE_LIMIT = 0xC800 - 0xC43D
CHOICE_COMMANDS = tuple(range(12))
UPDATE_COMMAND = 0x80
STOP_COMMAND = 0x81


def assert_hardware(new, source_events):
    expected = [(address, value | ((new.status >> 1) & 8) if address == 0x4015 else value)
                for address, value in source_events if address >= 0x4010]
    assert new.hardware == expected, (new.hardware, expected)


def call_source(old, pc, regs):
    old.events = []
    return Native.invoke(old, pc, regs[0], regs[1], regs[2], regs[3])


def call_host(new, host_pc, command, outer_regs, loan, outer_p):
    new.events = []
    new.hardware = []
    new.dirty = []
    new.maps = []
    for i, value in enumerate(loan):
        list.__setitem__(new, 0xDE + i, value)
    # The A102 bridge returns here with the caller's ordinary MMC5 score bank.
    new.tag = 0xE6
    got = Native.invoke(new, host_pc, command, outer_regs[1], outer_regs[2], outer_p)
    assert (got.a, got.x, got.y, got.p & 0xCF, got.sp) == (
        command, outer_regs[1], outer_regs[2], outer_p & 0xCF, 0xFD), (
            command, outer_regs, got.a, got.x, got.y, got.p, got.sp)
    assert bytes(new[0xDE:0xE3]) == bytes(loan)
    return got


class PhysicalScoreMemory(Native.Memory):
    """Model actual tag->physical source-bank selection and reject E6 reads."""
    def __init__(self, raw, packet, status=0, mask=0):
        super().__init__(raw, packet, 12, status, mask)
        self.physical_reads = {11: 0, 12: 0}
        self.physical_write_trace = []

    def __getitem__(self, at):
        if isinstance(at, int) and 0xA000 <= at < 0xC000:
            assert self.tag in (5, 6), ("score read before host map", hex(at), self.tag)
            bank = {5: 12, 6: 11}[self.tag]
            self.physical_reads[bank] += 1
            return self.raw[16 + bank * 8192 + at - 0xA000]
        return super().__getitem__(at)

    def __setitem__(self, at, value):
        if isinstance(at, int) and at == 0x5115:
            assert value in (5, 6), ("invalid physical score mapping", value)
            self.physical_write_trace.append(value)
        return super().__setitem__(at, value)


def projection_differences(old, new):
    addresses = [*range(0x100, 0x1C8), *range(0x300, 0x31F), *Native.ZP, *Native.SCRATCH]
    left = Native.projection(old)
    right = cold_public.project(new)
    return [(f"${address:04X}", a, b,
             f"${(cold_public.IMAGE+list(Native.ZP).index(address)) if address in Native.ZP else Native.private(address):04X}")
            for address, a, b in zip(addresses, left, right) if a != b]


def build_packet(raw):
    p = cold_public.component()
    host = Host.component()
    assert len(host["image"]) <= HOST_SIZE_LIMIT
    images = dict(p["images"], SY_HOST=host["image"])
    slots = dict(p["slots"], SY_HOST=host["slot"])
    packet = dict(p, images=images, slots=slots)
    assert packet["APIs"] == dict(Init=0xCD17, PlaySong=0xCDB1,
                                  Update=0xCE73, Stop=0xCD73)
    assert packet["slots"]["SY_PUBLIC"][0] == 0xD780
    return packet, host


def compare_one_choice(raw, packet, host, new, choice, status=0):
    source_cue = Host.SOURCE_CUE_MAP[choice]
    bank = Native.Source.CUE_BANKS[source_cue]
    song = Native.Source.CUE_INDICES[source_cue]
    tag = 5 if bank == 12 else 6
    old = Native.Original(raw, status)
    old.regs[6], old.regs[7] = bank, 61
    old._map_all()
    scratch_fields = ((0x2A, bank), (0x40, song), (0x42, bank))
    for address, value in scratch_fields:
        list.__setitem__(old, address, value)
    old.events = []
    old_init = Native.invoke(old, 0xAD17, 0x80, 0, 0x80, 0x24)
    for address, value in scratch_fields:
        list.__setitem__(old, address, value)
    old_play = Native.invoke(old, 0xADAD, song, 0, 0, 0x26)
    source_init_play_events = list(old.events)

    outer = (choice, (choice * 31 + 0x47) & 0xFF, (choice * 53 + 0x69) & 0xFF)
    loan = bytes((choice * 17 + i * 29 + 3) & 0xFF for i in range(5))
    host_result = call_host(new, host["symbols"]["SunnyHostDispatch"], choice,
                            outer, loan, 0x24)
    assert Native.projection(old) == cold_public.project(new), (
        choice, "init+play state", projection_differences(old, new)[:40],
        list.__getitem__(new, packet["score_tag"]), new.tag)
    assert old.events == new.events, (choice, "init+play APU intents", old.events, new.events)
    assert_hardware(new, old.events)
    assert list.__getitem__(new, packet["score_tag"]) == tag and new.tag == tag

    caller_previous = (old_play.a, old_play.x, old_play.y, old_play.p)
    update_rows = []
    total_intents = len(old.events)
    for tick in range(64):
        for address, value in scratch_fields:
            list.__setitem__(old, address, value)
        old_regs = (0, 0, 0, 0x26)
        old_update = call_source(old, 0xAE69, old_regs)
        per_tick_source_events = list(old.events)

        outer_update = (UPDATE_COMMAND, (tick * 7 + choice) & 0xFF,
                        (tick * 13 + choice * 3) & 0xFF)
        loan_update = bytes((choice * 11 + tick * 3 + i * 23) & 0xFF for i in range(5))
        new_update = call_host(new, host["symbols"]["SunnyHostDispatch"], UPDATE_COMMAND,
                               outer_update, loan_update, 0x24)
        assert Native.projection(old) == cold_public.project(new), (choice, tick, "RAM state")
        assert old.events == new.events, (choice, tick, "ordered APU intents", old.events, new.events)
        assert_hardware(new, old.events)
        assert new.tag == tag, (choice, tick, new.tag, tag)
        assert new_update.a == UPDATE_COMMAND
        update_rows.append(dict(tick=tick, source_cycles=old_update.processorCycles,
                                source_intents=len(per_tick_source_events)))
        total_intents += len(old.events)
        caller_previous = (old_update.a, old_update.x, old_update.y, old_update.p)

    for address, value in scratch_fields:
        list.__setitem__(old, address, value)
    old.events = []
    old_stop = Native.invoke(old, 0xAD6F, 0, 0, 0, 0x26)
    outer_stop = (STOP_COMMAND, 0x39, 0xC7)
    loan_stop = bytes((choice * 5 + i * 37 + 9) & 0xFF for i in range(5))
    host_stop = call_host(new, host["symbols"]["SunnyHostDispatch"], STOP_COMMAND,
                          outer_stop, loan_stop, 0x24)
    assert Native.projection(old) == cold_public.project(new), (choice, "stop state")
    assert old.events == new.events, (choice, "stop APU intents", old.events, new.events)
    assert_hardware(new, old.events)
    assert host_stop.a == STOP_COMMAND and new.tag == tag
    assert all(row == tag for row in new.physical_write_trace[-66:]), (choice, new.physical_write_trace[-66:])
    return dict(choice=choice, crossover_role=Host.CROSSOVER_ROLE_NAMES[choice],
        source_cue=source_cue, source_bank=bank, song_index=song, physical_score_tag=tag,
        init_play_source_state_APU_equal=True, update_calls=64,
        all_update_RAM_state_AXYP_cycles_and_ordered_intents_equal=True,
        update_intents=total_intents, stop_state_and_APU_equal=True,
        tag_retained_for_every_update=True, outer_AXYP_SP_and_five_ZP_preserved=True)


def finite_outer_loan(raw, packet, host):
    rows = 0
    for choice in CHOICE_COMMANDS:
        for flags in range(256):
            bank = Native.Source.CUE_BANKS[Host.SOURCE_CUE_MAP[choice]]
            memory = PhysicalScoreMemory(raw, packet)
            x = (flags * 37 + choice * 11 + 0x45) & 0xFF
            y = (flags * 19 + choice * 23 + 0x92) & 0xFF
            loan = bytes((flags * 17 + choice * 13 + i * 29) & 0xFF for i in range(5))
            got = call_host(memory, host["symbols"]["SunnyHostDispatch"], choice,
                             (choice, x, y), loan, flags)
            assert (got.a, got.x, got.y, got.p & 0xCF, got.sp) == (
                choice, x, y, flags & 0xCF, 0xFD)
            assert bytes(memory[0xDE:0xE3]) == loan
            rows += 1
    return dict(cases=rows, choices=12, flags_per_choice=256,
        source_AXYP_SP_and_outer_ZP_exact=True)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: study_sunny_host_mapped_1212.py OUTPUT.json")
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = Native.Source.ROM_PATH.read_bytes()
    assert sha256(raw).hexdigest() == ROM_SHA
    packet, host = build_packet(raw)
    base_bytes = (COMPONENT_RECEIPT := (ROOT / "build/sunny-native-component-1212/receipt.json")).read_bytes()
    public_bytes = PUBLIC_RECEIPT.read_bytes()
    base_receipt, public_receipt = json.loads(base_bytes), json.loads(public_bytes)
    assert base_receipt["passed"] and public_receipt["passed"]
    host_source_sha = sha256(Path(Host.__file__).read_bytes()).hexdigest()
    host_image_sha = sha256(host["image"]).hexdigest()
    assert len(host["image"]) <= HOST_SIZE_LIMIT

    new = PhysicalScoreMemory(raw, packet)
    cues = [compare_one_choice(raw, packet, host, new, choice) for choice in CHOICE_COMMANDS]
    finite = finite_outer_loan(raw, packet, host)
    result = dict(passed=True, ROM_SHA256=ROM_SHA,
        source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        host_source_SHA256=host_source_sha,
        host=dict(origin=f"${Host.HOST_ORIGIN:04X}", end_exclusive=f"${Host.HOST_ORIGIN+len(host['image']):04X}",
            bytes=len(host["image"]), capacity=HOST_SIZE_LIMIT, sha256=host_image_sha,
            dispatch=f"${host['symbols']['SunnyHostDispatch']:04X}",
            public=f"${Host.PUBLIC_ENTRY:04X}", no_ROM_writer=True),
        bindings=dict(native_component_receipt_SHA256=sha256(base_bytes).hexdigest(),
                      cold_public_receipt_SHA256=sha256(public_bytes).hexdigest()),
        crossover_mapping=dict(roles="Crossover adaptation choices; not original Sunny scene names",
            source_cues=list(Host.SOURCE_CUE_MAP), banks=list(host["banks"]),
            song_indices=list(host["song_indices"]), physical_score_tags=list(host["score_tags"])),
        dispatch_contract=dict(choose_init=f"A=0..11; original Init CD17 then PlaySong CDB1",
            update=f"A={UPDATE_COMMAND:02X}; Update CE73", stop=f"A={STOP_COMMAND:02X}; Stop CD73",
            cleared_RAM=["$7400-$74FF", "$7500-$7503"],
            fields=dict(bank="$74F0/$74F4", song_index="$74F5", score_tag="$74F6",
                        target_pointer="$7501/$7502", host_selector_scratch="$7503"),
            clear_includes_public_canonical_3_byte_ZP_image=True,
            current_score_tag_maps_in_native_component_helper=True,
            standalone_RAM4_slot="C43D..C7FF"),
        cues=cues, finite_outer_register_ZP_loan=finite,
        calls=dict(host_choice_calls=12, native_init_calls=12, native_play_calls=12,
                   native_update_calls=12*64, native_stop_calls=12,
                   compared_original_source_state_AXYP_and_ordered_APU_intents=True),
        scope=dict(cold_all_zero_native_context=True, source_ROM_read_only=True,
            Mesen=False, joint_A102_patch=False, allocator_admission=False,
            host_RAM7400_7503_game_lease=False, no_SFX_seam_or_IRQ_claim=True,
            full_music_track_authenticity_limited_to_source_cues_mapped_above=True,
            actual_physical_score_banks=True, E6_before_every_host_call=True,
            physical_score_reads=dict(new.physical_reads),
            physical_tag_writes_by_host_api=dict(expected_per_api="all host init/play/update/stop entry points map $74F6"),
            physical_tag_write_total=len(new.physical_write_trace)))
    out.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, receipt=str(out), host_bytes=len(host["image"]),
        choices=len(cues), update_calls=12*64, outer_loan_cases=finite["cases"],
        output_bytes=out.stat().st_size), separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
