"""Read actual current callback lookup inputs; no generated files or emulation writes.

Only normal menu/cold construction and native controller/NMI stepping are used.
The trace records the physical FC:A4FB entry, never its repeated CMP loop.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import profile_current_cpu_pages_1130 as Profile

PARENT = '61357f1e5ba59f6ec2fe34ebb1e4d0e59d774bd4966971826104bd562a6d9dab'


def profile(raw, names):
    assert sha256(raw).hexdigest() == PARENT
    N = Profile.N
    original = N.NesMPU
    counts, rows = Counter(), []
    active = False

    class Observer(original):
        def step(self):
            if active and self.pc == 0xa4fb and self.memory.rawtags[1] == 0xfc:
                counts[self.a, self.p & 1, self.y] += 1
            return super().step()

    with patch.object(N, 'NesMPU', Observer):
        for name in names:
            active = False
            memory = Profile.start(raw, name)
            counts.clear()
            active = True
            for pad in (0, 0, 0, 0, 1, 1, 1, 1):
                Profile.B.main_step(memory, pad, Profile.E.Cold())
            rows.append(dict(character=name, updates=8, inputs=[
                dict(A=key, C=carry, Y=y, calls=value)
                for (key, carry, y), value in sorted(counts.items())]))
            print(json.dumps(rows[-1]), flush=True)
    return rows


if __name__ == '__main__':
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    profile(raw, ('MARIO', 'BASS', 'HULK HOGAN', 'FF FIGHTER', 'PRINCE PERSIA'))
