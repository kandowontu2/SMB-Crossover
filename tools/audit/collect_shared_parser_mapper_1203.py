"""Root-owned disjoint parser ISR cohorts; one durable receipt, no Mesen."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import check_shared_parser_mapper_1203 as Q

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'build/shared-parser-root-isr-1203/receipt.json'
H = lambda b: sha256(b).hexdigest()


def bindings():
    result = {}
    for module in tuple(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if not filename:
            continue
        path = Path(filename).resolve()
        if path.suffix == '.py' and (path.is_relative_to(ROOT) or str(module.__name__).startswith('py65')):
            key = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()
            result[key] = H(path.read_bytes())
    result[Path(__file__).resolve().relative_to(ROOT).as_posix()] = H(Path(__file__).read_bytes())
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='+', choices=('FF FIGHTER', 'SONIC', 'BASS'))
    args = parser.parse_args()
    assert H(Path(Q.__file__).read_bytes()) == '21f89014afa8df994a2f917f7448031488beb6e1669fb8915053cc7839e724a1'
    raw = Q.T.ROM.read_bytes()
    for name in args.names:
        data = json.loads(OUT.read_text()) if OUT.exists() else dict(passed=False, source_CPU_only=True, Mesen=False,
            parent_SHA256=H(raw), stages={})
        assert name not in data['stages'], ('Completed cohort cannot be relabelled', name)
        result = Q.qualify(raw, names=(name,))
        assert result['passed']
        data['stages'][name] = result
        data['bindings'] = bindings()
        data['passed'] = set(data['stages']) == {'FF FIGHTER', 'SONIC', 'BASS'}
        OUT.parent.mkdir(exist_ok=True)
        with OUT.open('w', encoding='utf-8', newline='\n') as stream:
            json.dump(data, stream, indent=2); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        print(json.dumps(dict(name=name, passed=True, SHA256=H(OUT.read_bytes()),
            path=OUT.relative_to(ROOT).as_posix(), all_cohorts_complete=data['passed'])), flush=True)
