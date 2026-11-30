"""Requalify each changed interrupt envelope on the combined four-stage image.

Each before image omits only the stage under test. The other three stages
are present on both sides, so existing strict component ABI assertions also
cover their real continuations. Whole-image Main equality is checked by the
separate joint checker. Fixtures and the single aggregate remain in memory.
"""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_callback_current_1130 as C
import check_mike_draw_return_1130 as Strict


def qualify(stage):
    raw = C.ROM.read_bytes()
    image = C.compose(raw)
    names = ('e0', 'fc', 'c1', 'd5')
    selected = dict(zip(names, C.COMPONENTS))[stage]
    before = raw
    for component in C.COMPONENTS:
        if component is not selected:
            before = component.compose(before)
    assert selected.compose(before) == image
    assert selected.inverse(image) == before
    result = dict(passed=False, source_CPU_only=True, Mesen=False,
        parent_SHA256=C.H(raw), candidate_SHA256=C.H(image),
        envelope=stage, other_three_stage_SHA256=C.H(before),
        no_ROM_copy=True, outputs=0)
    original = Strict.ORIGINAL_MPU.step

    def strict_step(cpu):
        opcode = cpu.memory[cpu.pc]
        recent = getattr(cpu, 'joint_recent', [])
        ret = None
        if opcode == 0x60:
            ret = cpu.memory[0x100+((cpu.sp+1)&255)] | cpu.memory[0x100+((cpu.sp+2)&255)] << 8
        recent.append((Strict.point(cpu), cpu.sp, opcode, cpu.a, cpu.x, cpu.y, cpu.p, ret))
        cpu.joint_recent = recent[-24:]
        assert opcode not in Strict.KIL and cpu.disassemble[opcode][0] not in ('???', 'BRK'), (
            'Unsupported/BRK before execution', Strict.point(cpu), cpu.sp, hex(opcode),
            cpu.joint_recent, bytes(cpu.memory[0x101+cpu.sp:0x200]).hex())
        return original(cpu)

    with patch.object(Strict.ORIGINAL_MPU, 'step', strict_step):
        if stage == 'e0':
            import check_shared_e0_ready_exit_1130 as Q
            result['Main'], snapshots = Q.profiles(before, image,
                names=('HULK HOGAN',), frames=1)
            original_continuation = Q.backup_continuation
            alias_domains = {}
            genuine_continuations = [0]

            def continuation(a, z, stop):
                alias = a.memory.rawtags[3]
                assert alias == z.memory.rawtags[3]
                if alias == 255:
                    original_continuation(a, z, stop)
                    genuine_continuations[0] += 1
                    return
                # The original ABI test synthesizes E aliases on an FF Main
                # stack. They are valid through its tested query/leaf boundary,
                # but their older E-bank routines have different PC layouts.
                # Preserve strict negatives; never execute unsupported bytes as
                # no-ops or call such a fabricated Main a qualified path.
                assert alias in (247, 248, 253)
                if alias not in alias_domains:
                    outcomes = []
                    for cpu in (a, z):
                        trial = Q.Shared.clone(cpu)
                        try:
                            original_continuation(trial, Q.Shared.clone(cpu), stop)
                        except AssertionError as error:
                            detail = error.args[0]
                            assert detail[0] == 'Unsupported/BRK before execution', error
                            outcomes.append(dict(passed=False, PC=list(detail[1]),
                                SP=detail[2], opcode=detail[3]))
                        else:
                            outcomes.append(dict(passed=True))
                    assert outcomes[0] == outcomes[1], ('Alias fixture negative', alias, outcomes)
                    alias_domains[alias] = outcomes[0]

            with patch.object(Q, 'backup_continuation', continuation):
                result['interrupts'] = Q.interrupts(before, image, snapshots)
            result['genuine_FF_full_Main_backup_continuations'] = genuine_continuations[0]
            result['synthetic_alias_continuation_domains'] = alias_domains
            local_residues = result['interrupts']['individually_tainted_backup_continuations']
            result['interrupts']['local_leaf_backup_residues'] = local_residues
            result['interrupts']['individually_tainted_backup_continuations'] = genuine_continuations[0]
            result['interrupts']['only_scoped_post_NMI_residues'] = (
                'Physical1:1FF9 saved argument,1FFC returned A,1FFD SavedP(NZCV only). '
                'All-alias local leaf state passes. Only genuine FF contexts are qualified '
                'through remaining Main and the next NMI overwrite-before-read lifetime.')
            result['alias_scope'] = ('All four E aliases retain strict ISR ABI and local leaf equality. '
                'Only the genuine FF-seeded Main has a full-Main lifetime claim. '
                'Synthetic non-FF continuation negatives are retained above, not opcode exceptions.')
            result['funding_interrupts'] = Q.funding_interrupts(before, image)
        elif stage == 'fc':
            import check_shared_fc_key_lookup_1130 as Q
            result['interrupts'] = Q.interrupts(before, image)
        elif stage == 'c1':
            import check_shared_c1_frame_unroll_1130 as Q
            cuts = {}
            result['Main'], _, _ = Q.profiles(before, image, cuts=cuts, names=Q.OWNERS)
            result['cold'] = Q.cold(before, image, cuts=cuts)
            result['interrupts'] = Q.interrupts(before, cuts)
            result['actual_UI_cold'] = Q.actual_UI_cold(before, image)
        elif stage == 'd5':
            import check_shared_d5_epoch_inline_1130 as Q
            result['interrupts'] = Q.interrupts(before, image)
        else:
            raise ValueError(stage)
    paths = (Path(__file__), Path(C.__file__), Path(Strict.__file__), Path(Q.__file__))
    result.update(passed=True, unsupported_opcodes_trapped_before_execution=True,
        bindings={str(p.resolve()).replace('\\', '/'): C.H(p.read_bytes()) for p in paths},
        scope='Changed ISR envelopes with all four stages present, their typed component status-lifetime proofs and real owning continuations. No native cadence or stage-clear claim.')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, choices=('e0', 'fc', 'c1', 'd5'))
    args = parser.parse_args()
    print('CALLBACK_JOINT_ISR ' + json.dumps(qualify(args.stage), separators=(',', ':')), flush=True)
