"""Freeze the independent 876 complete D9/C1 callback-return comparisons.

Genuine parent cold/menu/Main states, captured CPUs and the candidate remain
in memory. Only the optional aggregate receipt is written. This does not
qualify funding ingress, interrupts, native cadence or a complete Main pair.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import compose_shared_side_c1_forward_1202 as C
import check_shared_callback_joint_1130 as J
import check_shared_header_pair_1130 as H
import check_shared_side_prefix_1130 as S

P, N, W, B = J.P, J.N, J.W, J.B
ROOT = Path(__file__).resolve().parents[2]
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT = 'f79b2e30881832f26692fc0c723798531b8d44ee8b92576135539513808dbe97'
IMAGE = '84cf6c64c37f79eb5e08900e10470b5aaa411f1c4df5e50af0ba7f29a7bad2de'
COHORTS = (('EXCITEBIKE', 37), ('BUB', 39), ('SONIC', 43))


def digest(data):
    return sha256(data).hexdigest()


def point(c):
    return (c.memory.rawtags[(c.pc-0x8000)//8192]
            if c.pc >= 0x8000 else -1, c.pc)


def run(c, stop, trace=None):
    for _ in range(500000):
        if (c.pc, c.sp) == stop:
            return c
        if trace:
            trace(c)
        c.step()
    raise AssertionError(('callback bound', point(c), c.sp, stop))


class Capture:
    def __init__(self):
        self.found = []

    def run(self, c, stop):
        def visit(z):
            if point(z) == (0xD9, 0xBC58):
                self.found.append(H.clone(z))
        run(c, stop, visit)


def callback_pair(seed, raw, image, name, flags=None, poison=None):
    a, z = [H.clone(seed, code) for code in (raw, image)]
    if flags is not None:
        a.p = z.p = flags
    if poison is not None:
        bank, ix = poison
        a.memory.ram[bank][0x1FE0+ix] ^= 1
        z.memory.ram[bank][0x1FE0+ix] ^= 1
    sp = a.sp
    m = a.memory
    assert bytes(m[0x101+sp:0x103+sp]) == bytes.fromhex('6d01')
    stop = (m[0x104+sp]+256*m[0x105+sp]+1, sp+5)
    run(a, stop)
    run(z, stop)
    assert S._state(a) == S._state(z), (
        'whole callback', name, flags, poison,
        (a.a, a.x, a.y, a.p, a.sp), (z.a, z.x, z.y, z.p, z.sp),
        [(bank, hex(i), x, y) for bank in range(len(m.ram))
         for i, (x, y) in enumerate(zip(a.memory.ram[bank], z.memory.ram[bank]))
         if x != y][:8])
    return z.processorCycles-a.processorCycles


def dependency_bindings():
    """Bind whole loaded local sources and the actual base CPU implementation."""
    paths = {Path(__file__).resolve(), ROOT/'tools/audit/arthur_cache_host_controls_v1.py'}
    for name, module in tuple(sys.modules.items()):
        filename = getattr(module, '__file__', None)
        if not filename:
            continue
        path = Path(filename).resolve()
        if path.suffix == '.py' and (path.is_relative_to(ROOT) or name.startswith('py65')):
            paths.add(path)
    return {str(path.relative_to(ROOT)).replace('\\', '/')
            if path.is_relative_to(ROOT) else path.as_posix(): digest(path.read_bytes())
            for path in sorted(paths)}


def symbol_binding():
    bundle = W.Symbols.bundle()
    tables = dict(syms=bundle['syms'], segs=bundle['segs'])
    return digest(json.dumps(tables, sort_keys=True, separators=(',', ':')).encode())


def qualify(raw):
    assert C.H(raw) == PARENT
    image = C.compose(raw)
    assert C.H(image) == IMAGE and C.inverse(image, raw) == raw
    before = dependency_bindings()
    symbols = symbol_binding()
    rows = []
    with J.strict_context():
        for name, owner in COHORTS:
            memory = P.start(raw, name)
            actual = N.get(memory, 'SelectedCharacter')
            assert actual == owner, (name, actual, owner)
            cap = Capture()
            B.main_step(memory, 0, cap)
            assert cap.found, (name, 'missing actual D9 side')
            cycles = Counter()
            sample = cap.found[0]
            for seed in cap.found:
                cycles[callback_pair(seed, raw, image, name)] += 1
            for flags in range(256):
                cycles[callback_pair(sample, raw, image, name, flags)] += 1
            for bank in (2, 3):
                for ix in range(16):
                    cycles[callback_pair(sample, raw, image, name, 0xE1, (bank, ix))] += 1
            row = dict(name=name, owner=owner, actual_D9_entries=len(cap.found),
                whole_callback_pairs=sum(cycles.values()), all256inputP=True,
                both_complete_header_single_byte_poisons=32,
                cycle_delta_hist=dict(cycles), exact_all_privateRAM_nofooterwaiver=True,
                AXYP_PC_SP_live_stack_all33SMC_maps_peripherals_exact=True)
            rows.append(row)
            print('DIRECT_C1_ACTUAL_CALLBACK_REVIEW '+json.dumps(row), flush=True)
    bindings = dependency_bindings()
    assert all(bindings[path] == value for path, value in before.items()), 'Source changed during proof'
    assert symbol_binding() == symbols, 'Linked symbol tables changed during proof'
    assert sum(row['whole_callback_pairs'] for row in rows) == 876
    return dict(passed=True, parent_SHA256=C.H(raw), candidate_SHA256=C.H(image),
        source_CPU_only=True, Mesen=False, ROM_copies=0, captures=0,
        paired_callback_returns=876, rows=rows, footer_masks_used=0,
        strict_pre_step_unknown_and_KIL_trap=True,
        menu_imported_class_explicitly_guarded=True,
        actual_parent_cold_then_capture_and_rebind=True,
        C1_entry_stack_contract='Exactly the retired 6D01CF frame is absent; complete native caller returns converge.',
        scope='Four genuine D9 queries per cohort, all256 incoming P on its first query, and32 single-byte full-header poisons. Parent cold/menu/Start is genuine; captured callbacks are cloned and rebound in memory. No whole-Main, IRQ/NMI, funding-ingress or native-cadence claim.',
        checker_SHA256=digest(Path(__file__).read_bytes()),
        composer_SHA256=digest(Path(C.__file__).read_bytes()),
        linked_symbol_tables_SHA256=symbols, dependency_SHA256=bindings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent', type=Path, default=ROM)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = qualify(args.parent.read_bytes())
    if args.output is not None:
        output = args.output.resolve()
        assert output.is_relative_to((ROOT/'build').resolve()) and output != (ROOT/'build').resolve()
        output.mkdir(parents=True, exist_ok=True)
        receipt = output/'receipt.json'
        assert not receipt.exists()
        receipt.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print('D9_WHOLE_CALLBACK_RETURN_PROOF '+json.dumps(result, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
