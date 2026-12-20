"""Compare real Mesen starts and repeat-life clocks for the stage cue."""
from pathlib import Path
import json
import sys
from check_lives_phase_cost_1215 import PHASES
from check_lives_reset_comparison_1215 import read
from check_gimmick_windows_1215 import check_timer
from bind_split_five_1215 import RESET, IMAGE
from capture_lives_native_1214 import T
import study_stage_tokens_1215 as trial


def review(data, partial=False):
    raw = T.B.ROM.read_bytes()
    assert T.H(raw) == IMAGE
    candidate = trial.compose(raw)
    assert trial.inverse(candidate) == raw
    sha = T.H(candidate)
    group = data['lives_native_foot']
    rows = group[sha]
    names = set(T.Q.R.PREV.roster(raw))
    assert len(names)==101 and set(rows)<=names
    if not partial:
        assert names == set(rows)
    print('Starts', len(rows), 'Downloads controls', len(rows.keys() & group[IMAGE].keys()))
    pairs = {}
    for name, row in rows.items():
        control = IMAGE if name in group[IMAGE] else RESET
        a = read(group[control][name], control)
        b = read(row, sha)
        assert a['images'] == b['images'], name
        pairs[name] = a['frames'],b['frames']
    for i,phase in enumerate(PHASES):
        differences = {name:b[i]-a[i] for name,(a,b) in pairs.items()}
        print(phase,[sum(r[j][i] for r in pairs.values()) for j in range(2)],
              'improved', [k for k,v in differences.items() if v<0],
              'worse', {k:v for k,v in differences.items() if v>0})
    print('No misses', [sum(not any(r[j]) for r in pairs.values()) for j in range(2)])
    for digest in (IMAGE, sha):
        runs = data['lives_init_repeat'][digest]['MR GIMMICK']['maps']
        assert [m['lives'] for m in runs]==[2,1,0] and runs[-1]['play']==120
        for m in runs:
            assert m['boundary']=={'frames':1,'misses':0}
            assert not m['cardWindow']['misses'] and m['stageWindow']['frames']==8
            assert m['entry']-m['card']==m['cardWindow']['frames']+2
        print(digest[:8], 'interval, duration, stage misses',
              [(check_timer(m),m['entry']-m['card'],m['stageWindow']['misses']) for m in runs])
    return pairs


if __name__ == '__main__':
    review(json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes()), '--partial' in sys.argv)
