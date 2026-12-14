"""Install the qualified four-layer candidate and verify its Downloads context."""
import json
from pathlib import Path
import trace_gb_audio_1214 as T
import compose_shared_lag_bundle_1214 as Bundle
import diagnose_cf_chr_1214 as Graphics
import nightly_patch_guard_v1 as Guard


def main():
    path = Path('build/global-lag-1214/dispatch.json')
    q = json.loads(path.read_bytes())
    proof = json.loads(Path('build/ff-main-hot-lag-1214/receipt.json').read_bytes())
    keys = ('CF_packed_tail_recipe', 'CF_packed_tail_trial', 'CF_packed_tail_qualification')
    assert all(proof[k]['passed'] for k in keys)
    Path('docs/qa/cf-packed-tail-lag-1214.json').write_text(json.dumps({k: proof[k] for k in keys}))
    raw = T.B.ROM.read_bytes()
    image = Bundle.transform(raw)
    assert T.H(image) == '623ed09e9165eabd4cb71bcd8fd9001b5241b97104dbde615c6cf80e5f8a07fa'
    assert Bundle.transform(image, reverse=True) == raw
    qualified = q['component_native']['compose_shared_lag_bundle_1214']
    assert qualified['image'] == T.H(image) and len(qualified['rows']) == 9
    differences = []
    for name, modes in qualified['rows'].items():
        for mode in ('opening', 'ability', 'populated'):
            pair = modes[mode]
            assert all(pair[tag]['passed'] for tag in ('baseline', 'candidate'))
            for phase_a, phase_b in zip(pair['baseline']['phases'], pair['candidate']['phases']):
                for edge in ('before', 'after'):
                    a = {k:v for k,v in phase_a[edge].items() if k not in ('frame', 'skipped')}
                    b = {k:v for k,v in phase_b[edge].items() if k not in ('frame', 'skipped')}
                    if a != b:
                        differences.append((name, mode, edge, a, b))
    assert not differences, differences
    rows = T.Q.R.PREV.roster(raw)
    script, target = T.B.SHARED/'controller.lua', T.B.SHARED/'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    delivery = dict(passed=False, parent=T.H(raw), image=T.H(image), roundtrip=True,
                    logical_endpoints_equal=True, before_guard=Guard.check(T.B.ROM), graphics={}, installed={})
    q['lag_bundle_delivery'] = delivery
    def save():
        path.write_text(json.dumps(q))
    save()
    installed = False
    try:
        target.write_bytes(image)
        for name, tick in [('BURNS',58), ('SMITH',58), ('IRON',58), ('BEANS',58), ('BURNS',16)]:
            key = name + str(tick)
            scene = Graphics.controller(image, rows[name], tick)
            def capture(rom):
                script.write_text(scene, encoding='utf8')
                response = T.B.Native.run(script, rom, T.B.SHARED/'capture', T.H(image),180)
                assert response['passed'] and len(response['images']) == 1
                receipt = response['receipt']; receipt.pop('audio', None)
                return dict(receipt=receipt, images=response['images'])
            delivery['graphics'][key] = {'private':capture(target)}
            save()
        T.B.ROM.write_bytes(image)
        installed = True
        assert T.B.ROM.read_bytes() == target.read_bytes() == image
        delivery['after_guard'] = Guard.check(T.B.ROM)
        for name in qualified['rows']:
            with T.patch.object(T.Q, 'WATCH', 'qm={}\n'):
                scene = T.Q.controller(image, rows[name], 0x25)
            scene = scene.replace('right=pad&1~=0','a=ticks>=48 and ticks<52,b=ticks>=8 and ticks<40,right=pad&1~=0')
            script.write_text(scene, encoding='utf8')
            response = T.B.Native.run(script,T.B.ROM,T.B.SHARED/'capture',T.H(image),320,long_no_capture=True)
            observed = response['receipt']; observed.pop('audio',None)
            assert response['passed'] and not response['images']
            assert observed == qualified['rows'][name]['ability']['candidate'], name
            delivery['installed'][name] = observed
            save()
            print('DOWNLOADS',name,'passed',flush=True)
        for name,tick in [('BURNS',58),('SMITH',58),('IRON',58),('BEANS',58),('BURNS',16)]:
            key=name+str(tick)
            scene=Graphics.controller(image,rows[name],tick)
            observed=capture(T.B.ROM)
            assert observed == delivery['graphics'][key]['private'],key
            delivery['graphics'][key]['Downloads_exact_match']=True
            save()
            print('DOWNLOADS_GRAPHICS',key,'exact',flush=True)
        delivery['passed']=True
        q['latest_delivered_image']=T.H(image)
        save()
    finally:
        if not delivery['passed'] and installed:
            T.B.ROM.write_bytes(raw)
        script.write_bytes(idle)
        target.write_bytes(image if delivery['passed'] else raw)
    print('DELIVERED',delivery['image'],flush=True)


if __name__ == '__main__':
    main()
