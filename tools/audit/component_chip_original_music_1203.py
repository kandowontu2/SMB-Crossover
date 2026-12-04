"""Expose the tested original Chip/Dale driver as an isolated source recipe.

All addresses are logical fixture placements.  This module allocates no host
RAM, leases no physical ROM bank, changes no existing audio route and emits no
ROM.  The CLI only seals the already completed in-memory source comparison.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

import port_chip_original_music_1203 as Core

ROOT = Core.ROOT
H = lambda data: sha256(data).hexdigest()
TESTED_CORE_SHA = 'ac9764f67da27816979362bbd11a126b7409ccd1e2e853420f551fbbecd87e63'
TESTED_RECEIPT_SHA = '73de481d83a8479597bee73c29442be598d834ac0e59cf51a591999aa9ceaf27'
SEGMENTS = {name: name.replace('CHIP_NATIVE_', 'CH23_ORIGINAL_')
            for name in Core.LAYOUT}
SEGMENTS.update(CHIP_NATIVE_DATA_A='CH23_ORIGINAL_DATA_A',
                CHIP_NATIVE_DATA_C='CH23_ORIGINAL_DATA_C')
STATE_IMPORTS = dict(XgLzHistory='Ch23WorkBase',
                     XgLzCopy='Ch23PointerZp',
                     XgLzPosition='Ch23MappedC5Zp',
                     XgLzDistance='Ch23MappedC1Zp')


def executable_source():
    """Only rename external state symbols and segments of the tested source."""
    text = Core.program()['source']
    for old, new in SEGMENTS.items():
        text = text.replace('"'+old+'"', '"'+new+'"')
    for old, new in STATE_IMPORTS.items():
        text = re.sub(r'\b'+old+r'\b', new, text)
    return text


def source():
    """Return complete ca65 source, including exact original data incbins.

    Root supplies the five segment placements, four state imports and four
    APU callbacks after ownership, mixer and interrupt qualification.  Imports
    here are contracts, not declarations that existing RAM may be borrowed.
    """
    plan = json.loads((ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())['chip']
    path = plan['source']
    assert '"' not in path
    return ('; Isolated Ch23 original-driver component; not included by globals.\n'
            '; Logical A/C fixture map only; no current physical PRG lease.\n'
            '.import Ch23WorkBase\n'
            '.importzp Ch23PointerZp,Ch23MappedC5Zp,Ch23MappedC1Zp\n'
            '.import Ch23HostStatus,Ch23HostStore00Y,Ch23HostStore01,Ch23HostStore05\n'
            '.export Ch23SourceInit,Ch23SourcePlay,Ch23SourceRawRequest\n'
            '; RawRequest is the original driver command entry, not a host SFX-ID map.\n'
            'Ch23SourceRawRequest=Ch23P8003\n'+executable_source()+'\n'
            '.assert Ch23Start=$d1b0,lderror,"Ch23 fixture code start changed"\n'
            '.assert Ch23End<=$df00,lderror,"Ch23 code overlaps target highs"\n'
            '.assert Ch23TargetLo=$a200,lderror,"Ch23 target-low fixture changed"\n'
            '.assert Ch23TargetHi=$df00,lderror,"Ch23 target-high fixture changed"\n'
            '.segment "CH23_ORIGINAL_DATA_A"\n'
            'Ch23DataA:\n'
            f'.incbin "{path}",128+$100,$1d00\n'
            '.assert Ch23DataA=$a300,lderror,"Ch23 data translation changed"\n'
            '.assert *=$c000,lderror,"Ch23 A data size changed"\n'
            '.segment "CH23_ORIGINAL_DATA_C"\n'
            'Ch23DataC:\n'
            f'.incbin "{path}",128+$1e00,$11b0\n'
            '.assert Ch23DataC=$c000,lderror,"Ch23 C data translation changed"\n'
            '.assert *=$d1b0,lderror,"Ch23 C data size changed"\n')


def packet():
    assert H(Path(Core.__file__).read_bytes()) == TESTED_CORE_SHA
    p = Core.program()
    layout = {SEGMENTS[name]: value for name, value in Core.LAYOUT.items()}
    fixtures = {STATE_IMPORTS[name]: value for name, value in Core.GLOBALS.items()}
    fixtures.update(Core.CALLBACKS)
    body = re.sub(r'(?m)^Ch23Source(?:Init|Play)=Ch23P[0-9A-F]+\s*$', '', executable_source())
    rebuilt = Core.assemble('\n'.join(f'{key}=${value:04x}' for key, value in fixtures.items())+'\n'+body, layout)
    images = []
    for old, code in p['images'].items():
        new = SEGMENTS[old]
        assert rebuilt['images'][new] == code, new
        images.append(dict(segment=new,logical_start=Core.LAYOUT[old][0],
                           bytes=len(code),SHA256=H(code)))
    plan = json.loads((ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())['chip']
    nsf = (ROOT/plan['source']).read_bytes()
    assert H(nsf) == Core.SOURCE_SHA
    for segment, address, offset, size in (
        ('CH23_ORIGINAL_DATA_A',0xa300,128+0x100,0x1d00),
        ('CH23_ORIGINAL_DATA_C',0xc000,128+0x1e00,0x11b0)):
        data = nsf[offset:offset+size]
        assert len(data) == size
        images.append(dict(segment=segment,logical_start=address,bytes=size,
                           SHA256=H(data),NSF_file_half_open=[offset,offset+size]))
    assert sum(row['bytes'] for row in images) == 14714
    # Logical A/C windows are disjoint and every byte is accounted for; no
    # source data pointer is guessed, deduplicated or given a different offset.
    occupied = set()
    for row in images:
        points = set(range(row['logical_start'],row['logical_start']+row['bytes']))
        assert points <= set(range(0xa000,0xe000)) and not(points & occupied)
        occupied |= points
    text = source()
    assert not any(name in text for name in ('ChNative','CHIP_NATIVE_','XgLzHistory','XgLzCopy','XgLzPosition','XgLzDistance'))
    return dict(passed=True,namespace='Ch23',ca65_source=text,source_SHA256=H(text.encode()),
                five_logical_segments=images,assembled_executable_bytes_equal_tested_core=True,
                source_init=p['symbols']['Ch23SourceInit'],
                source_play=p['symbols']['Ch23SourcePlay'],
                original_raw_request_entry=p['symbols']['Ch23P8003'],
                host_state_imports=list(STATE_IMPORTS.values()),host_APU_callbacks=Core.CALLBACKS,
                fixture_state_only=dict(work_half_open=[0x7400,0x74a4],
                    borrowed_ZP_half_open=[0x40,0x46],no_host_RAM_grant=True),
                budget=dict(code=2676,target_low_and_high_tables=86,original_data=11952,
                    deduplication='Chip and Dale share one driver/data set; no pointer-bearing source-data deduplication.',
                    exact_core_and_data=14714,two_logical8KiB_windows=16384,
                    gross_unoccupied_fixture_bytes=1670,
                    host_adapter_mixer_mapping_alignment_and_descriptors_additional=True,
                    selected_music_observed_DMC_starts=0,persistent_DMC_sample_space_for_tested_music=0,
                    other_source_commands_or_new_music_roots_require_DMC_reassessment=True,
                    actual_current_PRG_and_RAM_lease_granted=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,default=Core.OUT)
    args = ap.parse_args()
    before = args.output.read_bytes()
    assert H(before) == TESTED_RECEIPT_SHA, 'Only the stopped complete source-stage receipt may be sealed'
    q = json.loads(before)
    assert q['passed'] and len(q['stages']) == 11
    assert set(map(int,q['stages'])) == set(q['role_tracks'].values())
    assert sum(row['calls'] for row in q['stages'].values()) == 11275
    for path, digest in q['bindings'].items():
        assert H((ROOT/path).read_bytes()) == digest, path
    component = packet()
    for old, image in q['code'].items():
        code = Core.program()['images'][old]
        assert H(code) == image['SHA256'] and code.hex() == image['data']
    q.update(component_source_recipe=component,
             component_packet_sealed=True,writer_stopped_after_this_receipt=True,
             pre_seal_source_stage_receipt_SHA256=H(before),
             stage_provenance=dict(executed_core_SHA256=TESTED_CORE_SHA,
                 exact_completed_stage_objects_preserved=True,
                 seal_only_reassembles_namespace_and_checks_data=True,
                 CPU_source_cases_replayed_during_seal=0),
             cycle_accounting='Diagnostic in-memory core counts exclude host callback bodies, their RTS cost, actual mapper/mixer/IRQ costs and host save/restore. They are not native performance or a current lag acceptance.',
             integration_gates=['Root must grant current source-owned A/C ROM placement, state ownership and borrowed-ZP save/restore.',
                 'Implement and qualify the four flag/AXY-preserving APU callbacks against the actual mixer, release/pause and interrupts.',
                 'Retain common SMB world SFX; original RawRequest has no qualified host SFX-ID mapping here.',
                 'Recheck native performance before mounting; the historical v7 +28 missed-draw regression remains held.',
                 'Eleven selected music roots are tested; source role adaptation is not an original stage/event track-number claim.'],
             source_only=True,installed=False,existing_audio_routes_edited=False)
    q['bindings'][Path(__file__).relative_to(ROOT).as_posix()] = H(Path(__file__).read_bytes())
    args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('CHIP_COMPONENT_SEALED '+json.dumps(dict(passed=True,
        receipt_SHA256=H(args.output.read_bytes()),bytes=args.output.stat().st_size,
        source_cases=11275,budget=component['budget'],writer_stopped=True),separators=(',',':')),flush=True)


if __name__ == '__main__':
    main()
