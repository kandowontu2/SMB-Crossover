"""Compare native card captures to the complete historical roster and flag lag."""
import json
from pathlib import Path

BASE = '49e805a69f02c5af58a3761c1a3dd593f1f5d5ca2b641cb3dd9b6dd2a02e6094'
INSTALLED = '44cf561dedf14e71121292fc2c53a5fdf3331d8f90e8c84d43c1c7579dfcf7b1'
TEST = 'c9e80eeef72f45c0e7badc81fdabba5de91c42626faf68eea431c5d23f04ec93'
PHASES = ('before_lives', 'loading_lives', 'visible_lives', 'stage')


def report(data):
    group = data['lives_native_foot']
    reference, run = group[BASE], group[TEST]
    assert len(reference) == 101 and run.keys() <= reference.keys()
    changed, missed, historical = [], {}, []
    for name, entry in run.items():
        receipt = entry['receipt']
        assert receipt['passed'] and receipt['native_execution']['ROM_SHA256'] == TEST, name
        state = receipt['qm']
        assert state['name_matches_canonical_menu'] and state['stage_display_contract']['passed'], name
        assert len(entry['images']) == len(reference[name]['images']) == 2, name
        control = group[INSTALLED].get(name)
        if control is None:
            historical.append(name)
            control = reference[name]
        else:
            assert control['receipt']['native_execution']['ROM_SHA256'] == INSTALLED
        if entry['images'][1]['SHA256'] != control['images'][1]['SHA256']:
            changed.append(name)
        phases = state['controller_frame_phases']
        assert all(phases[p]['frames'] > 0 for p in PHASES), name
        missed[name] = [phases[p]['input_free_frames'] for p in PHASES]
    print('Tested', len(run), 'changed lives screenshots', changed)
    print('Historical controls', len(historical), 'installed controls', len(run)-len(historical))
    print('No missed reads across observed phases', sum(not any(row) for row in missed.values()))
    for phase, counts in zip(PHASES, zip(*missed.values())):
        print(phase, 'affected', sum(bool(c) for c in counts), 'largest',
              sorted(((c, n) for c, n in zip(counts, missed) if c), reverse=True)[:8])
    for name, entry in data['lives_init_repeat'][TEST].items():
        maps = entry['maps']
        assert [m['lives'] for m in maps] == [2, 1, 0] and maps[-1]['play'] == 120, name
        assert all(m['early'] == 0 and m['indexedStoreReads'] == 1481
                   and m['written'] == [416]*5 for m in maps), name
    print('Repeat map checks', len(data['lives_init_repeat'][TEST]))
    assert reference.keys() == run.keys(), 'Roster incomplete'
    assert not changed, 'Review different lives screenshots'
    assert not any(map(any, missed.values())), 'Missed controller reads remain'


if __name__ == '__main__':
    report(json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes()))
