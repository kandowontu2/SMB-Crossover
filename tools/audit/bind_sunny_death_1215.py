"""Bind only Sunny's death dispatch to the verified Downloads parent."""
import json
from pathlib import Path
import sys
import check_lives_death_1215 as IRQ
import compose_sunny_death_1215 as R
import install_verified_nightly_v1 as D
import study_lives_phase_cost_1215 as Replay

OUT = D.ROOT/'build/global-lag-1214'
PROOF = 'sunny-death-qualification-1215.json'


def qualify():
    raw = D.T.B.ROM.read_bytes()
    image = R.compose(raw)
    digest = D.H(image)
    assert R.inverse(image) == raw
    data = json.loads((OUT/'dispatch.json').read_bytes())
    deaths, controls = {}, {}
    for name in ('SUNNY','MINI MARIO','BURNS','MEGA MAN','MARIO','SAMUS ARAN'):
        record = data['lives_init_repeat'][digest][name]
        maps = record['maps']
        assert [m['lives'] for m in maps] == [2,1,0]
        assert maps[0]['card'] < maps[1]['card'] < maps[2]['card']
        assert maps[0]['dead'] == maps[1]['dead'] > 0
        if name == 'SUNNY':
            assert maps[0]['dead'] == 168
        assert maps[2]['buttons'] == 193 and maps[2]['play'] == 120
        assert maps[2]['terminal'][:5] == [1,3,12,8,0]
        deaths[name] = dict(cards=[m['card'] for m in maps], death_frames=maps[0]['dead'], script=record['script'])
    for name in ('SUNNY','MINI MARIO','BURNS','MEGA MAN'):
        pair = {}
        for key, sha in (('parent',R.BASE),('candidate',digest)):
            entry = data['lives_native_foot'][sha][name]
            r = entry['receipt']
            q = r['qm']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['native_execution']['ROM_SHA256'] == sha
            assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
            assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3] == 199
            pair[key] = dict(confirm_to_lives_frames=q['confirm_to_lives_frames'],
                lives_to_stage_frames=q['lives_to_stage_frames'], stage_Main_costs=q['stage_Main_costs'],
                screenshots=[i['SHA256'] for i in entry['images']], native_execution=r['native_execution'],
                canonical_menu_lives_HUD_and_bottom199_passed=True)
        for field in ('screenshots','confirm_to_lives_frames','lives_to_stage_frames'):
            assert pair['parent'][field] == pair['candidate'][field], (name,field)
        controls[name] = pair
    irq = IRQ.run(R, sunny=True)
    assert irq['image'] == digest and irq['cuts']['NMI'] == irq['cuts']['IRQ'] > 0
    files = [Path(__file__), *(Path(m.__file__) for m in (R,R.trial,R.trial.Map,IRQ,Replay,D,D.Lives))]
    proof = dict(qualified=True,installed=False,parent_SHA256=R.BASE,image_SHA256=digest,
        sources=[dict(path=p.resolve().relative_to(D.ROOT).as_posix(),SHA256=D.H(p.read_bytes())) for p in files],
        private_native_controls=controls,deaths=deaths,interrupts=irq,
        scope='PRG1 A49B..<A4FE Sunny timed death only. No experimental loader changes.')
    (OUT/PROOF).write_text(json.dumps(proof,indent=2)+'\n')
    print(irq)


if __name__ == '__main__':
    if sys.argv[1:] == ['--install']:
        D.install(D.ROOT/'docs/qa'/PROOF,R,OUT,'sunny-death-delivery-1215.json')
    else:
        qualify()
