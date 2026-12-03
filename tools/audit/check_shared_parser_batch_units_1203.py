"""Typed suffix/stop cases on genuine current distant-parser caller frames.

These are directed source units, not a claim that every flag pattern occurs
in one natural level. No actor is skipped: comparison stops before the caller
processes the first nonzero Floaty control or next occupied slot.
"""
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import check_shared_parser_batch_1203 as B
import compose_shared_parser_batch_1203 as C

T, J, H = B.T, B.T.J, B.H


class Capture:
    def __init__(self):
        self.seeds = {}
    def run(self, cpu, stop):
        for _ in range(2500000):
            if (cpu.pc, cpu.sp) == stop:
                cpu.memory.joint_last_Main = T.regs(cpu)
                return
            if T.point(cpu) == (0x82, 0xA6FC) and not cpu.p&1:
                self.seeds.setdefault(cpu.x, B.Shared.clone(cpu))
            cpu.step()
        raise AssertionError(('Parser unit real Main capture bound', T.point(cpu)))


def endpoint(cpu, stop):
    for _ in range(100000):
        if (cpu.pc, cpu.sp) == stop:
            cpu.memory.joint_last_Main = T.regs(cpu)
            return
        cpu.step()
    raise AssertionError(('Typed suffix bound', T.point(cpu), cpu.sp, stop))


def qualify(raw):
    image = C.compose(raw)
    code, labels, fields = B.worker()
    counts = Counter(); destinations = Counter(); hist = Counter()
    with T.context():
        memory = T.Q.P.start(raw, 'MARIO')
        trace = Capture()
        T.B.main_step(memory, 0, trace)
        assert set(trace.seeds) == set(range(5)), ('Five genuine distant slots', trace.seeds.keys())
        at = C.Native.off(2, 0xA6F4)
        assert raw[at:at+8] == image[at:at+8] == bytes.fromhex('a50ad576a509f55d')
        for first, seed in trace.seeds.items():
            m = seed.memory
            r6, r7 = (list.__getitem__(m, fields[name]) for name in ('R6', 'R7'))
            page = list.__getitem__(m, fields['Enemy_PageLoc']+first)
            xpos = list.__getitem__(m, fields['Enemy_X_Position']+first)
            result = (r6-page-int(r7<xpos))&255
            assert seed.p&0x40 == ((r6^page)&(r6^result)&0x80)>>1
        # Worker and the SFC return restore N/Z through LDA but never write V.
        # Every old omitted parse repeats the same native CMP/SBC operands;
        # zero Floaty/empty actors leave those inputs unchanged in between.
        worker_ops = {line.strip().split()[0].lower() for line in B.SOURCE.splitlines()
                      if line.strip() and not line.strip().endswith(':')}
        assert not worker_ops&{'adc', 'sbc', 'bit', 'plp', 'rti', 'clv'}

        def case(first, flag_mask, floaty_mask, status, extra=None):
            seed = trace.seeds[first]
            sp = seed.sp
            assert T.peek(seed.memory, 0x101+sp, 0x103+sp) == bytes.fromhex('6d01')
            stop_sp = sp+5
            caller = int.from_bytes(T.peek(seed.memory, 0x104+sp, 0x106+sp), 'little')+1
            assert caller == 0x83CE
            changes = {}
            for i in range(first+1, 5):
                changes[fields['Enemy_Flag']+i] = (flag_mask>>(i-first-1))&1
            for i in range(first, 4):
                changes[fields['FloateyNum_Control']+i] = (floaty_mask>>(i-first))&1
            changes.update(extra or {})
            last = first
            fallback = (first >= 4 or changes.get(fields['LoopCommand'], 0) != 0
                        or changes.get(fields['EnemyFrenzyBuffer'], 0) != 0
                        or changes.get(fields['Vine_FlagOffset'], 0) == 1)
            while not fallback and last < 4 and not changes.get(fields['FloateyNum_Control']+last, 0):
                if changes.get(fields['Enemy_Flag']+last+1, 0):
                    break
                last += 1
            pair = [B.Shared.clone(seed, data) for data in (raw, image)]
            elapsed = []
            for cpu in pair:
                # A6FC follows the genuine A6FA SBC Enemy_PageLoc,X. Its V
                # is an output of the first real parse, not an arbitrary
                # public-call argument. Replaying unchanged R6/R7/page/X
                # must produce that same V on every omitted parse.
                cpu.p = (status&0xBE)|(seed.p&0x40)
                for at, value in changes.items():
                    cpu.memory[at] = value
                J.clear(cpu.memory)
                before = cpu.processorCycles
                # The first old return is not the requested endpoint when the
                # batch advances. Continue the genuine caller through its
                # zero-Floaty loop until exactly the new last-slot return.
                for _ in range(100000):
                    if (cpu.pc, cpu.sp, cpu.x) == (caller, stop_sp, last):
                        cpu.memory.joint_last_Main = T.regs(cpu)
                        break
                    cpu.step()
                else:
                    raise AssertionError(('Directed stop bound', first, last, T.point(cpu), cpu.x))
                elapsed.append(cpu.processorCycles-before)
            label = (first, flag_mask, floaty_mask, status, extra)
            J.equal(pair[0].memory, pair[1].memory, ('Typed parser suffix', label),
                    registers=[T.regs(c) for c in pair])
            assert T.peek(pair[0].memory, 0x100, 0x17B) == T.peek(pair[1].memory, 0x100, 0x17B)
            assert pair[0].x == pair[1].x == last
            counts['fallback' if fallback else 'bounded_batch'] += 1
            destinations[str((first, last))] += 1
            hist[elapsed[0]-elapsed[1]] += 1

        for first in range(4):
            for flags in range(1<<(4-first)):
                for floaty in range(1<<(4-first)):
                    for status in (0, 0x3E, 0x80, 0xBE):
                        case(first, flags, floaty, status)
            for status in (v for v in range(0, 256, 2) if not v&0x40):
                case(first, 0, 0, status)
            for name, values in (('LoopCommand', (1, 128, 255)),
                                 ('EnemyFrenzyBuffer', (1, 0x12, 255)),
                                 ('Vine_FlagOffset', (1,))):
                for value in values:
                    for status in (0, 0x3E, 0x80, 0xBE):
                        case(first, 0, 0, status, {fields[name]: value})
        for status in (v for v in range(0, 256, 2) if not v&0x40):
            case(4, 0, 0, status)
    return dict(passed=True, source_CPU_only=True, Mesen=False,
                parent_SHA256=H(raw), candidate_SHA256=H(image),
                source_SHA256=H(Path(__file__).read_bytes()),
                cases=sum(counts.values()), outcomes=dict(counts),
                first_last_slots=dict(destinations), cycle_saving_histogram=dict(hist),
                genuine_first_parser_and_canonical_source_frames=True,
                all_64_raw_P_with_actual_BCC_C0_and_source_SBC_V=True,
                source_V_witness='Unchanged A6F4 CMP(R7,EnemyX) and A6FA SBC(R6,EnemyPage); identical parser screen/stream operands on every skipped empty visit; worker never writes V.',
                rejected_fixture='Forcing V1 independently of the real first A6FA SBC produces an old/new flag difference; excluded inconsistent ingress, not masked.',
                complete_AXYP_SP_live_stack_native0100_017A_privateRAM_and_retained_IO_exact=True,
                exact_first_nonzero_Floaty_or_active_actor_stop=True,
                source_directed_states_not_natural_gameplay_claim=True,
                original_sixth_path_untouched=True, outputs=0)
