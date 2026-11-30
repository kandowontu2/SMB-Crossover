"""Aggregate actual linked Main instructions; no captures or generated fixtures.

This is a source-CPU cost index, not a native cadence or gameplay pass. Bank
tags and executed PCs are recorded directly, without trusting old labels.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from unittest.mock import patch

import check_shinobi_shared_epoch_1130 as E
import profile_sonic_empty_cpu_1110 as O
import run_global_opening_lag_1129 as Current

N, W, B = E.N, E.W, E.B


class Heat:
    def __init__(self):
        self.pages, self.instructions = Counter(), Counter()
        self.far_calls = Counter()
        self.far_mapping = None

    def run(self, cpu, stop):
        memory = cpu.memory
        self.begin_cycles = cpu.processorCycles
        for _ in range(2500000):
            if (cpu.pc, cpu.sp) == stop:
                return
            pc = cpu.pc
            tag = memory.rawtags[(pc-0x8000)//8192] if pc >= 0x8000 else -1
            target_witness = None
            if pc == 0x0163:
                assert bytes(memory[pc:pc+6]) == bytes.fromhex('8d45018d1551')
                self.far_mapping = (cpu.a, memory[0x145])
            if pc == 0x016b:
                assert memory[pc] == 0x20 and self.far_mapping is not None
                target = memory[pc+1] + 256*memory[pc+2]
                dest, old = self.far_mapping
                # This is the actual JSR operand and the actual accumulator
                # immediately before the mapper store, not a prepared target.
                assert memory.rawtags[1] == dest
                actual = memory.rawtags[(target-0x8000)//8192] if target >= 0x8000 else -1
                # Some real WWF targets execute in C-window RAM while their
                # SFC maps A-window data. Keep both identities distinct.
                self.far_calls[dest, actual, target, old == dest] += 1
                target_witness = target
            before = cpu.processorCycles
            assert memory[pc], ('Actual Main BRK', tag, hex(pc))
            cpu.step()
            if target_witness is not None:
                assert cpu.pc == target_witness, 'Actual JSR reached its live operand'
            elapsed = cpu.processorCycles-before
            self.pages[tag, pc & 0xffe0] += elapsed
            self.instructions[tag, pc] += elapsed
        raise AssertionError(('Actual Main bound', hex(cpu.pc)))


def start(raw, name):
    row = Current.Cadence.Previous.roster(raw)[name]
    bundle = W.Symbols.bundle()
    with patch.object(N, 'Bus', W.ControllerBus):
        memory = O.UI.seed(dict(bundle, raw=raw), row['slot'])
    for _ in range(row['cycle']):
        O.UI.key(memory, 32)
    assert O.UI.menu_name(memory)[0] == name
    begin = O.UI.key(memory, 16)
    N.invoke(memory, 'NativeRareGameMenuRoutineCore::ChkContinue',
             a=begin['A'], x=begin['X'], y=begin['Y'], p=begin['P'])
    N.invoke(memory, 'PauseRoutine', a=0)
    for _ in range(300):
        if tuple(N.get(memory, key) for key in (
                'OperMode', 'OperMode_Task', 'GameEngineSubroutine',
                'Player_Y_Position')) == (1, 3, 8, 176):
            break
        B.main_step(memory, 0, E.Cold())
    else:
        raise AssertionError(('Actual cold bound', name))
    for _ in range(4):
        B.main_step(memory, 0, E.Cold())
    return memory


def profile(raw, name, short=None):
    memory = start(raw, name)
    phases = {}
    for phase, pad, updates in (('idle', 0, short or 48), ('right', 1, short or 16)):
        pages, instructions, far_calls, costs, nmis = Counter(), Counter(), Counter(), [], []
        initial_cycles = 0
        for _ in range(updates):
            assert all(N.get(memory, 'Enemy_Flag', i) == 0 for i in range(6))
            trace = Heat()
            cost, nmi = B.main_step(memory, pad, trace)
            costs.append(cost)
            nmis.append(nmi)
            initial_cycles += trace.begin_cycles
            pages.update(trace.pages)
            instructions.update(trace.instructions)
            far_calls.update(trace.far_calls)
        assert sum(pages.values()) == sum(costs)-initial_cycles
        def top(counter):
            return [dict(tag=tag, pc=f'{pc:04X}', cycles=cycles,
                         per_update=round(cycles/updates, 2))
                    for (tag, pc), cycles in counter.most_common(14)]
        phases[phase] = dict(updates=updates, Main_min=min(costs),
            Main_max=max(costs), Main_total=sum(costs),
            NMI_min=min(nmis), NMI_max=max(nmis),
            top_32_byte_regions=top(pages), top_instructions=top(instructions),
            far_calls=sum(far_calls.values()),
            same_bank_calls=sum(n for (_, _, _, same), n in far_calls.items() if same),
            top_far_targets=[dict(map_A_tag=dest, executed_tag=actual,
                pc=f'{pc:04X}', same_A_bank=same, calls=count)
                for (dest, actual, pc, same), count in far_calls.most_common(20)])
    return dict(character=name, ROM_sha256=sha256(raw).hexdigest(),
        scope='Linked actual Main cost index; not native cadence or full stage',
        phases=phases, files_written=0, captures=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('characters', nargs='+', type=str.upper)
    parser.add_argument('--short', type=int, choices=range(1, 17))
    args = parser.parse_args()
    raw = Current.Cadence.Previous.Timing.ROM.read_bytes()
    Current.current_observer_image(raw)
    for name in args.characters:
        print(json.dumps(profile(raw, name, args.short), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
