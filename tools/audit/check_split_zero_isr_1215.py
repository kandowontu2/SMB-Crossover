"""Probe real reset calls at instruction heads and loop boundaries."""
from collections import Counter
from unittest.mock import patch
import sys
import qualify_lives_ready_1215 as Q
import study_split_five_1215 as trial


class Found(Exception):
    pass


def run(image, name, scan=False):
    original = Q.I.recorder
    seen, counts, entries = set(), Counter(), []
    accesses = set()
    minimum = 255

    def probe(cpu, kind):
        bus = type(cpu.memory)
        step = Q.N.NesMPU.step
        get, put = bus.__getitem__, bus.__setitem__
        before = {}
        def note(op, addr):
            if isinstance(addr, int) and 0 <= addr <= 0x74c and not (
                    0xde <= addr < 0xec or 0x137 <= addr < 0x300):
                accesses.add((kind, op, hex(addr)))
        def read(m, addr):
            note('r', addr)
            return get(m, addr)
        def write(m, addr, value):
            note('w', addr)
            if isinstance(addr, int) and 0 <= addr <= 0x74c and not (
                    0xde <= addr < 0xec or 0x137 <= addr < 0x300):
                before.setdefault(addr, (m, get(m,addr)))
            return put(m, addr, value)
        def traced(c):
            with patch.object(bus, '__getitem__', read), patch.object(bus, '__setitem__', write):
                return step(c)
        with patch.object(Q.N.NesMPU, 'step', traced):
            result = Q.ISR.probe(cpu, kind)
        for addr, (m, old) in before.items():
            assert get(m,addr) == old, (name, kind, hex(cpu.pc), hex(addr), old, get(m,addr))
        return result

    def recorder(base):
        class CPU(original(base)):
            def step(self):
                nonlocal minimum
                if 0xe410 <= self.pc < 0xe43d and not getattr(self.memory, 'portrait_isr_arena', False):
                    tag, pc = Q.T.point(self)
                    if scan and pc == 0xe410:
                        raise Found(tag, self.y, self.sp)
                    if tag in (0xab, 0xed, 0xee, 0xf7, 0xf8, 0xfd, 0xff):
                        if pc == 0xe410:
                            entries.append((tag, self.y, self.sp))
                        assert entries and entries[-1][0] == tag
                        boundary = lambda i: i if i in (0, 1, 2, 9, 10, 11, 74, 110, 255) else None
                        key = len(entries), pc, boundary(self.x), boundary(self.y)
                        if key not in seen:
                            seen.add(key)
                            for kind in ('IRQ', 'NMI'):
                                result = probe(self, kind)
                                counts[kind + ('_masked' if result['masked'] else '')] += 1
                                minimum = min(minimum, result['minimum_SP'])
                return super().step()
        return CPU

    try:
        with patch.object(Q.I, 'recorder', recorder):
            Q.capture(image, name)
    except Found as found:
        print(name, found.args, flush=True)
        return found.args[0]
    print(name, entries, counts, minimum, sorted({a for _,_,a in accesses}), flush=True)
    assert counts['NMI'] and counts['IRQ'] and minimum > 0x36


if __name__ == '__main__':
    image = trial.compose(trial.first.reset.Old.C.Lives.ROM.read_bytes())
    if sys.argv[1] == '--roster':
        from capture_lives_native_1214 import T
        roster = T.Q.R.PREV.roster(image)
        assert len(roster) == 101
        for name in roster:
            run(image, name)
    elif sys.argv[1] == '--all-banks':
        from capture_lives_native_1214 import T
        banks = {}
        for name in T.Q.R.PREV.roster(image):
            tag = run(image, name, True)
            banks.setdefault(tag, []).append(name)
        print(banks)
    elif sys.argv[1] == '--scan':
        for name in sys.argv[2:]:
            run(image, name, True)
    elif sys.argv[1:] == ['--find109']:
        from capture_lives_native_1214 import T
        for name in reversed(list(T.Q.R.PREV.roster(image))):
            if run(image, name, True) == 0xed:
                run(image, name)
                break
        else:
            raise AssertionError('No E109 producer')
    else:
        for name in sys.argv[1:]:
            run(image, name)
