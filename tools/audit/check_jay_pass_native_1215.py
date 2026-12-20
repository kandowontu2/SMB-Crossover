"""Compare controller starts and three-life routes against the installed parent."""
import json
from pathlib import Path
import check_lives_reset_comparison_1215 as compare
import study_jay_pass_1215 as build


def check():
    raw = compare.native.T.B.ROM.read_bytes()
    image = build.compose(raw)
    assert build.inverse(image) == raw
    parent, child = map(compare.native.T.H, (raw, image))
    data = json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
    starts = data['lives_native_foot']
    result = dict(parent=parent, candidate=child)
    for name in ('JAY MCCRAY', 'STEVE HERMANN'):
        a, b = [compare.read(starts[h][name], h) for h in (parent, child)]
        assert a['images'] == b['images']
        assert a['frames'][0] - b['frames'][0] == 7
        assert a['frames'][1:] == b['frames'][1:]
        x, y = [starts[h][name]['receipt']['qm'] for h in (parent, child)]
        assert x['confirm_to_lives_frames'] - y['confirm_to_lives_frames'] == 7
        assert x['lives_to_stage_frames'] == y['lives_to_stage_frames']
        repeat = data['lives_init_repeat'][child][name]
        runs = repeat['maps']
        assert [r['lives'] for r in runs] == [2, 1, 0]
        assert all(r['early'] == 0 and r['written'] == [416]*5 for r in runs)
        assert all(r['dead'] > 0 for r in runs[:2])
        assert runs[-1]['play'] == 120
        result[name] = dict(before=a, after=b, script=repeat['script'],
                            cards=[r['card'] for r in runs])
    print(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    check()
