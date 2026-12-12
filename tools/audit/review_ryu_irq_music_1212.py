"""Exact 9997 Ryu source IRQ and Main publication review; one aggregate.

Adapts the frozen DW V3 checks. Candidate bytes and at most one IRQ cut stay
in memory. Real incoming I is retained. No Mesen, DMA, nested-NMI, or timing
acceptance is implied by instruction-boundary CPU checks.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import time
import traceback
from unittest.mock import patch

import review_ryu_status_music_1212 as Status
import review_darkwing_joint_host_v3_1211 as DW
import compose_sky_music_1212 as Sky

ROOT, H, C = Status.ROOT, Status.H, Status.Fast
T, CPU, B, IRQ = Status.T, Status.CPU, DW.B, DW.IRQ
OUT = ROOT / 'build/ryu-irq-music-1212/receipt.json'
PIN = '9997c7050059f31075038393f41f7776e797da2e115db1b69038f5616344edec'
STAGES = ('initial', 'publication', 'retire-parent', 'irq-opening', 'irq-roles', 'irq-world',
          'irq-paused', 'irq-menu', 'irq-retire')


class BatchComplete(Exception):
    pass


def images():
    current = Status.Legacy.Joint.ROM.read_bytes()
    old = current if H(current).startswith('a5679b5b') else Sky.inverse(current)
    class MemoryROM:
        def read_bytes(self):
            return old
    with patch.object(Status.Legacy.Joint, 'ROM', MemoryROM()):
        raw, image, identity = Status.images()
    identity['current_Downloads_read_SHA256'] = H(current)
    identity['recovered_a567_in_memory'] = current != old
    return raw, image, identity


def legacy_full(m, watch=None):
    """The foreign legacy NMI may update DE..EB; its RTI still preserves ABI.

    IRQ.vector itself retains every ZP byte at its own RTI and compares the
    complete resumed NMI, including all ZP, to this uninterrupted reference.
    This only removes the joint-driver-only pre/post-NMI ZP assumption.
    """
    T.clear(m); T.N.put(m, NmiDisable=0)
    c = CPU(memory=m, pc=0x5b00)
    c.a, c.x, c.y, c.p, c.sp = 0xa7, 23, 61, 0x31, 224
    before = T.regs(c); smc = T.peek(m, 0x15a, 0x17b)
    c.nmi(); T.execute(c, (0x5b00, 224), watch=watch, bound=500000)
    assert T.regs(c) == before and T.peek(m, 0x15a, 0x17b) == smc and not m.blocked
    return c


def retirement_parent(raw, image):
    parent = T.Q.P.start(raw, 'RYU HAYABUSA')
    T.N.put(parent, GuestNativeEnable=31, GuestCombinedEnable=31, SelectedCharacter=6)
    parent.raw_page(3, 0xee); list.__setitem__(parent, 0x4015, 31)
    candidate = next(m for m, name in contexts(image, 'irq-retire') if name == 'foreign_Pit')
    before = [T.peek(m, 0xde, 0xec) for m in (parent, candidate)]
    cpus = [legacy_full(m) for m in (parent, candidate)]
    after = [T.peek(m, 0xde, 0xec) for m in (parent, candidate)]
    written = (0xde, 0xdf, 0xe1, 0xe3, 0xe4, 0xe9, 0xea, 0xeb)
    assert all(after[0][at - 0xde] == after[1][at - 0xde] for at in written), ('Parent/candidate Pit written scratch', [x.hex() for x in after])
    return dict(passed=True, parent_SHA256=H(raw), candidate_SHA256=PIN,
                selected_character=6, scratch_half_open=[0xde, 0xec],
                before=[x.hex() for x in before], after=[x.hex() for x in after],
                known_Pit_written_cells=list(written), post_Pit_written_scratch_exact=True,
                other_cell_parent_parity_asserted=False,
                other_cell_images=[dict(address=at, parent_before=before[0][at-0xde], parent_after=after[0][at-0xde],
                                        candidate_before=before[1][at-0xde], candidate_after=after[1][at-0xde])
                                   for at in range(0xde, 0xec) if at not in written],
                RTI_registers_exact=[T.regs(c) for c in cpus],
                scope='Matched foreign-Pit switch from initialized Ryu on installed a567 parent and private 9997. Parent equality is asserted only for the eight known written legacy scratch cells. The other six cells are reported without a parent-parity claim because prior Ryu music state differs. IRQ own-return and whole-resumption comparisons remain full state, including every ZP byte.')


def catalog():
    p = C.program()
    heads = {}
    for tag, section in ((0xb7, 'ry'), (0xe6, 'a'), (0xa6, 'gate'),
                         (0xed, 'e'), (0xee, 'e')):
        heads.setdefault(tag, set()).update(row['pc'] for row in p[section]['instructions'])
    for row in Status.Overlay.plan():
        tag = row['bank'] | 128
        lo, hi = row['PC'], row['PC'] + len(row['after'])
        heads.setdefault(tag, set()).difference_update(pc for pc in tuple(heads[tag]) if lo <= pc < hi)
    for row in Status.Overlay.instructions():
        heads.setdefault(row['bank'] | 128, set()).add(row['PC'])
    for tag in (0xed, 0xee):
        heads[tag].update((0xf061, 0xf063, 0xf066, 0xf069, 0xf06c))
    return heads


def initial(raw, image):
    p = C.program(); ry = p['ry']
    fixed = IRQ.fixed(raw, image)
    code = raw[C.off(126, 0x8000):C.off(126, 0x8000) + 68]
    assert ry['fixed_irq'] == code
    assert image[C.off(53, 0x8000):C.off(53, 0x8000) + 68] == code
    for name, pc in (('RY_CORE', 0xc000), ('RY_LOAN', 0xcc13), ('RY_DISPATCH', 0xcee2)):
        blob = ry['images'][name]
        assert image[C.off(55, pc):C.off(55, pc) + len(blob)] == blob
    assert p['symbols']['JRyCallBridge'] == 0xfdff
    heads = catalog()
    return dict(passed=True, fixed_IRQ=fixed, temporary_lower53_IRQ68_literal=True,
                actual_C55_driver_loan_dispatch_match_assembled=True,
                declared_heads={str(tag): sorted(pcs) for tag, pcs in heads.items()},
                dynamic_boundary_extensions='All actual A102 B800..BFFF, C55 C000..CFFF and E109/E110 EC00..ED24/F000..F07F/FDFD..FE10 boundaries are watched, including the frozen status overlay.',
                original_I_not_forced=True, no_new_RAM=True)


def publication(image):
    """DW V3 Main before/after publication commutation, with actual Ryu Main."""
    captures = {}; CPU.recorder = CPU.watch = None

    def watch(c):
        m = c.memory; op = m[c.pc]; target = m[c.pc + 1] | m[c.pc + 2] << 8
        for kind, window, field, port in (('C', 2, 'CurrentBankC', 0x5116), ('A', 1, 'CurrentBank', 0x5115)):
            shadow = T.N.get(m, field)
            if shadow == m.rawtags[window]:
                continue
            direct = op in (0x8d, 0x8e, 0x8c) and target == port
            repeated = op == 0xa9 and m[c.pc + 1] == shadow and T.peek(m, c.pc + 2, c.pc + 5) == bytes((0x8d, port & 255, port >> 8))
            if not (direct or repeated):
                assert kind == 'A'
                continue
            value = {0x8d: c.a, 0x8e: c.x, 0x8c: c.y}.get(op, m[c.pc + 1])
            if value != shadow:
                continue
            assert not 0x8000 + window * 8192 <= c.pc < 0x8000 + (window + 1) * 8192
            key = (kind, *T.point(c), m.rawtags[window], shadow)
            if key not in captures:
                captures[key] = B.clone(c)

    m = T.Q.P.start(image, 'RYU HAYABUSA')
    for pad in (0, 1, 0, 128, 1, 128, 0, 0):
        m.controller_pad = pad; T.normal_nmi(m)
        c, stop = T.B.cpu_main(m); CPU.watch = watch
        try:
            T.execute(c, stop, bound=600000)
        finally:
            CPU.watch = None
    assert captures
    rows = []
    for key, snapshot in captures.items():
        for lag in (0, 255):
            pair = [B.clone(snapshot), B.clone(snapshot)]
            for c in pair:
                T.N.put(c.memory, NmiDisable=lag); T.clear(c.memory)
            steps = 2 if pair[1].memory[pair[1].pc] == 0xa9 else 1
            for _ in range(steps):
                pair[1].step()
            for c in pair:
                before = T.regs(c); smc = T.peek(c.memory, 0x15a, 0x17b)
                zp = T.peek(c.memory, 0xde, 0xec); zp03 = T.peek(c.memory, 3, 5)
                c.nmi(); T.execute(c, (before[5], before[4]), bound=400000)
                assert T.regs(c) == before
                assert T.peek(c.memory, 0x15a, 0x17b) == smc
                assert T.peek(c.memory, 0xde, 0xec) == zp and T.peek(c.memory, 3, 5) == zp03
            for _ in range(steps):
                pair[0].step()
            a, b = pair
            assert T.regs(a) == T.regs(b) and a.memory.rawtags == b.memory.rawtags
            for lo, hi in ((0, 0x17b), (0x200, 0x8000), (0x101 + a.sp, 0x200)):
                assert T.peek(a.memory, lo, hi) == T.peek(b.memory, lo, hi)
            assert B.Previous.hardware(a.memory) == B.Previous.hardware(b.memory)
            for _ in range(64):
                a.step(); b.step()
            assert T.regs(a) == T.regs(b) and T.peek(a.memory, 0x200, 0x8000) == T.peek(b.memory, 0x200, 0x8000)
            rows.append(dict(point=key, lag=bool(lag), resumed=64))
    return dict(passed=True, Main_frames=8, identity='RYU HAYABUSA',
                unique_publications=len(captures), cases=rows,
                borrowed03_04_14ZP_SMC_caller_banks_exact=True,
                scope='Actual registered Main publication states only; NmiDisable 0 and 255, before/after publication then 64 resumed Main instructions. No NMI inside an active audio NMI.')


def contexts(image, name):
    """Yield genuine initialized pre-NMI contexts; never arbitrary source PCs."""
    m = T.Q.P.start(image, 'RYU HAYABUSA')
    if name == 'irq-opening':
        T.N.put(m, AreaMusicQueue=1, EventMusicQueue=0)
        for tick in range(16):
            yield m, 'opening-' + str(tick)
    elif name == 'irq-roles':
        for field, expected in (('AreaMusicQueue', range(1, 8)), ('EventMusicQueue', (8, 9, 10, 11, 9, 10, 12))):
            for bit, role in enumerate(expected):
                T.N.put(m, AreaMusicQueue=(1 << bit) if field == 'AreaMusicQueue' else 0,
                        EventMusicQueue=(1 << bit) if field == 'EventMusicQueue' else 0)
                for tick in range(8):
                    yield m, field + '-' + str(role) + '-' + str(tick)
    elif name == 'irq-world':
        for request in (8, 9, 10, 11, 12, 23, 24):
            T.N.put(m, AvAudioRequest=request)
            for tick in range(256):
                yield m, 'world-' + str(request) + '-' + str(tick)
                if tick >= 1 and not T.N.get(m, 'AvAudioId') and not T.N.get(m, 'AvAudioOldMask'):
                    break
            else:
                raise AssertionError(('World effect release bound', request))
    elif name == 'irq-paused':
        T.N.put(m, GamePauseStatus=1)
        for tick in range(2):
            yield m, 'pause-' + str(tick)
    elif name == 'irq-menu':
        for kind, count in ((0, 1), (1, 15)):
            T.N.put(m, OperMode=0, SelectedCharacter=0, CrossoverMenuState=8,
                    SoundTestHero=19, SoundTestKind=kind, SoundTestPlaying=0, VRAM_Buffer1_Offset=0)
            for index in range(count):
                T.N.put(m, SoundTestIndex=index, CrossoverMenuPressed=128, VRAM_Buffer1_Offset=0)
                T.N.invoke(m, 'SoundTestInput')
                for tick in range(3):
                    yield m, 'menu-' + str(kind) + '-' + str(index) + '-' + str(tick)
    elif name == 'irq-retire':
        seed = m
        for case in ('title', 'foreign_Pit', 'MenuSFX_Ryu', 'MenuMusic_FF', 'pause', 'Silence'):
            m = T.N.fork(seed)
            T.N.put(m, GuestNativeEnable=31, GuestCombinedEnable=31)
            m.raw_page(3, 0xee); list.__setitem__(m, 0x4015, 31)
            if case == 'title':
                T.N.put(m, OperMode=0, CrossoverMenuState=0)
            elif case == 'foreign_Pit':
                T.N.put(m, SelectedCharacter=6)
            elif case.startswith('Menu'):
                T.N.put(m, OperMode=0, SelectedCharacter=0, CrossoverMenuState=8,
                        SoundTestHero=19 if case == 'MenuSFX_Ryu' else 37,
                        SoundTestKind=1 if case == 'MenuSFX_Ryu' else 0,
                        SoundTestIndex=0, CrossoverMenuPressed=128, VRAM_Buffer1_Offset=0)
                T.N.invoke(m, 'SoundTestInput')
            elif case == 'pause':
                T.N.put(m, GamePauseStatus=1)
            else:
                T.N.put(m, EventMusicQueue=128)
            yield m, case


def irq(image, name, q, save, limit):
    heads = catalog(); seen = {tuple(row) for row in q.setdefault('covered_keys', [])}
    row = q['stages'].setdefault(name, dict(passed=False, complete=False, counts={}, cycles={}, reached_heads={}, attempts=0))
    counts = Counter(row['counts']); cycles = Counter({int(k): v for k, v in row['cycles'].items()})
    reached = {int(k): set(v) for k, v in row['reached_heads'].items()}
    new = 0; frames = 0; current = None; reference = None
    minimum = row.get('minimum_SP', 255); mismatches = Counter(row.get('mapping_mismatches', {}))

    def owned(tag, pc):
        return pc in heads.get(tag, ()) or (tag == 0xe6 and 0xb800 <= pc < 0xc000) or (tag == 0xb7 and 0xc000 <= pc < 0xd000) or (tag in (0xed, 0xee) and (0xec00 <= pc < 0xed25 or 0xf000 <= pc < 0xf080 or 0xfdfd <= pc < 0xfe11))

    def update():
        row.update(counts=dict(counts), cycles=dict(cycles), reached_heads={str(k): sorted(v) for k, v in reached.items()},
                   minimum_SP=minimum, mapping_mismatches=dict(mismatches),
                   covered_keys_total=len(seen), last_context=current)
        q['covered_keys'] = sorted(seen)
        save()

    def watch(c):
        nonlocal new, minimum
        tag, pc = T.point(c)
        if not owned(tag, pc):
            return
        reached.setdefault(tag, set()).add(pc)
        logical = (T.N.get(c.memory, 'CurrentBank'), T.N.get(c.memory, 'CurrentBankC'))
        key = (tag, pc, c.sp, bool(c.p & 4), *c.memory.rawtags, *logical)
        if key in seen:
            return
        minimum = min(minimum, c.sp)
        if c.memory.rawtags[2] != logical[1]:
            mismatches[str((tag, pc, c.memory.rawtags[2], logical[1]))] += 1
        if c.p & 4:
            before = T.regs(c); clock = c.processorCycles; c.irq()
            assert T.regs(c) == before and c.processorCycles == clock
            counts['masked_heads'] += 1
        else:
            for pending in (0, 128):
                cost, _ = IRQ.vector(c, pending, reference)
                assert cost == 120, ('IRQ cost', key, pending, cost)
                cycles[cost] += 1; counts['IRQ_' + str(pending)] += 1
        seen.add(key); new += 1
        if new % 32 == 0:
            update()
        if new >= limit:
            raise BatchComplete()

    try:
        for m, current in contexts(image, name):
            seed = T.N.fork(m)
            full = legacy_full if name == 'irq-retire' and current == 'foreign_Pit' else IRQ.full
            reference = full(m)
            full(seed, watch); frames += 1
        row.update(passed=True, complete=True, full_fixture_NMIs=frames)
    except BatchComplete:
        row.update(passed=False, complete=False)
    except BaseException as error:
        row['failure'] = dict(error=repr(error), traceback=traceback.format_exc(), context=current)
        raise
    finally:
        row.update(attempts=row['attempts'] + 1, last_batch_new_keys=new,
                   real_incoming_I_retained=True, pending_inputs=[0, 128],
                   own_RTI_and_resumed_full_NMI_RAM_maps_ZP_SMC_stack_ordered_IO_exact=True,
                   dedup_key='physical PC, SP, incoming I, all four physical maps and logical A/C shadows',
                   scope='Only reached valid initialized instruction boundaries in the listed fixtures; all static source heads are inventoried separately. Masked IRQ attempts are not counted as unmasked vectors. No DMA or nested-NMI claim.')
        update()
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', choices=STAGES + ('all',), required=True)
    ap.add_argument('--max-new-cuts', type=int, default=192)
    args = ap.parse_args(); assert 1 <= args.max_new_cuts <= 1000
    q = json.loads(OUT.read_bytes()) if OUT.exists() else dict(stages={}, attempts=[])
    before = Status.bindings()
    if q.get('bindings') and q['bindings'] != before:
        own = Path(__file__).resolve().relative_to(ROOT).as_posix()
        assert not q.get('passed') and q.get('writer_stopped')
        assert all(before.get(k) == v for k, v in q['bindings'].items() if k != own)
        q.setdefault('prior_fixture_failures', []).append(dict(
            receipt_SHA256=H(OUT.read_bytes()), source_SHA256=q['bindings'][own],
            failure=q.pop('failure', None), stages=q['stages'], qualified=False,
            classification='Unfinished adapter revision. Metadata corrections and the overstrong foreign-Pit pre/post-NMI scratch assumption remain negative evidence; all stages are rerun under the final source.'))
        q['stages'] = {}; q.pop('covered_keys', None)
    q.update(passed=False, writer_stopped=False, source_only=True, Mesen=False, ROM_files=0,
             Downloads_writes=0, candidate_SHA256=PIN, bindings=before)
    OUT.parent.mkdir(parents=True, exist_ok=True)

    def save():
        OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n')

    save(); started = time.monotonic()
    try:
        raw, image, identity = images(); assert H(image) == PIN
        q['identity'] = identity
        with ExitStack() as stack:
            stack.enter_context(T.context())
            stack.enter_context(patch.object(T.N, 'NesMPU', CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F, 'NesMPU', CPU))
            stack.enter_context(patch.object(T.B.Profile, 'normal_nmi', T.normal_nmi))
            stack.enter_context(patch.object(IRQ, 'CPU', CPU))
            CPU.watch = CPU.recorder = None
            for stage in STAGES if args.stage == 'all' else (args.stage,):
                if stage == 'initial':
                    q['stages'][stage] = initial(raw, image)
                elif stage == 'publication':
                    q['stages'][stage] = publication(image)
                elif stage == 'retire-parent':
                    q['stages'][stage] = retirement_parent(raw, image)
                else:
                    while True:
                        row = irq(image, stage, q, save, args.max_new_cuts)
                        if args.stage != 'all' or row['complete']:
                            break
                save(); print('RYU_IRQ_1212_STAGE ' + stage + ' ' + str(q['stages'][stage]['passed']), flush=True)
        assert all(H((ROOT / name).read_bytes()) == digest for name, digest in before.items())
        q['bindings_unchanged_at_end'] = True
        q['source_review_complete'] = set(STAGES) <= set(q['stages']) and all(row['passed'] for row in q['stages'].values())
        q['passed'] = q['source_review_complete']
        q['attempts'].append(dict(stage=args.stage, seconds=round(time.monotonic() - started, 3),
                                  complete=all(row.get('complete', True) for row in q['stages'].values())))
    except BaseException as error:
        q['failure'] = dict(stage=args.stage, error=repr(error), traceback=traceback.format_exc())
        raise
    finally:
        CPU.watch = CPU.recorder = None; q['writer_stopped'] = True; save()
        print('RYU_IRQ_1212 ' + json.dumps(dict(stage=args.stage, complete=q['stages'].get(args.stage, {}).get('complete'),
              covered_keys=len(q.get('covered_keys', [])), SHA256=H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
