"""Typed current FF score holes and packing bounds; no lease or ROM patch.

All score commands use the native one-byte counted-loop state. Every admitted
class/event request contributes its three pointer entries and full lane graph.
The literal primer and all frequency/rhythm/envelope tables remain protected.
Only addresses, sizes and hashes are retained in one compact numeric receipt.
"""
from pathlib import Path
import json

import compose_ff_class_music_1211 as C
import compose_scrooge_fast_1212 as Current

ROOT, H, off, Core = C.ROOT, C.H, C.off, C.Core
OUT = ROOT / 'build/ff-space-1212/receipt.json'
CURRENT = '49c43b0fa56d658f24d90db10f95c3d694e3bd48c547862752910734a3b2b5f8'


def ranges(values):
    result = []
    for at in sorted(values):
        if result and result[-1][1] == at:
            result[-1][1] += 1
        else:
            result.append([at, at + 1])
    return result


def graph(bank, requests):
    read, nodes, relocations = set(), {}, set()
    lanes, directory = [], set()
    def byte(pc):
        assert 0x8000 <= pc < Core.SCORE_STOP, ('Score escaped', hex(pc))
        read.add(pc)
        return bank[pc - 0x8000]
    def word(pc):
        return byte(pc) | byte(pc + 1) << 8
    for request in sorted(requests):
        root = 0x8000 + (request - 0x41) * 8
        assert 0x41 <= request <= 0x58
        for channel in range(3):
            at = root + channel * 2
            start = word(at)
            directory.update((at, at + 1))
            relocations.add(at)
            pc, counter, seen = start, 0, {}
            notes = taken = fallthrough = 0
            for _ in range(100000):
                key = pc, counter
                if key in seen:
                    prior = seen[key]
                    ending = dict(cycle=True, notes_in_cycle=notes-prior[0], cycle_states=len(seen)-prior[1])
                    break
                seen[key] = notes, len(seen)
                op = byte(pc)
                length = 3 if 0xd0 <= op <= 0xd7 else 2 if op == 0xf8 else 1
                for at in range(pc + 1, pc + length):
                    byte(at)
                definition = dict(op=op, length=length)
                assert pc not in nodes or nodes[pc] == definition
                nodes[pc] = definition
                if op == 0xff:
                    ending = dict(cycle=False, terminates=True)
                    break
                if op < 0xc0:
                    notes += 1
                if 0xd0 <= op <= 0xd7:
                    relocations.add(pc + 1)
                    target = word(pc + 1)
                    assert 0x8000 <= target < Core.SCORE_STOP
                    # B217: initial zero counter loads command&7 and jumps.
                    # A nonzero counter decrements; only zero falls through.
                    if counter:
                        counter -= 1
                        if not counter:
                            pc += length
                            fallthrough += 1
                            continue
                    else:
                        counter = op & 7
                    pc = target
                    taken += 1
                else:
                    pc += length
            else:
                raise AssertionError(('Graph bound', request, channel))
            lanes.append(dict(request=request, channel=channel, start=start, states=len(seen),
                              notes=notes, loop_taken=taken, loop_fallthrough=fallthrough, **ending))
    return dict(read=read, nodes=nodes, relocations=relocations, lanes=lanes, directory=directory)


def span(lo, hi):
    a = lo + 0x2000
    return dict(virtual=[lo, hi], bank=48, A=[a, a+hi-lo], C=[lo+0x4000, hi+0x4000],
                file=[off(48, a), off(48, a)+hi-lo], bytes=hi-lo)


def run():
    raw = C.Joint.ROM.read_bytes()
    assert H(raw) == CURRENT, ('Exact current image required', H(raw))
    paths = (Path(__file__), Path(C.__file__), Path(Core.__file__), Core.SOURCE,
             Path(C.FF.__file__), Path(C.FF.Compact.__file__), Path(Current.__file__))
    bindings = {str(p.resolve()): H(p.read_bytes()) for p in paths}
    original, bank = Core.original()
    p, host = C.program(), Current.program()
    code, symbols = p['core'], p['core']['symbols']
    mounted = []
    for name, blob in code['images'].items():
        at = next(r['pc'] for r in code['instructions'] if r['segment'] == name)
        # The class patch replaces two Init dispatch bytes, not the core.
        expected = bytearray(blob)
        if name == 'FF_DISPATCH':
            for shift, label in ((0, 'FfCallLo'), (8, 'FfCallHi')):
                expected[symbols[label]+4-at] = ((p['selector_pc']-1)>>shift)&255
        assert raw[off(47, at):off(47, at)+len(expected)] == expected, ('FF changed', name)
        mounted.append(dict(bank=47, C=[at,at+len(blob)], bytes=len(blob), SHA256=H(expected)))
    selector = p['selector']['images']['FF_CLASS']
    at = p['selector_pc']
    assert raw[off(47,at):off(47,at)+len(selector)] == selector
    mounted.append(dict(bank=47,C=[at,at+len(selector)],bytes=len(selector),SHA256=H(selector)))
    score = bank[:Core.SCORE_STOP-0x8000]
    assert raw[off(48,0xa000):off(48,0xa000)+len(score)] == score
    # The current A102 uses the exact FF host role table (class roles1..7
    # are selected inside47). Do not silently inherit an old request list.
    table = host['symbols']['FfHostTracks']
    tracks = list(raw[off(102,table):off(102,table)+12])
    assert tracks == p['tracks']
    admitted = set(sum(C.AREAS, ())) | set(tracks)
    g = graph(bank, admitted)
    # Complete source reader classification. The two indirect loads are
    # directories/score/envelope/frequency/rhythm; only18 reads commands.
    decoded = Core.decode(bank)
    indirect = [dict(PC=pc, pointer=q['value']) for pc,q in sorted(decoded.items()) if q['mode']=='iny']
    assert {r['pointer'] for r in indirect} == {0x10,0x18}
    assert {pc for pc,q in decoded.items() if q['mode']=='iny' and q['value']==0x18} == {0xb1a5,0xb1f7,0xb237,0xb23e}
    direct=[]
    for pc,q in sorted(decoded.items()):
        value=q['value']
        if q['mode'] not in ('abs','abx','aby') or value is None or value<0x8000 or q['name'] in ('JSR','JMP'):
            continue
        assert q['name'] in ('LDA','ADC') and 0xb000 <= value < Core.DATA_STOP, (pc,q)
        direct.append(dict(PC=pc, base=value, mode=q['mode']))
    # Exact source command grammar and its only pointer producers are pinned
    # to the immutable component source and full decoded command dispatcher.
    grammar=dict(note=[0,0xc0], rest=[0xc0,0xd0], counted_jump=[0xd0,0xd8],
                 frequency=[0xd8,0xe0], envelope=[0xe0,0xf0], ignored=[0xf0,0xf8],
                 tempo=0xf8, rhythm=[0xf9,0xff], terminal=0xff)
    holes=[span(lo,hi) for lo,hi in ranges(set(range(0x8000,Core.SCORE_STOP))-g['read'])]
    # All tables/primer are retained unchanged, even when some actual command
    # choices do not select them. This avoids claiming detached table holes.
    table_bytes=8+Core.DATA_STOP-0xb2f3
    ff_bytes=sum(r['bytes'] for r in mounted)
    pool=C.Parent.authority()['packing']['remaining_free_fragments']
    authenticated=[]
    for entry in pool:
        lo,hi=entry['span']
        for b in (47,48):
            a,z=max(lo,off(b,0xc000)),min(hi,off(b,0xc000)+8192)
            if a<z:authenticated.append(dict(bank=b,file=[a,z],C=[0xc000+a-off(b,0xc000),0xc000+z-off(b,0xc000)],bytes=z-a))
    # Current later scores are excluded even where the original FF-era pool
    # listed room. Check every proposed score byte is still original literal.
    current_fragments=[]
    for owner,key in (('scrooge','sc'),('parodius','pa')):
        if key not in host:continue
        for r in host[key].get('fragments',()):
            pos=r.get('offset',off(r['bank'],r['PC']))
            current_fragments.append((pos,pos+len(r['data']),owner))
    for r in holes:
        lo,hi=r['file']
        assert all(max(lo,a)>=min(hi,z) for a,z,_ in current_fragments)
        assert raw[lo:hi]==bank[r['virtual'][0]-0x8000:r['virtual'][1]-0x8000]
    # Relocating a command fragment must preserve each complete command and
    # rewrite the absolute header/jump pointers. Contiguous typed ranges give
    # a conservative no-dedup packed byte count, not a working relocation.
    packed=len(g['read'])
    total=packed+ff_bytes
    result=dict(passed=True,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,patch_implemented=False,
        current_SHA256=H(raw),source_ROM_SHA256=H(original),source_bank=13,bindings=bindings,
        FF_mounts=mounted,score_mount=dict(bank=48,A=[0xa000,0x2000+Core.SCORE_STOP],bytes=len(score)),
        current_host_table=dict(bank=102,PC=table,requests=tracks),class_requests=[list(a) for a in C.AREAS],
        admitted_requests=sorted(admitted),grammar=grammar,indirect_reader_sites=indirect,direct_reader_sites=direct,
        pointer_producers=dict(directory='8000+8*(request-41)+channel*2,channels0..2',
          command='D0..D7 little-endian target with persistent native byte counter',
          frequency=[0xb2f3,0xb359],rhythm=[0xb359,0xb3b9],tempo=[0xb3b9,0xb3c9],envelope=[0xb3c9,0xb5c9],
          null_envelope_RAM=[0,32]),
        source_primer_and_all_tables_preserved_bytes=table_bytes,typed_command_heads=len(g['nodes']),
        typed_states=sum(r['states'] for r in g['lanes']),lanes=g['lanes'],
        directory_bytes=len(g['directory']),score_union_bytes=packed,
        conditional_candidate_bytes=len(score)-packed,candidate_spans=holes,
        candidate_spans_at_least64=[r for r in holes if r['bytes']>=64],
        largest_contiguous_bytes=max((r['bytes'] for r in holes),default=0),
        packing=dict(no_dedup_live_score_bytes=packed,existing_FF_core_dispatch_selector_bytes=ff_bytes,
          core_includes_all_tables=True,combined_payload_bytes=total,
          score_bank_tail_if_packed=8192-packed,
          combined_single_bank_slack=8192-total,
          full_bank_release_possible_by_byte_count=total<=8192,
          bank47_and48_original_authenticated_pool=authenticated,
          implemented=False,requires_both_score_readers_and_root_jump_pointer_translation=True),
        before_any_lease=['Confirm no native/public FF request outside these18 admitted request IDs.',
          'New source-only packed score component must preserve every command and typed pointer target.',
          'Rebind all54 retained packet extents and later named payload owners before any bank-wide move.',
          'Poison/read-fetch traps, all-role/NMI/IRQ/foreign-owner proof and native acceptance remain required.'])
    for path,digest in bindings.items():assert H(Path(path).read_bytes())==digest,path
    assert C.Joint.ROM.read_bytes()==raw
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('FF_SPACE_DONE '+json.dumps(dict(requests=len(admitted),live_score=packed,holes=len(score)-packed,
      largest=result['largest_contiguous_bytes'],combined_bytes=total,receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':run()
