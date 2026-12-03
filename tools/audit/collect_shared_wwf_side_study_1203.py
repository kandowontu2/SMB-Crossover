"""One unqualified durable source-study checkpoint; no ROM output.

The caller supplies a completed full stage object.  Executed checker hashes
are retained separately from this receipt-only writer's current bindings.
"""
from hashlib import sha256
import argparse
import ctypes
import json
import os
from pathlib import Path
import sys

import check_shared_wwf_side_forward_1203 as Q

ROOT = Q.ROOT
OUT = ROOT/'build/shared-wwf-side-study-1203/receipt.json'
H = lambda data: sha256(data).hexdigest()


def bindings():
    result = {}
    for module in tuple(sys.modules.values()):
        name = getattr(module, '__file__', None)
        if not name:
            continue
        path = Path(name).resolve()
        if path.suffix == '.py' and (path.is_relative_to(ROOT) or str(module.__name__).startswith('py65')):
            key = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()
            result[key] = H(path.read_bytes())
    return result


def save_stage(key, value, execution=None):
    assert value['passed'] and value['source_CPU_only'] and not value['Mesen']
    assert value['parent_SHA256'] == Q.C.PARENT
    assert value['candidate_SHA256'] == 'c128a0ec84de03bb905fc331fbf585c06bc3b1025743c0b056226c3cb7c1143f'
    for name, digest in value.get('sources', {}).items():
        assert H((ROOT/name).read_bytes()) == digest, ('Exact executed source is still current', name)
    data = json.loads(OUT.read_text()) if OUT.exists() else dict(
        passed=False, source_CPU_only=True, Mesen=False, ROM_copies=0,
        parent_SHA256=Q.C.PARENT, candidate_SHA256=value['candidate_SHA256'], stages={},
        candidate_qualified=False,
        pending=['Independent funding/ingress', 'Complete callback domains',
                 'Changed-cut IRQ/NMI/lifetimes', 'Root native qualification'])
    assert not data['passed'] and key not in data['stages']
    data['stages'][key] = dict(value=value, execution=execution or {})
    data['current_bindings'] = bindings()
    data['checkpoint_scope'] = 'Completed full stage objects only. No aggregate qualification until the independent gates are bound; no inferred native/cadence result.'
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    return dict(path=OUT.relative_to(ROOT).as_posix(), SHA256=H(OUT.read_bytes()),
                passed=False, stages=list(data['stages']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names', nargs='+', required=True)
    parser.add_argument('--warm', type=int, default=16)
    parser.add_argument('--updates', type=int, default=1)
    args = parser.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    raw = Q.T.ROM.read_bytes()
    for name in args.names:
        value = Q.mains(raw, names=(name,), warm_updates=args.warm, updates=args.updates)
        key = 'mains_'+name.replace(' ', '_')
        print('WWF_SIDE_CHECKPOINT '+json.dumps(save_stage(key, value,
            dict(protocol='Actual completed Q.mains return flushed before next cohort.',
                 executed_checker_SHA256=H(Path(Q.__file__).read_bytes()),
                 executed_composer_SHA256=H(Path(Q.C.__file__).read_bytes()))),
            separators=(',', ':')), flush=True)
