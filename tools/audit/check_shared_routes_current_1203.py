"""Fresh joint Main checks for the disjoint movement/draw composition.

Reuse both unchanged component observers. Remove only the four byte-guarded
old movement mapper transactions and three completed old FF draw transactions.
All retained ordered I/O and complete-Main application state remain literal.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os

import compose_shared_routes_current_1203 as C
import check_shared_d6_movement_main_1203 as D6
import check_shared_ff_hot_draw_main_1203 as FF

H = lambda b: sha256(b).hexdigest()
B, F, T = FF.B, FF.F, FF.T
ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / 'build/shared-routes-current-1203/receipt.json'
SOURCE = Path(__file__).read_bytes()
ORIGINAL_COMPARE = FF.compare


class JointTrace(D6.Trace):
    def run(self, cpu, stop):
        super().run(cpu, stop)
        FF.at_step(cpu)
        cpu.memory.route_d6_rows = self.rows


def compare(a, z, label, endpoints):
    old_rows, new_rows = a.route_d6_rows, z.route_d6_rows
    assert [(q['entry'], q['owner']) for q in old_rows] == [(q['entry'], q['owner']) for q in new_rows]
    original, original_hot = a.joint_io_writes, a.hot_removed
    normalized = D6.normalized(original, old_rows, True)
    assert D6.normalized(z.joint_io_writes, new_rows, False) == z.joint_io_writes
    dropped = set()
    for row in old_rows:
        if row['owner'] >= 37 and row['owner'] != 41:
            start, end = row['start'], row['end']
            dropped.update((start, start + 1, start + 2, end - 2))
    assert dropped.isdisjoint(original_hot), 'Movement and draw transaction scopes overlap'
    kept = [i for i in range(len(original)) if i not in dropped]
    assert [original[i] for i in kept] == normalized
    try:
        a.joint_io_writes = normalized
        a.hot_removed = {new for new, old in enumerate(kept) if old in original_hot}
        return ORIGINAL_COMPARE(a, z, label, endpoints)
    finally:
        a.joint_io_writes, a.hot_removed = original, original_hot


def run(names):
    assert H(Path(FF.__file__).read_bytes()) == '153ece9690d10b315f8633898817d0e13f84e3c537012e086406bd256f215691'
    raw = C.Draw.Prototype.T.ROM.read_bytes()
    composition = C.describe(raw)
    OUTPUT.parent.mkdir(exist_ok=True)
    if OUTPUT.exists():
        data = json.loads(OUTPUT.read_text())
        assert data['candidate_SHA256'] == C.CANDIDATE
    else:
        data = dict(passed=False, parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE,
                    source_CPU_only=True, Mesen=False, composition=composition, stages={})
    for name in names:
        assert name not in data['stages']
        bindings = F.bindings()
        original_main_step = T.B.main_step
        def main_step(memory, pad, trace=None):
            # Cold startup has its own frozen trace factory. Observe its final
            # genuine Main explicitly, rather than assuming that factory uses
            # the complete-Main alias patched inside FF.qualify.
            T.clear(memory)
            chosen = trace if isinstance(trace, JointTrace) else JointTrace()
            return original_main_step(memory, pad, chosen)
        with patch.object(FF, 'C', C), patch.object(B, 'C', C), patch.object(F, 'C', C), \
             patch.object(FF, 'Trace', JointTrace), patch.object(FF, 'compare', compare), \
             patch.object(T.B, 'main_step', main_step):
            result = FF.qualify(raw, name)
        result['cold_comparison_scope'] = 'Final genuine cold Main and its leading normal NMI; no whole-cold ordered-I/O claim'
        assert Path(__file__).read_bytes() == SOURCE
        assert all(H(Path(p).read_bytes()) == value for p, value in bindings.items())
        data['stages'][name] = dict(result=result, bindings=bindings,
            executed_checker_SHA256=H(SOURCE), executed_checker_source=SOURCE.decode(),
            pre_post_python_dependencies_verified=True)
        with OUTPUT.open('w', encoding='utf-8', newline='\n') as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        print('JOINT_ROUTES_MAIN ' + json.dumps(dict(name=name, pairs=result['pairs'],
            histogram=result['cycle_saving_histogram'], SHA256=H(OUTPUT.read_bytes()))), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names', nargs='+', default=['SONIC', 'FF FIGHTER', 'HULK HOGAN', 'MINI MARIO'])
    run(parser.parse_args().names)
