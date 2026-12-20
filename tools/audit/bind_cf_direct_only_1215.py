"""Verify the CF-only child and install using the standard Downloads checks."""
import json
import sys
from pathlib import Path
import check_cf_direct_only_1215 as Check
import install_verified_nightly_v1 as D
import study_lives_phase_cost_1215 as Replay

R = Check.R
OUT = D.ROOT/'build/global-lag-1214'
PROOF = 'cf-direct-qualification-1215.json'


def qualify():
    raw = D.T.B.ROM.read_bytes()
    image = R.compose(raw)
    digest = D.H(image)
    at = R.Runs.Base.AT
    assert R.inverse(image) == raw and raw[:at] == image[:at] and raw[at+480:] == image[at+480:]
    ledger = json.loads((OUT/'dispatch.json').read_bytes())
    checks = ledger['cf_direct_checks'][digest]
    names = ('BURNS','SMITH','IRON','BEANS')
    assert set(checks) == {'runs','forms','faults',*('isr-'+n for n in (*names,'literal','history'))}
    for name, row in checks.items():
        assert row['passed'] and row['parent'] == D.H(raw)
        assert row['source'] == D.H(Path(R.Runs.__file__).read_bytes())
        if name.startswith('isr-'):
            assert row['busy_NMIs'] == row['masked_IRQ_checks'] == 3*row['reached_cuts'] > 0
            assert row['minimum_SP'] >= 142
    assert checks['runs']['cases'] == 5120 and checks['runs']['faults'] == 3072
    assert len(checks['faults']['rows']) == 5
    assert all(f['actual_admission_rejected_then_complete_retry_exact'] for f in checks['faults']['rows'])
    assert [f['form'] for f in checks['forms']['rows']] == list(range(4))
    assert all(f['cold_saved'] == f['reload_saved'] == 343900 for f in checks['forms']['rows'])
    controls = {}
    for name in names:
        pair = {}
        for label, key in (('parent',R.BASE),('candidate',digest)):
            entry = ledger['lives_native_foot'][key][name]
            r = entry['receipt']
            q = r['qm']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['native_execution']['ROM_SHA256'] == key
            assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
            assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3] == 199
            pair[label] = dict(confirm_to_lives_frames=q['confirm_to_lives_frames'],
                lives_to_stage_frames=q['lives_to_stage_frames'], stage_Main_costs=q['stage_Main_costs'],
                before_free=q['controller_frame_phases']['before_lives']['input_free_frames'],
                screenshots=[i['SHA256'] for i in entry['images']], native_execution=r['native_execution'],
                canonical_menu_lives_HUD_and_bottom199_passed=True)
        a,b = pair['parent'],pair['candidate']
        assert a['screenshots'] == b['screenshots'] and len(b['screenshots']) == 2
        assert a['lives_to_stage_frames'] == b['lives_to_stage_frames']
        assert (a['confirm_to_lives_frames'],b['confirm_to_lives_frames']) == (181,169)
        assert (a['before_free'],b['before_free']) == (165,153)
        replay = ledger['lives_init_repeat'][digest][name]
        runs = replay['maps']
        assert [m['lives'] for m in runs] == [2,1,0]
        assert all(m['dead'] > 0 for m in runs[:2])
        assert runs[-1]['play'] == 120 and runs[-1]['buttons'] == 193
        assert runs[-1]['terminal'][:5] == [1,3,12,8,0]
        pair['repeat'] = dict(script=replay['script'], cards=[m['card'] for m in runs])
        controls[name] = pair
    files = [Path(__file__), *(Path(m.__file__) for m in
        (D,D.Lives,Check,Check.Q,Check.Q.ISR,Check.Q.Faults,Check.Q.Faults.Q,R,R.Runs,R.Runs.Base,Replay))]
    proof = dict(qualified=True,installed=False,parent_SHA256=R.BASE,image_SHA256=digest,
        sources=[dict(path=p.resolve().relative_to(D.ROOT).as_posix(),SHA256=D.H(p.read_bytes())) for p in files],
        private_native_controls=controls,tests=checks,
        scope='Existing CF decoder prefix only. Twelve fewer missed frames before card. Cold delay remains.')
    (OUT/PROOF).write_text(json.dumps(proof,indent=2)+'\n')
    print('Qualified',digest)


if __name__ == '__main__':
    if sys.argv[1:] == ['--install']:
        D.install(D.ROOT/'docs/qa'/PROOF,R,OUT,'cf-direct-delivery-1215.json')
    else:
        qualify()
