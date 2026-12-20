"""Exercise reached instruction boundaries on both sides of the pass switch."""
from unittest.mock import patch
import study_jay_pass_1215 as build

test = build.test
S = test.S


def check(raw, image, name):
    cookie = build.pages.P.P.carrier(image)[0x39d:0x3ad]
    assert test.Q.header_leaf(image, (cookie, cookie))
    cuts = {}
    counts = [0, 0]

    class CPU(S.CPU):
        def step(self):
            pc, m = self.pc, self.memory
            if (0xb8eb <= pc <= 0xb90a or pc == 0xb92f or
                    0xb975 <= pc <= 0xb981 or 0xba61 <= pc <= 0xba90 or
                    0xbac2 <= pc <= 0xbad0) and m.rawtags[1] == 1:
                op = m.ram[1][0x1a61]
                if pc == 0xba61:
                    assert self.y == 0
                    counts[(0x91, 0xc9).index(op)] += 1
                if (pc, op) not in cuts:
                    left, a = test.probe(self, False)
                    right, b = test.probe(self, True)
                    assert left == right and a == b
                    cuts[pc, op] = a['minimum_SP']
            return super().step()

    a, x = S.cold(raw, name)
    with patch.object(S, 'Bus', test.Bus), patch.object(S, 'CPU', CPU):
        b, y = S.cold(image, name)
    assert x['returns'] == y['returns'] and a.ppu_reads == b.ppu_reads
    test.Q.equal(a, b, build.OLD, cookie)
    assert counts[0] == counts[1] > 9000 and len(cuts) > 60
    print(name, counts, len(cuts), min(cuts.values()), x['total_CPU'] - y['total_CPU'], flush=True)
    return dict(counts=counts, boundaries=len(cuts), minimum_sp=min(cuts.values()),
                cycles_saved=x['total_CPU']-y['total_CPU'])


if __name__ == '__main__':
    raw = S.T.ROM.read_bytes()
    image = build.compose(raw)
    assert build.inverse(image) == raw
    for name in ('JAY MCCRAY', 'STEVE HERMANN'):
        check(raw, image, name)
