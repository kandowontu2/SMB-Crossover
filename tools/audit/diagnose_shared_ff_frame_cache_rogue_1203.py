"""In-memory cold-start bisection; no ROM/capture output."""
from collections import deque
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import check_shared_ff_frame_cache_main_1203 as Q

C, T = Q.C, Q.T


def run(raw, trial, label):
    history = deque(maxlen=32)
    original = T.AuditCPU.step
    def step(cpu):
        history.append((T.point(cpu), cpu.sp, cpu.a, cpu.x, cpu.y, cpu.p))
        return original(cpu)
    with T.context(), patch.object(T.AuditCPU, 'step', step):
        try:
            m = T.Q.P.start(trial, 'ROGUE DAWN')
        except Exception as error:
            return dict(label=label, passed=False, ROM_SHA256=C.H(trial), error=repr(error), history=list(history))
        return dict(label=label, passed=True, ROM_SHA256=C.H(trial),
                    final_07EE=list.__getitem__(m, C.LEASE), final_Main=getattr(m, 'joint_last_Main', None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw = C.Begin.ROM.read_bytes()
    image, _ = C.construction(raw)
    variants = [('baseline', set()), ('BE_only', {62}), ('BF_end_only', {63}),
                ('E_bridge_only', {119, 120, 125, 127})]
    result = dict(parent_SHA256=C.H(raw), candidate_SHA256=C.H(image), source_CPU_only=True,
                  ROM_files=0, cases=[], source_SHA256=C.H(Path(__file__).read_bytes()))
    for label, banks in variants:
        trial = bytearray(raw)
        for bank in banks:
            at = 16 + bank * 8192
            trial[at:at + 8192] = image[at:at + 8192]
        case = run(raw, bytes(trial), label)
        result['cases'].append(case)
        args.output.write_text(json.dumps(result, separators=(',', ':')) + '\n', encoding='utf-8')
        print('ROGUE_CACHE_BISECT ' + json.dumps({k: v for k, v in case.items() if k != 'history'}, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
