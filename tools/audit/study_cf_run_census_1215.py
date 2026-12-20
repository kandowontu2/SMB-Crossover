"""Read-only census of literal and history run lengths on the current mount."""
from collections import Counter
from unittest.mock import patch
import study_cf_short_gamma_1215 as code


def census():
    counts = Counter()
    prior = code.batch.Prior
    labels = code.program()[1]

    class CPU(prior.CPU):
        def step(self):
            m = self.memory
            if m.rawtags[1] == 2 and self.pc in (labels['PutByte'], labels['HistoryRun']):
                counts['literal' if self.pc == labels['PutByte'] else 'history', self.y or 256] += 1
            return super().step()

    with patch.object(prior, 'CPU', CPU):
        code.batch.one(code.batch.T.ROM.read_bytes(), labels)
    for kind in ('literal', 'history'):
        print(kind, sorted((n, count) for (k, n), count in counts.items() if k == kind), flush=True)
        print('total', sum(count for (k, n), count in counts.items() if k == kind),
              'bytes', sum(n*count for (k, n), count in counts.items() if k == kind), flush=True)


if __name__ == '__main__':
    census()
