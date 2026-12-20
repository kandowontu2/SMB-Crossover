"""Compare native card captures to the complete historical roster and flag lag."""
import json
import argparse
from pathlib import Path

BASE = '49e805a69f02c5af58a3761c1a3dd593f1f5d5ca2b641cb3dd9b6dd2a02e6094'
INSTALLED = '44cf561dedf14e71121292fc2c53a5fdf3331d8f90e8c84d43c1c7579dfcf7b1'
TEST = 'c9e80eeef72f45c0e7badc81fdabba5de91c42626faf68eea431c5d23f04ec93'
YIELD = 'efd48fb580f295d675f6bda557dca93978be31d385a7d392b77d0e21830c0993'
MUSIC = '51da340f8e41b31d8a6ce2c96ae2099848a8016c3a03bcdf9760b234cb57437e'
MIRROR = '1f13e6da5c0c70b7521a58200e2975210bf3827644e210993637c418faeab8b9'
COMBINED = '8579d21526d486ba4ee6729acfeb5d131f5af156d5c6559622f617fcee7fbc28'
PHASES = ('before_lives', 'loading_lives', 'visible_lives', 'stage')


def report(data, digest, cards_only):
    group = data['lives_native_foot']
    reference, run = group[BASE], group[digest]
    assert len(reference) == 101 and run.keys() <= reference.keys()
    changed, missed, historical = [], {}, []
    for name, entry in run.items():
        receipt = entry['receipt']
        assert receipt['passed'] and receipt['native_execution']['ROM_SHA256'] == digest, name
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
    if digest in (MUSIC, MIRROR, COMBINED):
        def total(entry):
            return sum(p['input_free_frames'] for p in entry['receipt']['qm']['controller_frame_phases'].values())
        previous = {COMBINED: MIRROR, MIRROR: MUSIC, MUSIC: YIELD}[digest]
        delta = {name: sum(row)-total(group[previous][name]) for name,row in missed.items()}
        print('Improved', sum(v<0 for v in delta.values()), 'worse', [n for n,v in delta.items() if v>0])
    for phase, counts in zip(PHASES, zip(*missed.values())):
        print(phase, 'affected', sum(bool(c) for c in counts), 'largest',
              sorted(((c, n) for c, n in zip(counts, missed) if c), reverse=True)[:8])
    assert reference.keys() == run.keys(), 'Roster incomplete'
    assert not changed, 'Review different lives screenshots'
    if cards_only:
        print('Card comparison only. Repeat and lag gates excluded.')
        return
    repeats = data['lives_init_repeat'].get(digest, {})
    for name, entry in repeats.items():
        maps = entry['maps']
        assert [m['lives'] for m in maps] == [2, 1, 0] and maps[-1]['play'] == 120, name
        assert all(m['early'] == 0 and m['indexedStoreReads'] == 1481
                   and m['written'] == [416]*5 for m in maps), name
    print('Repeat map checks', len(repeats))
    assert repeats.keys() == run.keys(), 'Repeat coverage incomplete'
    assert not any(map(any, missed.values())), 'Missed controller reads remain'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    version = parser.add_mutually_exclusive_group()
    version.add_argument('--palette-yield', action='store_true')
    version.add_argument('--early-music', action='store_true')
    version.add_argument('--mirror', action='store_true')
    version.add_argument('--combined', action='store_true')
    parser.add_argument('--cards-only', action='store_true')
    args = parser.parse_args()
    report(json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes()),
           COMBINED if args.combined else MIRROR if args.mirror else MUSIC if args.early_music else YIELD if args.palette_yield else TEST,
           args.cards_only)
