"""Narrow A7AC..A7B2 read-ownership proof for continuous WWF music.

One numeric aggregate. Original command/repeat graph is reused in memory;
no game data, binary, emulator output, gate or existing source is written.
"""
from collections import Counter, deque
from hashlib import sha256
from pathlib import Path
import inspect
import json
import textwrap

from verify_native_relocation import NesMPU
import compose_wwf_packet_1212 as Packet
import compose_wwf_continuous_1212 as Current
import check_shared_wwf_readmapped_extent_1203 as Extent

ROOT, H = Packet.ROOT, Packet.H
OUT = ROOT / 'build/wwf-table-slot-1212/receipt.json'
LO, HI = 0xa7ac, 0xa7b2
MUSIC = (1, 2, 4, 5, 6, 7)


def graph(a1):
    source = inspect.getsource(Extent.qualify)
    body = source.split('    reads=set();mapped=set();commands=Counter()', 1)[1]
    body = '    reads=set();mapped=set();commands=Counter()' + body.split('    support=', 1)[0]
    body = textwrap.dedent(body)
    word = 'def word(addr):return byte(addr)|(byte(addr+1)<<8)'
    assert body.count(word) == 1
    body = body.replace(word, 'def word(addr):\n directory_reads.update((addr,addr+1))\n return byte(addr)|(byte(addr+1)<<8)')
    text = 'def walk(a1):\n high=a1[0x6fa:0x16e8]\n low=a1[0x16e8:0x1fa7]\n directory_reads=set()\n'
    text += textwrap.indent(body, ' ') + '\n'
    text += ' return reads,mapped,directory_reads,len(states),commands,roots,repeat_edges,stops,max_y\n'
    scope = dict(Counter=Counter, deque=deque, THEMES=Extent.THEMES, FOOTER=Extent.FOOTER)
    exec(compile(text, str(Path(__file__)) + ':derived_frozen_graph', 'exec'), scope)
    return scope['walk'](a1), H(text.encode())


def mapped(at):
    return 0xa6fa + at - 0xe84e if at >= 0xe84e else 0xb6e8 + at - 0x8018


class Bus(list):
    def __init__(self, a1):
        super().__init__([0] * 65536)
        list.__setitem__(self, slice(0xa000, 0xc000), a1)
        self.table_reads = set()
    def __getitem__(self, at):
        if isinstance(at, int) and LO <= at < HI:
            self.table_reads.add(at)
        return list.__getitem__(self, at)


def selector(a1, p):
    s = p['symbols']
    cases = 0
    reached = set()
    for actor in range(6):
        for area in range(32):
            for prior in (0, *MUSIC):
                for carry in (0, 1):
                    m = Bus(a1)
                    m[s['WfState'] + 0x2b] = actor
                    m[s['WfAudioScratch']] = prior
                    c = NesMPU(memory=m, pc=s['WfPick'])
                    c.a, c.x, c.y, c.p, c.sp = area, 0x81, 0xa5, 0x24 | (2 if not area else 0) | carry, 0xfd
                    c.stPushWord(0x7eff)
                    for _ in range(100):
                        if c.pc == 0x7f00:
                            break
                        assert not LO <= c.pc < HI, 'Data table executed'
                        c.step()
                    else:
                        raise AssertionError('Selector bound')
                    assert c.sp == 0xfd and c.a in MUSIC and m[s['WfAudioScratch']] == c.a
                    assert m.table_reads <= set(range(LO, HI))
                    reached.update(m.table_reads)
                    cases += 1
    assert reached == set(range(LO, HI))
    return cases, reached


def run():
    source_paths = (Path(__file__), Path(Current.__file__), Path(Current.First.__file__), Path(Packet.__file__), Path(Extent.__file__))
    bindings = {str(p.resolve().relative_to(ROOT)): H(p.read_bytes()) for p in source_paths}
    installed = Packet.ROM.read_bytes()
    raw = installed if H(installed) == Packet.PARENT else Packet.inverse(installed)
    assert H(raw) == Packet.PARENT
    p = Current.program()
    image = Current.compose(raw)
    assert Current.inverse(image) == raw
    a1 = image[Packet.A1_START:Packet.A1_END]
    old_a1 = Packet.source_a1()
    assert tuple(Current.THEMES) == tuple(Extent.THEMES)
    assert set(Current.THEMES) == set(MUSIC)
    assert a1[LO - 0xa000:HI - 0xa000] == bytes(Current.THEMES)
    assert Current.TABLE == LO and LO == 0xa6fa + 0xe900 - 0xe84e
    old, digest = graph(old_a1)
    new, new_digest = graph(a1)
    assert digest == new_digest
    old_reads, old_mapped, old_dirs, old_states, old_commands, old_roots, old_repeats, old_stops, old_max = old
    reads, stream, directories, states, commands, roots, repeats, stops, max_y = new
    assert old_reads == reads and old_mapped == stream and old_dirs == directories
    assert old_states == states and old_commands == commands and old_roots == roots and old_repeats == repeats and old_stops == stops
    directory_mapped = {mapped(at) for at in directories}
    slot = set(range(LO, HI))
    assert not slot & (stream | directory_mapped)
    assert all(a1[at - 0xa000] == old_a1[at - 0xa000] for at in stream | directory_mapped)
    # The music directory's eight-byte requests are indexed only by the
    # six admitted IDs. The inherited graph independently follows every
    # resulting command/repeat edge and all13 source SFX entry points.
    music_dirs = {0xe900 + theme * 8 + n for theme in MUSIC for n in range(8)}
    sfx_dirs = set(range(0xe84e, 0xe84e + 26))
    assert directories == music_dirs | sfx_dirs
    # Direct ROM data readers are precisely the13-SFX pointer directory.
    source_program = Packet.source_program()
    direct = [r for r in source_program['instructions'] if r['op'] in ('LDA','LDX','LDY','ADC','SBC','AND','ORA','EOR','CMP','CPX','CPY','BIT')
              and r['mode'] in ('abs','abx','aby') and 0xa6fa <= r['operand'] < 0xbfa7]
    assert [(r['pc'], r['mode'], r['operand']) for r in direct] == [(0xa09d, 'aby', 0xa6fa), (0xa0a3, 'aby', 0xa6fb)]
    direct_targets = set()
    for r in direct:
        direct_targets.update(r['operand'] + 2 * effect for effect in range(13))
        i = r['pc'] - 0xa000
        assert a1[i:i + 3] == old_a1[i:i + 3]
    assert not direct_targets & slot
    # All the original driver's stores, including every indexed byte,
    # exclude the raw-theme latch; only the new selector publishes it.
    scratch = source_program['symbols']['WfAudioScratch']
    stores = {'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
    latch_writers = []
    for r in source_program['instructions']:
        if r['op'] not in stores or r['mode'] == 'acc':
            continue
        at = r.get('operand')
        if at is None:
            continue
        extent = range(at, at + 256) if r['mode'] in ('abx','aby') else (at,)
        if scratch in extent:
            latch_writers.append(r['pc'])
    assert not latch_writers and old_a1[scratch - 0xa000] == 0
    table_loads = [r for r in p['instructions'] if r['op'] == 'LDA' and r['mode'] == 'abx' and r['operand'] == LO]
    assert len(table_loads) == 1
    assert not any(LO <= r['pc'] < HI for r in p['instructions'])
    cases, covered = selector(a1, p)
    for path, expected in bindings.items():
        assert H((ROOT / path).read_bytes()) == expected, path
    result = dict(passed=True, source_only=True, ROM_files=0, Mesen=False, installed=False,
        parent_SHA256=H(raw), candidate_SHA256=H(image), bindings=bindings,
        relocated_table_CPU=[LO, HI], relocated_table_file=[Packet.A1_START + LO - 0xa000, Packet.A1_START + HI - 0xa000],
        source_virtual=[0xe900, 0xe906], original_request0_pointer_block=[0xa7ac, 0xa7b4],
        unused_request3_pointer_block=[0xa7c4, 0xa7cc], admitted_music_requests=list(MUSIC),
        initialized_source_SFX_requests=13, stream_graph_states=states, graph_roots=len(roots),
        stream_read_addresses=len(stream), pointer_directory_read_addresses=len(directories),
        command_counts=dict(commands), repeat_edges=len(repeats), stop_commands=len(stops), maximum_command_Y=max_y,
        data_and_directory_reads_into_slot=0, direct_SFX_targets_into_slot=0,
        original_audio_latch_writers=0, selector_cases=cases,
        intended_selector_table_load_PC=table_loads[0]['pc'], selector_table_bytes_covered=len(covered),
        graph_before_after_addresses_roots_commands_repeats_identical=True,
        every_retained_driver_data_read_byte_literal=True, derived_graph_SHA256=digest,
        source_driver_SHA256=Packet.A1_SHA256,
        scope='A7AC..A7B2 is safe for the six-byte table under admitted six-theme/13-SFX initialized source APIs; selector is its only new reader.',
        conditions=['Constructed wrestler identity0..5, A1 cold scratch0=0, private raw-theme latch maintained by the selector.',
            'No request0 or3 admitted; no arbitrary direct InitTrack/corrupt command/metadata/savestate domain.',
            'The six-byte table is data and is not executable selector space; all six packet cookies must regenerate.',
            'Full music/pause/IRQ/native equivalence remains with the owning continuous composer checks.'])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('WWF_TABLE_SLOT_DONE ' + json.dumps(dict(candidate_SHA256=H(image), states=states,
        selector_cases=cases, driver_reads_into_slot=0, receipt_SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    run()
