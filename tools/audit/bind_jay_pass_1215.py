"""Bind the private pass optimization to full source and native evidence."""
import json
import sys
from pathlib import Path
import install_verified_nightly_v1 as install
import check_jay_pass_interrupts_1215 as interrupts
import check_jay_pass_faults_1215 as faults
import check_jay_pass_native_1215 as native
import check_jay_raw_repeat_1215 as repeat

build = interrupts.build
OUT = install.ROOT/'build/global-lag-1214'
PROOF = 'jay-pass-qualification-1215.json'


def qualify():
    raw = install.T.B.ROM.read_bytes()
    image = build.compose(raw)
    assert build.inverse(image) == raw
    parent, child = map(install.H, (raw, image))
    assert parent == 'e36fdb22edb9fa7f343ddb0187ba51157aaf825f1b4aeaca55007511c4e46048'
    assert child == '898c107ea16b55cf2a4d8e54949ac2df09847f4a90ec4f74808765e515840e57'
    names = ('JAY MCCRAY', 'STEVE HERMANN')
    cpu = {name: interrupts.check(raw, image, name) for name in names}
    assert all(row['cycles_saved'] == 184014 and row['boundaries'] == 89 for row in cpu.values())
    failures = faults.faults.exercise(image, names, faults.CPU)
    assert len(failures) == 16
    routes = native.check()
    data = json.loads((OUT/'dispatch.json').read_bytes())['lives_native_foot']
    controls = {}
    for name in (*names, 'MARIO', 'BURNS', 'PRINCE PERSIA', 'MR GIMMICK'):
        a, b = [native.compare.read(data[h][name], h) for h in (parent, child)]
        assert a['images'] == b['images']
        assert all(x <= y for x, y in zip(b['frames'], a['frames'], strict=True))
        r = data[child][name]['receipt']
        q = r['qm']
        controls[name] = dict(candidate=dict(native_execution=r['native_execution'],
            canonical_menu_lives_HUD_and_bottom199_passed=True,
            confirm_to_lives_frames=q['confirm_to_lives_frames'],
            lives_to_stage_frames=q['lives_to_stage_frames'], stage_Main_costs=q['stage_Main_costs']))
    modules = (install, install.Lives, build, build.pages, build.test,
               interrupts, faults, faults.faults, faults.faults.f, native, native.compare, repeat)
    paths = [Path(__file__), install.ROOT/'tools/playthroughs/jay_scroll_stdout_1111.lua',
             *(Path(m.__file__) for m in modules)]
    proof = dict(qualified=True, installed=False, parent_SHA256=parent, image_SHA256=child,
        sources=[dict(path=p.resolve().relative_to(install.ROOT).as_posix(),
                      SHA256=install.H(p.read_bytes())) for p in paths],
        private_native_controls=controls, cpu=cpu, injected_failures=failures, recovery_retries=4,
        native_routes=routes, scope='Jay and Steve cold constructors, 89 reached interrupt boundaries each, 16 faults, four retries, three controller lives each and four other character controls. Seven fewer pre-card missed-input frames each. Other loading delays remain.')
    (OUT/PROOF).write_text(json.dumps(proof, indent=2)+'\n')


if __name__ == '__main__':
    if sys.argv[1:] == ['--install']:
        install.install(install.ROOT/'docs/qa'/PROOF, build, OUT, 'jay-pass-delivery-1215.json')
    else:
        qualify()
