"""Bind CF decoder flags, reloads, interrupts and controller-only starts."""
import json
import sys
from pathlib import Path
import install_verified_nightly_v1 as install
import check_cf_overflow_1215 as suite
import check_cf_overflow_repeat_1215 as repeat
import check_lives_reset_comparison_1215 as compare
import study_lives_phase_cost_1215 as route
import study_lives_map_init_1215 as maps

trial = suite.trial
OUT = install.ROOT/'build/global-lag-1214'
PROOF = 'cf-overflow-qualification-1215.json'
NAMES = ('BURNS', 'SMITH', 'IRON', 'BEANS')


def qualify():
    raw = install.T.B.ROM.read_bytes()
    image = trial.compose(raw)
    parent, child = map(install.H, (raw, image))
    assert parent == '898c107ea16b55cf2a4d8e54949ac2df09847f4a90ec4f74808765e515840e57'
    assert child == '9412b7048459c4cfaeb09302df98e5158126049bc5c9d8506bf920fb8547e5c4'
    assert trial.inverse(image) == raw
    assert image[:trial.AT] == raw[:trial.AT] and image[trial.AT+480:] == raw[trial.AT+480:]
    data = json.loads((OUT/'dispatch.json').read_bytes())
    checks = data['cf_direct_checks'][child]
    stages = ['forms', 'faults', 'runs', *('isr-'+n for n in (*NAMES, 'history', 'literal'))]
    for stage in stages:
        r = checks[stage]
        assert r['passed'] and r['parent'] == parent
        assert r['source'] == install.H(Path(trial.__file__).read_bytes())
    assert len(checks['forms']['rows']) == 4
    assert all(r['cold_saved'] == r['reload_saved'] == 34524 for r in checks['forms']['rows'])
    assert len(checks['faults']['rows']) == 5
    assert checks['runs']['cases'] == 5120 and checks['runs']['faults'] == 3072
    controls = {}
    pairs = {}
    repeats = {}
    for name in NAMES:
        a, b = [compare.read(data['lives_native_foot'][h][name], h) for h in (parent, child)]
        assert a['images'] == b['images']
        assert a['frames'][0] - b['frames'][0] == 1 and a['frames'][1:] == b['frames'][1:]
        q = data['lives_native_foot'][child][name]['receipt']
        state = q['qm']
        controls[name] = dict(candidate=dict(native_execution=q['native_execution'],
            canonical_menu_lives_HUD_and_bottom199_passed=True,
            confirm_to_lives_frames=state['confirm_to_lives_frames'],
            lives_to_stage_frames=state['lives_to_stage_frames'], stage_Main_costs=state['stage_Main_costs']))
        pairs[name] = dict(before=a, after=b)
        r = data['lives_init_repeat'][child][name]
        assert [m['lives'] for m in r['maps']] == [2, 1, 0]
        assert all(m.get('dead', 0) > 0 for m in r['maps'][:2])
        assert r['maps'][-1]['play'] == 120
        repeats[name] = dict(script=r['script'], cards=[m['card'] for m in r['maps']])
    modules = (install, install.Lives, trial, trial.parent, suite, suite.old, suite.old.check,
               suite.Q, suite.Q.Faults, suite.Q.Faults.Q, suite.Q.ISR, repeat, route, maps, compare)
    paths = [Path(__file__), *(Path(m.__file__) for m in modules)]
    proof = dict(qualified=True, installed=False, parent_SHA256=parent, image_SHA256=child,
        sources=[dict(path=p.resolve().relative_to(install.ROOT).as_posix(),
                      SHA256=install.H(p.read_bytes())) for p in paths],
        private_native_controls=controls, paired_starts=pairs, checks=checks, repeat_lives=repeats,
        scope='Four CF cold loads, public scene constructors, retirement and reload, five failure/retry pairs, 5120 history cases and all reached decoder NMI contexts for four owners and two failure paths. Three controller lives per actor. One fewer pre-card missed-input frame each. Other roster loading delays remain.')
    (OUT/PROOF).write_text(json.dumps(proof, indent=2)+'\n')
    print('Qualified', child, flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--install']:
        install.install(install.ROOT/'docs/qa'/PROOF, trial, OUT, 'cf-overflow-delivery-1215.json')
    else:
        qualify()
