"""Metal Storm first-four warm header comparison for initialized producers.

Only the resident predicate's LDY operand changes. Current payload readback,
both full header commits, before-write invalidation and retirement stay exact.
Immutable-tail corruption/foreign-build savestates are outside this domain.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT = 'd97a43f79298d25f0666b2df50f061d12cda4ae8317644e8f9ac3c10b5d4ed81'
BANK, START, CHANGE, END = 25, 0xBFBC, 0xBFC9, 0xBFEF
HEADER = bytes.fromhex('a7232fc62354dfbde732156cd49e287a')
OLD = bytes.fromhex('ada17d48a2038ea17d8e1651a00fb9e0dfd9efbfd0148810f5aea17dcae001d0e5688da17d8d16513860688da17d8d16511860')
H = lambda data: sha256(data).hexdigest()
off = lambda pc, bank=BANK: 16 + bank * 8192 + (pc & 8191)


def transform(raw, reverse=False):
    expect = bytearray(OLD)
    if reverse: expect[CHANGE - START] = 3
    assert raw[off(START):off(END)] == expect
    assert raw[off(END):off(END) + 16] == HEADER
    assert raw[off(0xB7E5, 99):off(0xB7E5, 99) + 16] == HEADER
    assert raw[off(0xAF87, 116):off(0xAF87, 116) + 12] == bytes.fromhex('08488a489848a200b50348e8')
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


def source_classes():
    import check_ff_white_mushroom_current_1110 as W
    import check_hogan_current_bounded_v1 as N
    class Watch(N.Bus):
        def __init__(self, b):
            self.header_watch = False; self.violations = []
            super().__init__(b)
        def __setitem__(self, at, value):
            if self.header_watch and isinstance(at, int) and at >= 0x8000:
                bank = self.rawtags[(at - 0x8000) // 8192]
                offset = at & 8191
                if bank in (2, 3) and 0x1FE4 <= offset < 0x1FF0 and self.ram[bank][0x1FE0] == 0xA7:
                    self.violations.append((bank, offset, value))
            return super().__setitem__(at, value)
    return W, N, Watch


def fields(m):
    _, N, _ = source_classes()
    N.put(m, SelectedCharacter=35, OperMode=1, OperMode_Task=3,
          GameEngineSubroutine=8, NmiDisable=255, FamilyMainCommit=1,
          DisableScreenFlag=1, CurrentBankC=2, TimerControl=0,
          GamePauseStatus=0, FrameCounter=1, Player_X_Position=48,
          Player_PageLoc=0, Player_Y_Position=176, Player_Y_HighPos=1,
          NumberofLives=2, Mirror_PPUMASK=0, Mirror_PPUCTRL=160, ReloadCHRBank=0)
    m.ppuctrl = 160; m.raw_page(2, 2)


def invoke(m, target, bank, a=83, x=71, y=109, p=0x71, observe=None):
    _, N, _ = source_classes()
    m[0x16A] = a; m[0x16C] = target & 255; m[0x16D] = target >> 8
    c = N.NesMPU(memory=m, pc=0x15A)
    c.a, c.x, c.y, c.p, c.sp = bank | 128, x, y, p, 224
    c.stPushWord(0x5AFF)
    for _ in range(4000000):
        if (c.pc, c.sp) == (0x5B00, 224): return c
        if observe: observe(c)
        op = m[c.pc]
        assert op and c.disassemble[op][0] != '???', ('Metal opcode', hex(c.pc), m.rawtags, c.sp)
        c.step()
    raise AssertionError(('Metal source bound', hex(c.pc), m.rawtags, c.sp))


def clear(m):
    for name in ('writes', 'ram_writes', 'ppu_log', 'blocked'): getattr(m, name).clear()


def state(c):
    m = c.memory
    return ((c.a, c.x, c.y, c.p, c.sp, c.pc),
            bytes(list.__getitem__(m, slice(0, 0x17B))),
            bytes(list.__getitem__(m, slice(0x101 + c.sp, 0x8000))),
            tuple(map(bytes, m.ram)), tuple(m.rawtags), tuple(m.chr_latches),
            tuple(m.ram_writes), tuple(m.ppu_log), m.ppu_reads, bytes(m.vram))


def qualify(raw, image):
    W, N, Watch = source_classes(); bundle = W.Symbols.bundle()
    models, cold = [], []
    for code in (raw, image):
        m = Watch(dict(bundle, raw=code)); fields(m)
        for bank in (2, 3): m.ram[bank][:] = b'\x9d' * 8192
        clear(m); m.header_watch = True
        c = invoke(m, 0xAF87, 116)
        assert c.p & 1 and not m.violations and not m.blocked
        assert all(bytes(m.ram[b][0x1FE0:0x1FF0]) == HEADER for b in (2, 3))
        writes = m.ram_writes
        first_payload = next(i for i, (b, at, v) in enumerate(writes) if b in (2, 3) and not 0x1FE0 <= at < 0x1FF0)
        invalidations = {b: next(i for i, q in enumerate(writes) if q == (b, 0x1FE0, 0)) for b in (2, 3)}
        assert max(invalidations.values()) < first_payload
        assert m.ppu_reads > 20000
        cold.append(dict(cycles=c.processorCycles, reads=m.ppu_reads,
                         invalidations=invalidations, first_payload=first_payload))
        models.append(m)
    assert cold[0] == cold[1]
    # The complete current constructor includes unchanged source Fresh. Both
    # actors, all payload bytes and ordered writes must match, not just magic.
    assert models[0].ram == models[1].ram and models[0].ram_writes == models[1].ram_writes
    costs = Counter(); cases = 0
    for status in range(256):
        for bank_c in (0, 1, 2, 3, 0x80, 0xC1, 0xFF):
            for a, x, y in ((0, 0, 0), (255, 255, 255), (83, 71, 109), (128, 1, 127)):
                out = []
                for m in models:
                    clear(m); m[0x7DA1] = bank_c; m.raw_page(2, bank_c)
                    out.append(invoke(m, START, BANK, a, x, y, status))
                assert state(out[0]) == state(out[1]), ('Metal warm ABI', status, bank_c, a, x, y)
                assert out[0].p & 1
                costs[out[0].processorCycles - out[1].processorCycles] += 1; cases += 1
    assert costs == {360: 7168}
    # Real release is unconditional before any replacement. Retained tails
    # do not let the next owning constructor mistake an invalid cache as warm.
    transitions, reload_endpoints = [], []
    for m in models:
        fields(m); clear(m); invoke(m, 0xADDD, 94)
        assert all(m.ram[b][0x1FE0] == 0 for b in (2, 3))
        reads = m.ppu_reads; clear(m); c = invoke(m, 0xAF87, 116)
        assert c.p & 1 and m.ppu_reads > reads and not m.violations
        assert all(bytes(m.ram[b][0x1FE0:0x1FF0]) == HEADER for b in (2, 3))
        transitions.append(dict(cycles=c.processorCycles, reads=m.ppu_reads - reads))
        reload_endpoints.append(state(c))
    assert reload_endpoints[0] == reload_endpoints[1]
    assert transitions[0]['reads'] == transitions[1]['reads']
    # A real release leaves the verified tail intact but clears magic. The
    # failed reuse query therefore reaches magic after16 versus4 comparisons
    # in its first bank; the unchanged full cold reconstruction saves180 too.
    assert transitions[0]['cycles'] - transitions[1]['cycles'] == 180
    irq_counts, irq_heads, minimum_sp = Counter(), set(), [255]
    for index, m in enumerate(models):
        fields(m); clear(m)
        def irq_cut(c):
            if not START <= c.pc < END or m.rawtags[1] != (BANK | 128): return
            assert not c.p & 4
            irq_heads.add((index, c.pc))
            def view():
                return ((c.a, c.x, c.y, c.p & 0xEF, c.sp, c.pc),
                        bytes(list.__getitem__(m, slice(0, 0x17B))),
                        bytes(list.__getitem__(m, slice(0x101 + c.sp, 0x200))),
                        tuple(map(bytes, m.ram)), tuple(m.rawtags))
            before = view(); resume = c.pc, c.sp; c.irq()
            for _ in range(100):
                if (c.pc, c.sp) == resume: break
                minimum_sp[0] = min(minimum_sp[0], c.sp)
                assert m[c.pc], ('Metal actual IRQ BRK', hex(c.pc)); c.step()
            else: raise AssertionError('Metal actual IRQ return bound')
            assert view() == before, ('Metal actual IRQ preservation', index, hex(resume[0]))
            irq_counts[index] += 1
        invoke(m, START, BANK, p=0x21, observe=irq_cut)
        assert not m.violations
    low = raw[off(0x8000, 126):off(0x8000, 126) + 68]
    assert H(low) == '8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    root = Path(__file__).resolve().parents[2]
    music_path = root / 'docs/qa/metal-component-1213.json'
    music = json.loads(music_path.read_bytes())
    recipe = root / 'tools/audit/component_metal_storm_music_1213.py'
    assert H(recipe.read_bytes()) == music['source_recipe_SHA256'] and music['passed']
    extent = music['layout']['MS_IMAGE']; at = off(extent['start'], 16)
    assert H(raw[at:at + extent['bytes']]) == extent['SHA256']
    return dict(passed=True, actual_cold=cold, warm_cases=cases,
                saved_cycles_per_call=dict(costs), actual_retire_reload=transitions,
                actual_IRQ=dict(injections=dict(irq_counts), reached_heads=len(irq_heads),
                                minimum_SP=minimum_sp[0], vector_code_SHA256=H(low),
                                exact='AXYP(B-only), PC/SP, all ZP/native0100..017A/33SMC, live caller stack, all4 WRAM and mappings at every reached checker instruction. Actual IRQ legitimately writes PPU registers; injected timing is not a performance sample.'),
                current_music=dict(exact_installed_extent=extent, physical_PRG=16,
                                   recipe_SHA256=music['source_recipe_SHA256'],
                                   inherited_receipt_SHA256=H(music_path.read_bytes()),
                                   projected_fields=music['fields'],
                                   scope='Exact installed projected native music driver binding, native-state/APU storage outside WRAM2/3 header tails. Current initialized busy-NMI execution remains root footer-controller qualification.'),
                exact='Complete current actor/renderer WRAM, ordered private writes, AXYP/SP/PC, native ZP/SMC/live frame, maps and PPU.',
                immutable_tail_writes=0, source_bus='Existing four-bank bus; no current music/NMI execution claimed.',
                scope='Normal current initialized Metal actor constructors and valid warm predicate; real unconditional retirement/reload. No arbitrary damaged tails or private-failure-Y equivalence.')


def footer_controller(raw, row, room=0x25):
    import current_pair_footer_watch_1214 as F
    import trace_gb_audio_1214 as T
    observer = F.watch(raw)
    marker = 'local footerKnown={'
    assert observer.count(marker) == 1
    observer = observer.replace(marker, marker + '["' + HEADER[:4].hex() + '"]=true,', 1)
    with patch.object(T.Q, 'WATCH', observer): return T.Q.controller(raw, row, room)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True); args = ap.parse_args()
    current = ROM.read_bytes()
    raw = inverse(current, PARENT) if current[off(CHANGE)] == 3 else current
    assert H(raw) == PARENT
    image = compose(raw); assert compose(image) == image and inverse(image, PARENT) == raw
    result = dict(passed=True, native=False, installed=False,
                  parent_SHA256=H(raw), candidate_SHA256=H(image),
                  source_SHA256=H(Path(__file__).read_bytes()),
                  changed_byte=dict(physical_PRG=BANK, CPU=CHANGE, old=15, new=3),
                  header=HEADER.hex(), source=qualify(raw, image))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('passed', 'parent_SHA256', 'candidate_SHA256')}))


if __name__ == '__main__': main()
