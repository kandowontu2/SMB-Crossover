"""Current FF-bank compaction and exact source-owned music-space receipt.

No ROM file or installation. move(image) is an explicit in-memory journal:
it relocates only the FF dispatch and retargets its private caller. The bank
binding and current typed consumer bindings permit composition over a later
parent retaining these bytes, including the proposed Quick successor.
"""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import json

import compose_ff_class_music_1211 as FF
import compose_ff_transport_1212 as Transport
import component_sunny_joint_host_1212 as Host
import check_shared_tail_residency_1130 as Residency
from verify_native_relocation import NesMPU

ROOT, off = FF.ROOT, FF.off
H = lambda b: sha256(b).hexdigest()
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
OUT = ROOT / 'build/music-space-1213/receipt.json'
CURRENT = '00b68b6c6e0cf9e0796f8af43e3e61fee86077a298c702a6b32dd97f44e092dd'
QUICK = 'd908c53272151bbb1030ef389f5f5c42965c063f09f55b37094bac383934f761'
BANK47 = '124703860379a9dc6a52a5312fc56dd042255f29369c513bed52df030b3c2988'
OLD, NEW, FREE, END = 0xcee2, 0xc7d2, 0xc800, 0xe000


@lru_cache(None)
def component():
    p = FF.program()
    core = p['core']
    sy = core['symbols']
    transport = Transport.program()
    assert (len(core['images']['FF_CORE']), p['selector_pc'],
            len(p['selector']['images']['FF_CLASS'])) == (1912, 0xc778, 67)
    assert transport['symbols']['FfTransport'] == 0xc7bb
    assert len(transport['images']['FF_TRANSPORT']) == 23
    old = bytearray(core['images']['FF_DISPATCH'])
    assert len(old) == 46 and sy['FfHostDispatch'] == OLD
    # FF class selection replaced only the mode-4 target in this dispatcher.
    for label, shift in (('FfCallLo', 0), ('FfCallHi', 8)):
        old[sy[label] + 4 - OLD] = ((p['selector_pc'] - 1) >> shift) & 255
    dispatch = FF.Joint.WRITERS.split('JDispatch:', 1)[1].split('JSmb3Start:', 1)[0]
    dispatch = dispatch.replace('JCallHi', 'MovedFfCallHi').replace('JCallLo', 'MovedFfCallLo')
    tables = bytes(old[sy['FfCallLo'] - OLD:])
    assert len(tables) == 12
    source = '.segment "FF_MOVED_DISPATCH"\nMovedFfDispatch:' + dispatch
    source += 'MovedFfCallLo:\n.byte ' + ','.join(map(str, tables[:6])) + '\n'
    source += 'MovedFfCallHi:\n.byte ' + ','.join(map(str, tables[6:])) + '\n'
    assembled = FF.Core.assemble(FF.Joint.declarations(p['symbols']) + source,
                                 {'FF_MOVED_DISPATCH': (NEW, 46)})
    moved = bytes(assembled['images']['FF_MOVED_DISPATCH'])
    assert len(moved) == 46 and NEW + len(moved) == FREE
    # No absolute operand except the dispatch's two own table references moves.
    changes = [i for i, (x, y) in enumerate(zip(old, moved)) if x != y]
    expected = []
    for row in core['instructions']:
        if row['segment'] == 'FF_DISPATCH' and row['op'] == 'LDA' and row['mode'] == 'abx':
            if row['operand'] == 0x0102:
                continue
            assert row['operand'] in (sy['FfCallLo'], sy['FfCallHi']), row
            expected.extend((row['pc'] - OLD + 1, row['pc'] - OLD + 2))
    assert changes == expected
    private = bytes(transport['images']['FF_TRANSPORT'])
    assert private[:3] == b'\x20' + OLD.to_bytes(2, 'little')
    return dict(ff=p, transport=transport, old=bytes(old), moved=moved,
                assembled=assembled, source=source, changed_operands=changes)


def binding(raw):
    """Fail closed on the complete music bank and actual current FF ingress."""
    assert len(raw) == 2097168 and raw[:4] == b'NES\x1a'
    assert H(raw[off(47, 0xc000):off(47, 0xc000) + 8192]) == BANK47
    p = component()
    ff, core = p['ff'], p['ff']['core']
    sections = [(0xc000, core['images']['FF_CORE']),
                (ff['selector_pc'], ff['selector']['images']['FF_CLASS']),
                (0xc7bb, p['transport']['images']['FF_TRANSPORT']), (OLD, p['old'])]
    for pc, data in sections:
        assert raw[off(47, pc):off(47, pc) + len(data)] == bytes(data), hex(pc)
    # The whole candidate bank came from the authenticated source-only pool.
    q = FF.Parent.authority()
    pool = q['packing']['remaining_free_fragments']
    assert any(a <= off(47, 0xc000) and off(47, 0xc000) + 8192 <= z
               for a, z in (r['span'] for r in pool))
    assert all(not (max(off(47, 0xc000), r['new_span'][0]) <
                       min(off(47, 0xc000) + 8192, r['new_span'][1]))
               for r in q['packing']['placements'])
    unchanged = []
    for a, z in ((NEW, OLD), (OLD + len(p['old']), END)):
        expected = FF.Joint.source_music(off(47, a), z - a)
        actual = raw[off(47, a):off(47, a) + z - a]
        assert actual == expected, ('Unknown current bank47 owner', hex(a), hex(z))
        unchanged.append(dict(C=[a, z], bytes=z-a, SHA256=H(actual)))
    # Bind every actual host section, including the only mode-4 and mode-5
    # producers and the concrete FF bridge calls. Source APIs exclude stale
    # savestates, arbitrary map values and manufactured JMode tuples.
    host = Host.program()
    host_sections = []
    for name, data in host['a']['images'].items():
        pc = host['slots'][name][0]
        assert raw[off(102, pc):off(102, pc) + len(data)] == bytes(data), name
        host_sections.append(dict(name=name, A=[pc, pc+len(data)], SHA256=H(data)))
    source = host['sources']['a']
    assert 'JInitFf:\nldx JParam\nlda FfHostTracks,x\nsta JParam\nlda #4\nsta JMode\nlda JExpectedTag\nsta XgAudioCharacter\njsr JFfCallBridge' in source
    assert 'JFfPlay:\nlda #5\nsta JMode\njsr JFfCallBridge' in source
    # This installed bridge patch makes both modes bypass the generic
    # bank-specific CEE2 dispatch. Its sole FF dispatch caller is C7BB.
    e = bytearray(ff['e']['images']['JBRIDGE'])
    hook = p['transport']['hook_PC']
    e[hook-0xfd80:hook-0xfd80+3] = b'\x4c\xbb\xc7'
    for bank in (109, 110):
        assert raw[off(bank, 0xfd80):off(bank, 0xfd80)+len(e)] == e
    # Fresh registered descriptors cannot establish an independent bank47
    # executable entry or raw music root. The prior initialized source-pool
    # ownership proof remains the authority for cross-bank stream interiors.
    desc = raw[off(38, 0xc0fc):off(38, 0xc0fc)+198]
    assert all((b & 127) != 47 for b in desc[:66])
    bank79 = raw[off(79, 0xa000):off(79, 0xa000)+8192]
    assert all(bank79[0x1a33+bank79[0x1975+i]] & 127 != 47 for i in range(144))
    rda=[(name,i,raw[bo+i]&127,raw[ho+i])for name,count,bo,ho in Residency.RDA_TABLES for i in range(count)]
    assert len(rda)==224 and all(row[2]!=47 for row in rda)
    return dict(bank47_SHA256=BANK47, authenticated_whole_bank_pool=True,
                retained_legacy_stream_intersections=0, current_legacy66_roots_in47=0,
                current_public144_entries_in47=0, source_preimage_spans=unchanged,
                current_RDA224_entries_in47=0,RDA_SHA256=H(json.dumps(rda,separators=(',',':')).encode()),
                exact_current_host_sections=host_sections,
                FF_modes=[4,5], FF_E_banks=[109,110], bridge_final_JMP=hook,
                only_FF_dispatch_inbound=dict(bank=47, C=0xc7bb, instruction='JSR $CEE2'),
                generic_CEE2_calls='Retained for Kirby/SMB3/DW in their own C banks; initialized FF modes take the private transport.')


def journal(raw):
    binding(raw)
    p = component()
    return (
        (off(47, 0xc7bc), OLD.to_bytes(2, 'little'), NEW.to_bytes(2, 'little')),
        (off(47, NEW), FF.Joint.source_music(off(47, NEW), 46), p['moved']),
        (off(47, OLD), p['old'], FF.Joint.source_music(off(47, OLD), 46)),
    )


def move(raw):
    """Reversible in-memory compaction, deliberately no ROM-file writer."""
    out = bytearray(raw)
    for at, before, after in journal(raw):
        assert out[at:at+len(before)] == before
        out[at:at+len(after)] = after
    return bytes(out)


def inverse(image):
    p = component()
    out = bytearray(image)
    rows = ((off(47, 0xc7bc), OLD.to_bytes(2, 'little'), NEW.to_bytes(2, 'little')),
            (off(47, NEW), FF.Joint.source_music(off(47, NEW), 46), p['moved']),
            (off(47, OLD), p['old'], FF.Joint.source_music(off(47, OLD), 46)))
    for at, before, after in rows:
        assert out[at:at+len(after)] == after
        out[at:at+len(before)] = before
    result = bytes(out)
    binding(result)
    return result


def dispatch_controls(raw, moved):
    p = component()
    sy = p['ff']['core']['symbols']
    hs = Host.program()['symbols']
    memories = []
    for image in (raw, moved):
        mem = bytearray(65536)
        mem[0xc000:0xe000] = image[off(47, 0xc000):off(47, 0xc000)+8192]
        memories.append(mem)
    digest = sha256()
    cases = 0
    for mode in (4,5):
        target = (p['ff']['selector_pc'] if mode == 4 else sy['FfPB000'])
        for param in range(256):
            for flags in (0,1,4,8,0x40,0x80,0xcf,0xff):
                for regs in ((0,0,0),(255,127,233),(37,211,93)):
                    results = []
                    for entry,mem in zip((OLD, NEW), memories):
                        mem[hs['JMode']], mem[hs['JParam']] = mode, param
                        mem[0x100:0x200] = bytes([0xa7])*256
                        c = NesMPU(memory=mem, pc=entry)
                        c.a,c.x,c.y,c.p,c.sp = *regs,flags,0xd7
                        c.stPushWord(0x5aff)
                        for _ in range(40):
                            if c.pc == target: break
                            c.step()
                        else: raise AssertionError('Dispatch target bound')
                        results.append((c.a,c.x,c.y,c.p,c.sp,c.processorCycles,bytes(mem[0x100:0x200])))
                    assert results[0] == results[1]
                    digest.update(bytes((mode,param,flags,*results[0][:5])))
                    cases += 1
    return dict(passed=True,paired_cases=cases,parameter_domain=[0,256],
                modes=[4,5],P_samples=8,AXY_samples=3,entry_target_AXYP_SP_stack_cycles_exact=True,
                trace_SHA256=digest.hexdigest())


def playback_controls(raw, moved):
    """Run the unchanged actual FF code through both dispatch placements."""
    p = component()
    hs = Host.program()['symbols']
    memories=[]
    for image in (raw,moved):
        mem=bytearray(65536)
        for bank,start in ((48,0xa000),(47,0xc000),(127,0xe000)):
            mem[start:start+8192]=image[off(bank,start):off(bank,start)+8192]
        memories.append(mem)
    calls=ticks=0
    digest=sha256()
    def call(mem,entry):
        c=NesMPU(memory=mem,pc=entry);c.a=37;c.x=211;c.y=93;c.p=0x24;c.sp=0xd7
        c.stPushWord(0x5aff)
        for _ in range(20000):
            if c.pc==0x5b00:return (c.a,c.x,c.y,c.p,c.sp,c.processorCycles)
            assert 0xc000<=c.pc<0xc7bb or entry<=c.pc<entry+46 or 0xe000<=c.pc<0xfffa,hex(c.pc)
            c.step()
        raise AssertionError('Actual FF call bound')
    for variant in range(4):
        for role in range(1,13):
            for mem in memories:
                mem[:0x8000]=bytes(0x8000)
                mem[0x5fef]=variant
                mem[hs['RgAudioSong']]=role
                mem[hs['JParam']]=p['ff']['tracks'][role-1]
                mem[hs['JMode']]=4
            for frame in range(65):
                a,b=(call(mem,entry)for mem,entry in zip(memories,(OLD,NEW)))
                assert a==b
                assert memories[0][:0x8000]==memories[1][:0x8000]
                digest.update(bytes(memories[0][0x7400:0x7465]))
                digest.update(bytes(memories[0][hs['GuestNativeApu']:hs['GuestNativeApu']+16]))
                calls+=1
                for mem in memories:mem[hs['JMode']]=5
                if frame:ticks+=1
    return dict(passed=True,class_role_pairs=48,paired_calls=calls,paired_Play_ticks=ticks,
                actual_core_AXYP_SP_all_low32KiB_RAM_and_cycles_exact=True,trace_SHA256=digest.hexdigest(),
                scope='64 Play ticks per class/role after actual current Init; not a full-song or native cadence proof.')


def main():
    raw=ROM.read_bytes()
    assert H(raw) in (CURRENT,QUICK)
    bound=binding(raw)
    image=move(raw)
    assert inverse(image)==raw
    p=component()
    print('Music space bound; CPU controls starting',flush=True)
    cpu=dispatch_controls(raw,image)
    playback=playback_controls(raw,image)
    checkpoint=ROOT/'docs/qa/checkpoints/2026-10-28/dragon-power-authentic-audio/component.bin'
    blob=checkpoint.read_bytes()
    assert len(blob)==5445 and H(blob)=='db62010cff2f70ab534ec1fbdb484192bd7b80f90f001eb6dbe6db791258543b'
    q=dict(passed=True,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,
           current_SHA256=H(raw),candidate_SHA256=H(image),future_Quick_parent=QUICK,
           future_Quick_not_supplied_or_tested=H(raw)!=QUICK,binding=bound,
           FF_move=dict(old_C=[OLD,OLD+46],new_C=[NEW,FREE],bytes=46,
                        transport_C=[0xc7bb,NEW],caller_operand_C=[0xc7bc,0xc7be],
                        only_four_table_operand_bytes_change=p['changed_operands'],
                        old_dispatch_restored_to_authenticated_source_preimage=True),
           free=dict(bank=47,C=[FREE,END],A=[0xa800,0xc000],bytes=END-FREE,
                     hypothetical_Goku_C=[FREE,FREE+len(blob)],Goku_bytes=len(blob),
                     spare_after_historical_Goku_bytes=END-FREE-len(blob),
                     Goku_must_be_relinked_for_current_callbacks_and_C_view=True),
           CPU=cpu,playback=playback,reversible=True,
           retained_source_preimages=True,other_banks_changed=False,
           source_bindings={str(path.relative_to(ROOT)):H(path.read_bytes())for path in
               (Path(__file__),Path(FF.__file__),Path(Transport.__file__),Path(Host.__file__),
                ROOT/'docs/qa/ff-space-1212.json',ROOT/'docs/qa/kirby-bank-lease-review-1211.json',checkpoint)},
           outstanding=['Root source-owned allocation decision for the contiguous6KiB extent.',
                        'Goku current reassembly/host/cue/lifecycle/IRQ/APU/native qualification.',
                        'Native FF regression after dispatch move on the final composed candidate.'])
    assert ROM.read_bytes()==raw
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MUSIC_SPACE_PASS',END-FREE,'Goku spare',END-FREE-len(blob),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
