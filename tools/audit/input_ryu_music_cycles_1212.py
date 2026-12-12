"""Recover f157 input across the later Rogue delivery, in memory only.

Use context() around private native-test composition after Downloads changes.
Running this file delegates its --stage arguments to the frozen checker.
"""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import compose_rogue_reader_music_1212 as Rogue
import check_ryu_music_cycles_1212 as Check


@contextmanager
def context():
    observed = Rogue.ROM.read_bytes()
    parent = Rogue.parent()
    assert Rogue.H(parent) == Rogue.PARENT
    class MemoryROM:
        def read_bytes(self):
            return parent
    with patch.object(Check.C.Joint, 'ROM', MemoryROM()):
        yield dict(observed_Downloads_SHA256=Rogue.H(observed),
                   recovered_f157_SHA256=Rogue.H(parent),
                   current_file_modified=False,
                   adapter_SHA256=Rogue.H(Path(__file__).read_bytes()))


def main():
    with context() as binding:
        Check.main()
    q = __import__('json').loads(Check.OUT.read_bytes())
    q['input_bridge'] = binding
    Check.P.save(q)
    print('RYU_CYCLES_INPUT_RECEIPT ' + Check.H(Check.OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
