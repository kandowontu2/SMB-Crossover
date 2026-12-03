"""Run the unchanged full-Main comparator against the strict current composer.

The prototype and its hashes are never patched. Only the three checker module
references to the composer are rebound, within a scoped context. Preserve all
base-738 receipt stages and append separately identified current-build checks.
Root must own the existing aggregate writer while this script runs.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os

import compose_shared_ff_hot_draw_current_1203 as C
import check_shared_ff_hot_draw_main_1203 as Main

H = lambda b: sha256(b).hexdigest()
B, F = Main.B, Main.F
SOURCE = Path(__file__).read_bytes()
MAIN_SHA256 = '153ece9690d10b315f8633898817d0e13f84e3c537012e086406bd256f215691'


def run(names):
    assert H(Path(Main.__file__).read_bytes()) == MAIN_SHA256
    raw = C.Prototype.T.ROM.read_bytes()
    composition = C.describe(raw)
    for name in names:
        stage = 'Current696_Main_' + name.replace(' ', '_')
        before = F.bindings()
        with patch.object(Main, 'C', C), patch.object(B, 'C', C), patch.object(F, 'C', C):
            result = Main.qualify(raw, name)
        assert Path(__file__).read_bytes() == SOURCE
        assert all(H(Path(p).read_bytes()) == h for p, h in before.items())
        assert result['parent_SHA256'] == C.PARENT
        assert result['candidate_SHA256'] == C.CANDIDATE
        data = json.loads(F.OUTPUT.read_text())
        assert data['candidate_SHA256'] == C.Prototype.CANDIDATE
        assert stage not in data['stages']
        data['stages'][stage] = dict(result=result, composition=composition,
            composer_rebinding='Scoped Main.C, B.C, F.C only; prototype globals and source unchanged',
            bindings=before, pre_post_python_dependencies_verified=True,
            executed_checker_SHA256=H(SOURCE), executed_checker_source=SOURCE.decode())
        with F.OUTPUT.open('w', encoding='utf-8', newline='\n') as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        print('CURRENT_FF_MAIN ' + json.dumps(dict(stage=stage,
            SHA256=H(F.OUTPUT.read_bytes()), pairs=result['pairs'],
            histogram=result['cycle_saving_histogram'])), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--names', nargs='+', default=['FF FIGHTER', 'HULK HOGAN', 'RASH', 'MINI MARIO'])
    run(parser.parse_args().names)
