"""Compare a private schedule with the installed nightly without producing captures."""
import json
from pathlib import Path

import capture_lives_native_1214 as native
import study_card_schedule_1215 as trial
from check_lives_reset_comparison_1215 import read


def source(raw, image):
    trial.split.check_memory()
    test = trial.fill.F.test
    for task, end in ((0xb279, 0xb260), (1, 0xb2db), (2, 0xb688)):
        for owner in (0, 1, 2, 3, 4, 5, 6, 27, 255):
            left, before = test(raw, task, end, owner)
            right, after = test(image, task, end, owner)
            if task != 2:
                assert left == right
                if task == 0xb279:
                    assert after < before
                    assert [v for i, v in right[-1] if i == 0x2007] == ([36]*960+[0]*64)*2
                continue
            # B688 jumps to BFE9, which saves A twice. X is replaced at B699.
            assert left[0] == right[0] == 0 and left[2:5] == right[2:5]
            assert right[1] == (0 if owner else left[1])
            assert right[-1][:2] == [(0x1dd, 0xb2), (0x1dc, 0xc5)]
            writes = right[-1][2:]
            assert all(value == 0 for _, value in writes)
            assert {i for i, _ in writes} == (set(range(0x6051, 0x6871)) if owner else set())
    print('Fill, intermediate and top-line checks passed')


def compare(raw, image):
    a, b = map(native.T.H, (raw, image))
    data = json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
    groups = data['lives_native_foot']
    pairs = []
    for name, entry in groups[b].items():
        old, new = read(groups[a][name], a), read(entry, b)
        assert old['images'] == new['images'], name
        pairs.append((old['frames'], new['frames']))
        if any(y > x for x, y in zip(*pairs[-1])):
            print('Regression', name, pairs[-1])
    print('Matched pairs', len(pairs))
    for rows in zip(*pairs):
        print('Phase totals', list(map(sum, zip(*rows))), 'clean', sum(not any(row) for row in rows))
    assert len(pairs) == 101 and groups[a].keys() == groups[b].keys()


if __name__ == '__main__':
    import sys
    raw = native.T.B.ROM.read_bytes()
    image = trial.compose(raw)
    assert trial.inverse(image) == raw
    source(raw, image)
    if '--source-only' not in sys.argv:
        compare(raw, image)
