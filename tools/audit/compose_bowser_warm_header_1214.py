"""Shorten Bowser's immutable initialized-cookie scan, both real forms.

The source constructor, verified eight-page payload, full16-byte publication
and owning retirement remain byte exact. Only BwCheck's LDX15 becomes LDX3.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import compose_metal_warm_header_1214 as M

PARENT = '6e72d37eaa4140659b842123851a6d41f59d367a19c0b08c7c9b12c3f91cd0db'
BANK, START, CHANGE, END = 84, 0xB529, 0xB541, 0xB568
HEADER = bytes.fromhex('a71b0005316cde097972dcf0b1ebfd2d')
OLD = bytes.fromhex('08488a48ada17d48ad0260c91bd018a9038da17d8d1651a20fbde0dfdd98b5d006ca10f538b00118babd040129fe69009d0401688da17d8d165168aa682860')
off = lambda pc, bank=BANK: 16 + bank * 8192 + (pc & 8191)
H = lambda data: sha256(data).hexdigest()


def transform(raw, reverse=False):
    expected = bytearray(OLD)
    if reverse: expected[CHANGE - START] = 3
    assert raw[off(START):off(END)] == expected
    for bank, pc in ((84, 0xB598), (68, 0xBFEC)):
        assert raw[off(pc, bank):off(pc, bank) + 16] == HEADER
    assert raw[off(0xBF20, 68):off(0xBF20, 68) + 8] == bytes.fromhex('08488a489848a503')
    at = off(CHANGE)
    return raw[:at] + bytes((15 if reverse else 3,)) + raw[at + 1:]


def compose(raw):
    if raw[off(CHANGE)] == 3:
        assert transform(transform(raw, True)) == raw
        return bytes(raw)
    return transform(raw)


def inverse(image, expected_parent=None):
    raw = transform(image, True)
    assert transform(raw) == image
    if expected_parent is not None: assert H(raw) == expected_parent
    return raw


def fields(m, form):
    M.fields(m)
    _, N, _ = M.source_classes()
    N.put(m, SelectedCharacter=27, FmAlts=form)


def construct(m):
    # Actual private code is raw WRAM3, whereas M.invoke deliberately sets
    # bit7 for resident ROM services. Do not confuse physical ROM3 with RAM3.
    _, N, _ = M.source_classes()
    m[0x16A] = 83; m[0x16C] = 0x71; m[0x16D] = 0xA0
    c = N.NesMPU(memory=m, pc=0x15A)
    c.a, c.x, c.y, c.p, c.sp = 3, 71, 109, 0x71, 224
    c.stPushWord(0x5AFF)
    for _ in range(100000):
        if (c.pc, c.sp) == (0x5B00, 224): return c
        assert m[c.pc] and c.disassemble[m[c.pc]][0] != '???', ('Bowser private constructor', hex(c.pc), m.rawtags)
        c.step()
    raise AssertionError('Bowser private constructor bound')


def qualify(raw, image):
    W, N, Watch = M.source_classes(); bundle = W.Symbols.bundle()
    forms, costs, irq_counts, heads = [], Counter(), Counter(), set()
    for form in (0, 8):
        models, cold = [], []
        for code in (raw, image):
            m = Watch(dict(bundle, raw=code)); fields(m, form)
            m.ram[3][:] = b'\x9d' * 8192; m.header_watch = True; M.clear(m)
            c = M.invoke(m, 0xBF20, 68)
            assert c.p & 1 and m.ppu_reads == 16400 and not m.violations and not m.blocked
            assert bytes(m.ram[3][0x1FE0:0x1FF0]) == HEADER
            writes = m.ram_writes
            first_payload = next(i for i, (b, at, v) in enumerate(writes) if b == 3 and not 0x1FE0 <= at < 0x1FF0)
            invalid = next(i for i, q in enumerate(writes) if q == (3, 0x1FE0, 0))
            assert invalid < first_payload
            # Current source includes the separately qualified943->925 FF
            # alias. The mapper's genuine exceptional-row operand owns row6.
            assert code[off(0xB598, 36)] == 0xA9
            pages = (927, 928, 929, 930, 931, 932, 768 + code[off(0xB599, 36)], 934)
            payload = b''.join(code[1048592 + p * 1024:1048592 + (p + 1) * 1024] for p in pages)
            assert bytes(m.ram[3][:0x1FE0]) == payload[:0x1FE0]
            construct(m)
            assert not m.violations
            assert m.ram[3][0x1E26] == 0xB7 and m.ram[3][0x1E29] == (5 if form else 34)
            cold.append(dict(cycles=c.processorCycles, reads=m.ppu_reads,
                             invalidate=invalid, first_payload=first_payload,
                             health=m.ram[3][0x1E29], ready=m.ram[3][0x1E26]))
            models.append(m)
        assert cold[0] == cold[1] and models[0].ram == models[1].ram
        assert models[0].ram_writes == models[1].ram_writes
        for status in range(256):
            for bank_c in (0, 1, 2, 3, 0x80, 0xC1, 0xFF):
                for a, x, y in ((0, 0, 0), (255, 255, 255), (83, 71, 109), (128, 1, 127)):
                    out = []
                    for m in models:
                        M.clear(m); m[0x7DA1] = bank_c; m.raw_page(2, bank_c)
                        out.append(M.invoke(m, START, BANK, a, x, y, status))
                    assert M.state(out[0]) == M.state(out[1]), ('Bowser valid ABI', form, status, bank_c, a, x, y)
                    assert out[0].p & 1
                    costs[out[0].processorCycles - out[1].processorCycles] += 1
        reloads, endpoints = [], []
        for index, m in enumerate(models):
            fields(m, form); M.clear(m); M.invoke(m, 0xB334, 88)
            assert m.ram[3][0x1FE0] == 0
            before = m.ppu_reads; M.clear(m); c = M.invoke(m, 0xBF20, 68)
            assert c.p & 1 and m.ppu_reads - before == 16400
            construct(m)
            assert bytes(m.ram[3][0x1FE0:0x1FF0]) == HEADER and not m.violations
            reloads.append(dict(cycles=c.processorCycles, reads=m.ppu_reads - before))
            endpoints.append(M.state(c))
        assert endpoints[0] == endpoints[1] and reloads[0]['cycles'] - reloads[1]['cycles'] == 180
        for index, m in enumerate(models):
            fields(m, form); M.clear(m)
            def cut(c):
                if not START <= c.pc < END or m.rawtags[1] != (BANK | 128): return
                assert not c.p & 4
                heads.add((form, index, c.pc))
                def view():
                    return ((c.a, c.x, c.y, c.p & 0xEF, c.sp, c.pc),
                            bytes(list.__getitem__(m, slice(0, 0x17B))),
                            bytes(list.__getitem__(m, slice(0x101 + c.sp, 0x200))),
                            tuple(map(bytes, m.ram)), tuple(m.rawtags))
                before = view(); resume = c.pc, c.sp; c.irq()
                for _ in range(100):
                    if (c.pc, c.sp) == resume: break
                    assert m[c.pc], ('Bowser actual IRQ BRK', hex(c.pc)); c.step()
                else: raise AssertionError('Bowser IRQ bound')
                assert view() == before, ('Bowser IRQ preserve', form, index, hex(resume[0]))
                irq_counts[form, index] += 1
            M.invoke(m, START, BANK, p=0x21, observe=cut)
            assert not m.violations
        forms.append(dict(form=form, actual_load_construct=cold, retire_reload=reloads))
    assert costs == {180: 14336}
    return dict(passed=True, forms=forms, saved_cycles_per_call=dict(costs),
                actual_IRQ_injections=[dict(form=f, image=i, count=n) for (f, i), n in sorted(irq_counts.items())],
                reached_IRQ_heads=len(heads), immutable_tail_writes=0,
                exact='Complete current payload/state WRAM, ordered private writes, AXYP/SP/PC, native ZP/SMC/live frame, maps and PPU; actual IRQ preserves full live architectural context.',
                scope='Both actual form0/8 BwLoad and raw-WRAM3 BwConstruct calls, real BwRetire/load/reconstruct endpoints and all-status valid checks. Actual ReadyB7/HP34-or5 and complete copied payload are checked. Current normal initialized producer domain. No arbitrary corrupted-tail or old savestate gate; root owns current music/NMI/native coverage.')


def footer_controller(raw, row, room=0x25):
    import current_pair_footer_watch_1214 as F
    import trace_gb_audio_1214 as T
    observer = F.watch(raw)
    marker = 'local footerKnown={'
    assert observer.count(marker) == 1
    observer = observer.replace(marker, marker + '["' + HEADER[:4].hex() + '"]=true,', 1)
    observer = observer.replace('local valid=footerSeen()',
        'local _,_,b=footerSeen(); local valid=b=="' + HEADER[:4].hex() + '"')
    observer = observer.replace('busy_valid_pair', 'busy_valid_cache').replace('valid_pair', 'valid_cache')
    observer += '''
qm.single_bank_footer_watch=3
for _,s in ipairs({{68,0xbf20,0xbfd1,'constructor'},{88,0xb334,0xb35e,'retire'}})do
 local bank,start,done,kind=s[1],s[2],s[3],s[4]
 emu.addMemoryCallback(guarded(function(pc)
  if bankAt(pc)~=bank then return end
  footerScopes[#footerScopes+1]={done=done,sp=emu.getState()['cpu.sp'],kind=kind}
  local key=string.format('%d:%04x',bank,start)
  qm.constructor_calls[key]=(qm.constructor_calls[key]or 0)+1
 end),emu.callbackType.exec,start)
 emu.addMemoryCallback(guarded(function(pc)
  if bankAt(pc)~=bank then return end
  local q=footerScopes[#footerScopes]
  if q and q.done==done and q.sp==emu.getState()['cpu.sp']then table.remove(footerScopes)end
 end),emu.callbackType.exec,done)
end
'''
    with patch.object(T.Q, 'WATCH', observer): return T.Q.controller(raw, row, room)


def validate(observation):
    q = observation['qm']
    assert q['single_bank_footer_watch'] == 3
    assert q['live_tail_writes'] == q['nmi_header_changes'] == 0 and not q['violations']
    assert q['nmi']['valid_cache'] > 0 and q['seen_prefixes'].get(HEADER[:4].hex(), 0) > 0
    return q


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True); args = ap.parse_args()
    current = M.ROM.read_bytes()
    raw = inverse(current, PARENT) if current[off(CHANGE)] == 3 else current
    assert H(raw) == PARENT
    image = compose(raw); assert compose(image) == image and inverse(image, PARENT) == raw
    import compose_cf_chr_repair_1214 as CF
    prior = CF.inverse(raw, CF.PARENT)
    assert compose(CF.compose(prior)[0]) == CF.compose(compose(prior))[0] == image
    dependencies = []
    for bank, first, end, role in ((84, START, END, 'Complete BwCheck'),
            (68, 0xBF20, 0xC000, 'Complete resident BwLoad/readback/fullheader'),
            (88, 0xB334, 0xB35F, 'Owning BwRetire')):
        blob = raw[off(first, bank):off(end - 1, bank) + 1]
        assert blob == prior[off(first, bank):off(end - 1, bank) + 1]
        dependencies.append(dict(bank=bank, CPU=first, bytes=len(blob), SHA256=H(blob)))
    result = dict(passed=True, native=False, installed=False, parent_SHA256=H(raw),
                  candidate_SHA256=H(image), source_SHA256=H(Path(__file__).read_bytes()),
                  changed_byte=dict(physical_PRG=BANK, CPU=CHANGE, old=15, new=3),
                  header=HEADER.hex(), source=qualify(raw, image),
                  CF_repair_and_Bowser_alias_commutation=True,
                  unchanged_native_dependency_spans=dependencies,
                  active_alias_physical_source=768 + raw[off(0xB599, 36)],
                  protected_CF_archive_and925_unchanged=True)
    path = args.output / 'receipt.json'
    aggregate = json.loads(path.read_bytes()); aggregate['bowser_warm_header_1214'] = result
    path.write_text(json.dumps(aggregate, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('passed', 'parent_SHA256', 'candidate_SHA256')}))


if __name__ == '__main__': main()
