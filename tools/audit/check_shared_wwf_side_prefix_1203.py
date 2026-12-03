"""Typed D9 prefix units through the unchanged BC78 PLP; no file writer.

This is a source-fragment proof, not an artificial C1 callback or gameplay
state.  All original owner gates precede A912.  The accepted native target
differs deliberately; actual whole callbacks/ISR are separate obligations.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path

import compose_shared_wwf_side_forward_1203 as C
import check_shared_empty_sfx_mix_1202 as T

ROOT = Path(__file__).resolve().parents[2]
H = lambda data: sha256(data).hexdigest()


class Flat(list):
    def __init__(self, raw):
        super().__init__([0]*65536)
        self.rawtags = [0xFE, 0xD9, 0, 0xFF]
        self.writes = []
        at = C.off(0xD9, 0xA000)
        list.__setitem__(self, slice(0xA000, 0xC000), raw[at:at+8192])

    def __setitem__(self, address, value):
        if isinstance(address, int):
            self.writes.append((address, value&255))
        return super().__setitem__(address, value)


def qualify(raw):
    image = C.compose(raw)
    pair = [T.Strict.Strict(memory=Flat(code), pc=0xA912) for code in (raw, image)]
    counts, hist = Counter(), Counter()
    heads = [set(), set()]

    def case(owner, status, roster, marker, group):
        expected_fast = owner == 29 and roster&7 < 6 and marker != 0x84
        for side, cpu in enumerate(pair):
            m = cpu.memory
            for at, value in ((0x6002, owner), (0x5FE8, roster), (0x1FA, marker),
                              (0x16A, (owner*17+status)&255), (0x16C, 0x58), (0x16D, 0xBC)):
                list.__setitem__(m, at, value)
            cpu.pc, cpu.sp = 0xA912, 230
            cpu.a, cpu.x, cpu.y, cpu.p = owner, (owner^status)&255, (3+(status&3)), status
            cpu.processorCycles = 0
            # This is the existing PHP-owned byte, not a fabricated return
            # address.  The original BC78 PLP remains the flag boundary.
            cpu.stPush(status|0x30)
            m.writes.clear()
            for _ in range(100):
                if cpu.pc == 0xBC79:
                    break
                heads[side].add(cpu.pc)
                cpu.step()
            else:
                raise AssertionError(('Prefix bound', owner, status, roster, marker, side, hex(cpu.pc)))
            assert cpu.sp == 230 and cpu.pc == 0xBC79
            assert cpu.p == status|0x30, ('Original PLP full status', owner, status, cpu.p)
            assert (cpu.x, cpu.y) == ((owner^status)&255, 3+(status&3))
            assert all(at in (0x16C, 0x16D) for at, value in m.writes), ('Prefix store footprint', m.writes)
            assert list.__getitem__(m, 0x16A) == (owner*17+status)&255
            assert list.__getitem__(m, 0x1FA) == marker
        old, new = pair
        targets = [(cpu.a, list.__getitem__(cpu.memory, 0x16C), list.__getitem__(cpu.memory, 0x16D)) for cpu in pair]
        if expected_fast:
            assert targets == [(0xCF, 0xE0, 0xB6), (0xFE, 0x8B, 0x95)], (owner, status, roster, marker, targets)
            assert [m.memory.writes for m in pair] == [[(0x16C, 0xE0), (0x16D, 0xB6)], [(0x16C, 0x8B), (0x16D, 0x95)]]
            counts['native'] += 1
        else:
            assert T.regs(old) == T.regs(new), (group, owner, status, roster, marker, 'Exact fallback registers')
            assert old.memory.writes == new.memory.writes, (group, owner, status, roster, marker, 'Exact fallback stores')
            counts['unchanged_target'] += 1
        counts[group] += 1
        hist[new.processorCycles-old.processorCycles] += 1

    with T.J.strict_context():
        for owner in range(256):
            for status in range(256):
                case(owner, status, 0, 0x83, 'all_raw_and_P')
            if owner%64 == 63:
                print('WWF_SIDE_PREFIX raw='+str(owner+1), flush=True)
        for roster in range(256):
            for marker in range(256):
                for status in (0, 0x31, 0xC0, 255):
                    case(29, status, roster, marker, 'all_roster_marker_bytes')
            if roster%64 == 63:
                print('WWF_SIDE_PREFIX roster='+str(roster+1), flush=True)
        for roster in range(8):
            for marker in (0x83, 0x84):
                for status in range(256):
                    case(29, status, roster, marker, 'all_P_each_role_and_marker_branch')
    assert counts['all_raw_and_P'] == 65536
    assert counts['all_roster_marker_bytes'] == 262144
    assert counts['all_P_each_role_and_marker_branch'] == 4096
    return dict(passed=True, source_CPU_only=True, Mesen=False,
        parent_SHA256=H(raw), candidate_SHA256=H(image), cases=331776,
        counts=dict(counts), prefix_cycle_delta_histogram=dict(hist),
        old_new_executed_heads=[sorted(q) for q in heads],
        actual_saved_PLP_restoration_all8bits_including_model_BU=True,
        fallback_full_AXYP_SP_PC_and_ordered_stores_exact=True,
        accepted_transport_only_expected_bank_and_target_differ=True,
        writes_only_actual_target_low_high=True,
        no_new_RAM_private_writes_or_mapper_in_prefix=True,
        genuine_A912_domain='Original BC58 excludes15/19/34 before A912. All256 raw values are additionally covered as fragment inputs, not newly admitted service callers.',
        marker84_scope='Every marker84 follows original CF/D7 path, including its exact old shadow-C==1 typed branch. No synthetic C1 engine or KIL/BRK endpoint is used.',
        frame_scope='Canonical nonwrapped outer SFC, existing PHP-owned stack byte; SP230 is a typed source-unit frame. No high-SP near-entry or nested hardware-overrun theorem.',
        status_product_scope='All256P×all256raw at nominal role/marker; all65536role/marker bytes×four status patterns; all256P for every low3role and both marker outcomes. PLP is unchanged and restores status on every reached branch.',
        output_files=0, ROM_copies=0,
        sources={Path(p).resolve().relative_to(ROOT).as_posix(): H(Path(p).read_bytes())
                 for p in (__file__, C.__file__, T.__file__)})
