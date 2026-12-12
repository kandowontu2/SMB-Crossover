"""Bounded original Darkwing music study; no host hooks or ROM output.

Every selected request starts from an initialized original NSF. Loop closure
includes ALL source RAM, including inactive stack history, APU image and maps.
The second entire period must reproduce the ordered writes and exact state.
An unsuccessful request is retained as a blocker, never an approximate loop.
Default output is stdout; --output writes one aggregate in an owned build root.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

import port_ready_nsf_music_1203 as Ready

ROOT = Ready.ROOT
H = lambda b: sha256(b).hexdigest()


def state(memory):
    return (bytes(list.__getitem__(memory, slice(0, 0x800)))
            + bytes(list.__getitem__(memory, slice(0x6000, 0x8000)))
            + bytes(memory.apu) + bytes(memory.maps))


def ranges(values):
    rows = []
    for value in sorted(values):
        if rows and rows[-1][1] == value:
            rows[-1][1] += 1
        else:
            rows.append([value, value + 1])
    return rows


def track(raw, song, bound, samples):
    shared = Ready.Shared
    m = Ready.InitializedNSFBus(raw, samples)
    c = shared.NesMPU(memory=m)
    load, init, play = struct.unpack_from('<HHH', raw, 8)
    assert (load, init, play) == (0x8000, 0x8003, 0x8000)
    m.commands = []
    initial, init_cycles, heads = shared.call(c, init, song - 1)
    initial_commands = tuple(m.commands)
    all_heads = set(heads)
    seen, frames, costs = {}, [], []
    first = None
    for tick in range(bound + 1):
        key = state(m)
        if key in seen:
            first = seen[key]
            break
        seen[key] = tick
        m.commands = []
        original, cost, heads = shared.call(c, play)
        assert tuple((a, v) for a, v in m.commands if a != 0x401b) == original
        all_heads.update(heads)
        frames.append(tuple(m.commands))
        costs.append(cost)
        if tick and tick % 3000 == 0:
            print('DARKWING_PROGRESS ' + json.dumps(dict(song=song, calls=tick)), flush=True)
    row = dict(source_track=song, bounded_play_calls=len(frames),
               complete_RAM_including_stack_APU_maps=True,
               init_cycles=init_cycles,
               mean_play_cycles=sum(costs) / len(costs), peak_play_cycles=max(costs),
               source_executed_instruction_heads=len(all_heads),
               source_executed_head_ranges_half_open=ranges(all_heads),
               observed_ROM_read_ranges_half_open=ranges(m.rom_reads),
               observed_RAM_read_ranges_half_open=ranges(m.ram_reads),
               observed_RAM_write_ranges_half_open=ranges(m.ram_writes),
               initial_ordered_APU=initial,
               source_payload_bytes=len(raw) - 128,
               no_ROM_writes=not m.bad_writes, no_unmodeled_IO_reads=not m.io_reads,
               ordered_APU_writes=len(initial) + sum(sum(a != 0x401b for a, v in f) for f in frames))
    if first is None:
        row.update(passed=False, blocker=f'No exact complete-state repeat within {bound} calls',
                   approximate_loop_rejected=True)
        return row
    loop = frames[first:]
    for expected in loop:
        m.commands = []
        original, _, heads = shared.call(c, play)
        assert tuple(m.commands) == expected, ('Second period', song)
        assert tuple((a, v) for a, v in expected if a != 0x401b) == original
        all_heads.update(heads)
    assert state(m) == key
    intro = list(frames[:first])
    if not intro:
        intro = [frames[0]]
        loop = frames[1:] + frames[:1]
    intro[0] = initial_commands + intro[0]
    streams = []
    for kind, rows in [('intro', intro), ('loop', loop)]:
        data = Ready.Template.encode(rows)
        packed = shared.lz(data)
        assert shared.unlz(packed, len(data)) == data
        assert Ready.Template.decode(data) == rows
        streams.append(dict(kind=kind, raw_bytes=len(data), packed_bytes=len(packed),
                            SHA256=H(packed), data=packed.hex()))
    row.update(passed=True, first_repeat_frame=first, period=len(frames) - first,
               second_entire_period_exact=True, source_state_SHA256=H(key),
               compiled_streams=streams, packed_bytes=sum(x['packed_bytes'] for x in streams),
               source_executed_instruction_heads=len(all_heads),
               source_executed_head_ranges_half_open=ranges(all_heads))
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bound', type=int, default=18000)
    p.add_argument('--songs', type=int, nargs='+')
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    assert 1 <= args.bound <= 18000
    plan_path = ROOT / 'reference/new-roster-audio/playlist-plan.json'
    spec = json.loads(plan_path.read_bytes())['darkwing']
    source = ROOT / spec['source']
    raw = source.read_bytes()
    assert H(raw) == spec['source_sha256']
    assert len(raw) == 16384 and raw[123] == 0 and not any(raw[112:120])
    songs = sorted(set(spec['tracks'].values()))
    if args.songs:
        assert set(args.songs) <= set(songs)
        songs = sorted(set(args.songs))
    result = dict(passed=False, source_only=True, Mesen=False, ROM_files=0,
                  host_integration_qualified=False, host_RAM_or_PRG_lease_granted=False,
                  identities=['DARKWING DUCK'], original_NSF_SHA256=H(raw),
                  original_NSF_payload_bytes=len(raw)-128, source_API=dict(load=0x8000, init=0x8003, play=0x8000),
                  role_tracks=spec['tracks'], songs={}, samples=[],
                  original_driver_comparison='Whole NSF payload is a safe size upper bound; observed instruction/read footprint is a lower bound, not a static relocation closure.',
                  bindings={q.relative_to(ROOT).as_posix(): H(q.read_bytes()) for q in
                            (Path(__file__), Path(Ready.__file__), Path(Ready.Template.__file__),
                             Path(Ready.Shared.__file__), source, plan_path)})
    samples = {}
    with Ready.Shared.Strict.strict_context():
        for song in songs:
            row = track(raw, song, args.bound, samples)
            result['songs'][str(song)] = row
            result['samples'] = Ready.Template.sample_rows(samples)
            result['passed'] = len(result['songs']) == len(set(spec['tracks'].values())) and all(x['passed'] for x in result['songs'].values())
            if args.output:
                assert args.output.resolve().is_relative_to((ROOT/'build').resolve())
                args.output.write_text(json.dumps(result, separators=(',', ':'))+'\n')
            print('DARKWING_RESULT ' + json.dumps({k:v for k,v in row.items() if k not in
                  ('compiled_streams','source_executed_head_ranges_half_open','observed_ROM_read_ranges_half_open',
                   'observed_RAM_read_ranges_half_open','observed_RAM_write_ranges_half_open')}, separators=(',', ':')), flush=True)
    chunks = {bytes.fromhex(s['data']) for q in result['songs'].values() for s in q.get('compiled_streams',[])}
    print('DARKWING_FINAL ' + json.dumps(dict(passed=result['passed'], unique_packed_music_bytes=sum(map(len,chunks)),
          source_payload_bytes=len(raw)-128, sample_tokens=len(samples), sample_bytes=sum(x['bytes'] for x in result['samples']),
          completed_songs=len(result['songs']), all_declared_songs=len(set(spec['tracks'].values())),
          output_files=int(bool(args.output)), host_lease=False), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
