"""Reproduce the fixed DMC funding proof, retaining one aggregate receipt."""
import argparse
from itertools import product
import json
from pathlib import Path

import compose_shared_dmc_funding_1130 as C


def qualify(parent):
    import check_legacy_ui_weapon_dispatch_1130 as Q
    import check_shared_resolver_tail_1130 as Shared
    N, W = Q.N, Q.W
    image = C.compose(parent)
    assert C.inverse(image, expected_parent=parent) == parent
    ownership = C.ownership(parent)
    bundle = W.Symbols.bundle()
    pair = [Q.seed(raw, bundle) for raw in (parent, image)]

    def caller(m, req, priority, status, e, flags, mode):
        N.put(m, CurrentBank=155, CurrentBankC=156, SelectedCharacter=5,
              MmDeathFlag=(mode == 1), GameEngineSubroutine=11 if mode == 2 else 8,
              GuestCombinedEnable=31, BassDmcActive=3 if priority else 0,
              Cv3DmcPriority=priority, Cv3DmcPending=req)
        m.raw_page(1, 155)
        m.raw_page(2, 156)
        m.raw_page(3, e | 128)
        m[0x4015], m[0xE2] = status, 0xA5
        m.writes.clear()
        m.ram_writes.clear()
        m.ppu_log.clear()
        cpu = N.NesMPU(memory=m, pc=0xDF71)
        cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 0x83, 7, 0xFD, flags, 224
        cpu.stPushWord(0x5AFF)
        for _ in range(500):
            if cpu.pc == 0xA445:
                return cpu
            assert m[cpu.pc], ('Caller BRK', hex(cpu.pc), m.rawtags)
            cpu.step()
        raise AssertionError('Caller bound')

    cases, deltas = 0, {}
    for req, priority, status, e, flags, mode in product(
            (0, 0x71, 0x72, 0x73, 0x74, 0x75, 0x76, 0x77, 255),
            (0, 5, 9), (15, 31), C.ALIASES, (0x20, 0x69, 0xE1), range(3)):
        cpus = [caller(m, req, priority, status, e, flags, mode) for m in pair]
        regs = [(c.a, c.x, c.y, c.p, c.sp) for c in cpus]
        assert regs[0] == regs[1], ('Caller registers', req, priority, status, e, flags, mode)
        assert Q.state(pair[0]) == Q.state(pair[1])
        assert bytes(pair[0][0x15A:0x17B]) == bytes(pair[1][0x15A:0x17B])
        apu = [[(a, v) for a, v in m.writes if 0x4000 <= a <= 0x4017] for m in pair]
        assert apu[0] == apu[1]
        delta = cpus[1].processorCycles - cpus[0].processorCycles
        deltas[delta] = deltas.get(delta, 0) + 1
        cases += 1

    cuts, seen = [], set()
    for req, priority, e, mode in product((0x72, 0x76), (0, 5), C.ALIASES, (0, 1)):
        m = Q.seed(image, bundle)
        N.put(m, CurrentBank=155, CurrentBankC=156, SelectedCharacter=5,
              MmDeathFlag=mode, GameEngineSubroutine=8, GuestCombinedEnable=31,
              BassDmcActive=3 if priority else 0, Cv3DmcPriority=priority,
              Cv3DmcPending=req)
        m.raw_page(1, 155)
        m.raw_page(2, 156)
        m.raw_page(3, e | 128)
        m[0x4015], m[0xE2] = 31, 0xA5
        cpu = N.NesMPU(memory=m, pc=0xDF71)
        cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 0x83, 7, 0xFD, 0x61, 224
        cpu.stPushWord(0x5AFF)
        for _ in range(500):
            if cpu.pc == 0xA445:
                break
            if (0xFE15 <= cpu.pc < 0xFE40 or cpu.pc in (0x80C2, 0x80C5, 0x80C8) or
                0xDAF7 <= cpu.pc < 0xDB8A or
                cpu.pc in (0xDF7C, 0xDF8D, 0xDF90, 0xDFAC, 0xDFAD)):
                key = (cpu.pc, cpu.sp, tuple(m.rawtags), m[0x7DA1],
                       m[0x715D], m[0x715E], cpu.a)
                if key not in seen:
                    seen.add(key)
                    cuts.append(Shared.clone(cpu))
            assert m[cpu.pc]
            cpu.step()
        else:
            raise AssertionError('Source cut bound')

    def view(cpu):
        m = cpu.memory
        return ((cpu.a, cpu.x, cpu.y, cpu.p & 0xEF, cpu.sp, cpu.pc),
                bytes(m[0x101+cpu.sp:0x200]), bytes(m[0x15A:0x17B]),
                bytes(m[3:11]), tuple(m.rawtags), tuple(bytes(a) for a in m.ram),
                m[0x7DA1], m[0x145])

    def finish(cpu, stop):
        for _ in range(200000):
            if (cpu.pc, cpu.sp) == stop:
                return
            assert cpu.memory[cpu.pc], ('ISR BRK', hex(cpu.pc), cpu.memory.rawtags)
            cpu.step()
        raise AssertionError('ISR bound')

    vectors, reconciled = {}, {}
    for sample in cuts:
        for kind in ('nmi', 'irq'):
            cpu, ref = Shared.clone(sample), Shared.clone(sample, parent)
            for value in (cpu, ref):
                value.memory.writes.clear()
                value.memory.ram_writes.clear()
                value.memory.ppu_log.clear()
            before, stop = view(cpu), (cpu.pc, cpu.sp)
            getattr(cpu, kind)()
            getattr(ref, kind)()
            finish(cpu, stop)
            finish(ref, stop)
            assert view(cpu) == view(ref), ('Original ISR pair', kind, hex(sample.pc))
            assert Q.state(cpu.memory) == Q.state(ref.memory)
            expected, maps = list(before), list(before[4])
            after_maps = list(view(cpu)[4])
            if maps[3] != after_maps[3]:
                # The unchanged audio vector may normalize an old sample
                # alias to E127. Both byteimages execute that exact behavior.
                assert maps[3] in (247, 248, 253) and after_maps[3] == 255
                assert (0x5117, 255) in cpu.memory.writes
                maps[3] = after_maps[3]
                expected[4] = tuple(maps)
                key = kind + '_original_E_normalization'
                reconciled[key] = reconciled.get(key, 0) + 1
            if maps != after_maps:
                assert sample.pc == 0x80C5
                assert bytes(sample.memory[sample.pc:sample.pc+3]) == bytes.fromhex('8d1651')
                assert sample.a == sample.memory[0x7DA1]
                maps[2] = sample.memory[0x7DA1]
                expected[4] = tuple(maps)
                reconciled[kind] = reconciled.get(kind, 0) + 1
            assert view(cpu) == tuple(expected), ('Foreground restore', kind, hex(sample.pc))
            assert cpu.memory.writes == ref.memory.writes
            assert cpu.memory.ram_writes == ref.memory.ram_writes
            assert cpu.memory.ppu_log == ref.memory.ppu_log
            vectors[kind] = vectors.get(kind, 0) + 1

    snapshots = [
        Path(C.__file__), Path(__file__),
        Path(Q.__file__), Path(Shared.__file__), Path(N.__file__),
        Path(W.__file__), Path('tools/audit/check_tmnt_render_oa.py'),
        Path('tools/audit/verify_native_relocation.py'),
        Path('src/cv3_dmc_gate.inc'), Path('src/cv3_dmc_complete.s'),
        Path('src/roster_audio.s'), Path('src/audio/roster/castlevania.inc')]
    root = Path(__file__).resolve().parents[2]
    bindings = {}
    for path in snapshots:
        resolved = path.resolve()
        bindings[str(resolved.relative_to(root)).replace('\\', '/')] = C.H(path.read_bytes())
    return dict(
        passed=True, parent_SHA256=C.H(parent), candidate_SHA256=C.H(image),
        inverse_exact=True, extents=[
            dict(file_offset=at, bytes=len(old), before_SHA256=C.H(old), after_SHA256=C.H(new))
            for at, old, new in C.static_extents()],
        source_SHA256=bindings, symbol_snapshot_ROM_SHA256=C.H(bundle['raw']),
        ownership=ownership,
        finite=dict(cases=cases, cycle_delta_hist=deltas,
                    real_caller_boundary='Cv3DmcBeforeCv1 through real CvAudioPlay first LDA E2',
                    all_application_RAM_SMC_APU_AXYP_SP_exact=True),
        interrupts=dict(captured_contexts=len(cuts), vectors=vectors,
                        pending_mapper_and_original_E_reconciliations=reconciled,
                        unchanged_vectors_application_state_and_ordered_bus_writes_exact=True,
                        foreground_AXYP_SP_live_page1_all33SMC_ACmaps_preserved=True),
        funding_only=True, Ryu_unchanged=True, helper_not_installed=True,
        files_written=1, ROM_copies=0, Mesen=False, installed=False,
        scope='Source CPU fixed-gate funding proof; tail-site qualification is a separate component.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    parent = args.parent.read_bytes()
    assert C.H(parent) == C.PARENT, 'Reproduce against the exact retained 0b731 parent'
    proof = qualify(parent)
    args.output.mkdir(parents=True, exist_ok=True)
    target = args.output / 'receipt.json'
    target.write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps(dict(passed=True, parent_SHA256=proof['parent_SHA256'],
                         candidate_SHA256=proof['candidate_SHA256'],
                         source_SHA256=proof['source_SHA256'],
                         finite=proof['finite'], interrupts=proof['interrupts'],
                         receipt_SHA256=C.H(target.read_bytes()), files_written=1),
                     separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()

