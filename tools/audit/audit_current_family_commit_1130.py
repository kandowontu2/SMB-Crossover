"""Read/write witnesses for actual $5FFF accesses, without generated fixtures.

This sampled reader census is not a proof that unvisited aliases are absent.
No ROM changes, emulator launches or output files are made.
"""
from collections import Counter
from hashlib import sha256
import json
from unittest.mock import patch

import profile_current_cpu_pages_1130 as Profile

N, B = Profile.N, Profile.B


def inspect(raw, name):
    events = Counter()
    current = [None]
    old_step, old_get, old_set = N.NesMPU.step, N.Bus.__getitem__, N.Bus.__setitem__

    def step(cpu):
        current[0] = cpu
        try:
            return old_step(cpu)
        finally:
            current[0] = None

    def capture(memory, address, kind, value):
        cpu = current[0]
        if address == 0x5fff and cpu is not None and cpu.memory is memory:
            pc = cpu.pc
            tag = memory.rawtags[(pc-0x8000)//8192] if pc >= 0x8000 else -1
            # During an instruction the CPU PC can point past its operand.
            # Save the actual entry separately; do not call it an entry PC.
            events[(phase[0], tag, entry[0], kind, value, cpu.a)] += 1

    def get(memory, address):
        value = old_get(memory, address)
        if isinstance(address, int):
            capture(memory, address, 'read', value)
        return value

    def put(memory, address, value):
        if isinstance(address, int):
            capture(memory, address, 'write', value)
        return old_set(memory, address, value)

    entry, phase = [None], ['cold']
    def entered(cpu):
        entry[0] = cpu.pc
        return step(cpu)

    with patch.object(N.NesMPU, 'step', entered), patch.object(N.Bus, '__getitem__', get), patch.object(N.Bus, '__setitem__', put):
        memory = Profile.start(raw, name)
        for pad in (0, 1, 0x81, 0, 2, 0x82, 0x40, 0):
            phase[0] = f'pad{pad:02X}'
            B.main_step(memory, pad, Profile.E.Cold())
    rows = [dict(phase=phase, tag=tag, entry=f'{pc:04X}', kind=kind,
                 value=value, accumulator=a, count=count)
            for (phase, tag, pc, kind, value, a), count in sorted(events.items())]
    return dict(character=name, ROM=sha256(raw).hexdigest(),
        scope='Actual cold/menu and eight sampled Main inputs, including normal NMI. Unvisited aliases remain unknown.',
        events=rows, files_written=0, captures=0)


if __name__ == '__main__':
    import sys
    raw = Profile.Current.Cadence.Previous.Timing.ROM.read_bytes()
    for name in sys.argv[1:]:
        print(json.dumps(inspect(raw, name.upper()), separators=(',', ':')), flush=True)
