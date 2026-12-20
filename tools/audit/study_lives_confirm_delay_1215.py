"""Test whether idle time before Start changes the captured lives palette."""
import sys
import capture_lives_native_1214 as capture
import study_lives_phase_cost_1215 as phase


def run(names):
    t = capture.T
    raw = t.B.ROM.read_bytes()
    rows = t.Q.R.PREV.roster(raw)
    script = t.B.SHARED / 'controller.lua'
    target = t.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    try:
        for image in (raw, phase.compose(raw)):
            target.write_bytes(image)
            for name in names:
                lua = capture.controller(image, rows[name], transition=True, settled=True, foot=True)
                mark = ' qm.confirm_frame=frame;'
                assert lua.count(mark) == 1
                for delay in (0, 1):
                    script.write_text(lua.replace(mark, ' coroutine.yield()\n' * delay + mark), encoding='utf8')
                    result = t.B.Native.run(script, target, t.B.SHARED/'capture', t.H(image), 180)
                    assert result['passed'] and len(result['images']) == 2
                    q = result['receipt']['qm']
                    print(t.H(image)[:8], name, delay, q['confirm_frame'], q['lives']['frame'],
                          q['lives']['palette'][17:20], result['images'][1]['SHA256'][:8], flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__ == '__main__':
    run(sys.argv[1:])
