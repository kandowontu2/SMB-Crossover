"""Root's disjoint full Hogan ISR cohort; one receipt, no Mesen."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import check_shared_wwf_side_isr_1203 as Q

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'build/shared-wwf-side-root-isr-1203/receipt.json'
H = lambda data: sha256(data).hexdigest()
CORE_SHA256 = '6aa2fb2fb7a0ef18deb6c1fedb46e033386f08ef8fe9fc0acae28a9bd1622571'


def bindings():
    result = {}
    for module in tuple(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if not filename:
            continue
        path = Path(filename).resolve()
        if path.suffix == '.py' and (path.is_relative_to(ROOT) or module.__name__.startswith('py65')):
            name = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()
            result[name] = H(path.read_bytes())
    result[Path(__file__).resolve().relative_to(ROOT).as_posix()] = H(Path(__file__).read_bytes())
    return result


if __name__ == '__main__':
    assert not OUT.exists(), 'Never replace a completed root cohort'
    assert H(Path(Q.__file__).read_bytes()) == CORE_SHA256
    raw = Q.T.ROM.read_bytes()
    result = Q.qualify(raw, names=('HULK HOGAN',))
    assert result['passed'] and not result['limited_smoke']
    assert len(result['rows']) == 1 and result['rows'][0]['tested_cuts'] == 41
    assert H(Path(Q.__file__).read_bytes()) == CORE_SHA256
    data = dict(passed=True, source_CPU_only=True, Mesen=False, qualification_complete=False,
        scope='One complete disjoint actual-Main Hogan cohort; combined coverage belongs to the independent ISR aggregate.',
        parent_SHA256=Q.PARENT, candidate_SHA256=Q.CANDIDATE,
        result=result, bindings=bindings(), captures=0, ROM_copies=0, output_files=1)
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    print(json.dumps(dict(passed=True, SHA256=H(OUT.read_bytes()),
        path=OUT.relative_to(ROOT).as_posix(), rows=result['rows'])), flush=True)
