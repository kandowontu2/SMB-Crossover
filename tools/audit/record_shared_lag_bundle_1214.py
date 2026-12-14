"""Record the exact delivered bundle without preserving another ROM copy."""
import json
from pathlib import Path


def main():
    root = Path('docs/qa')
    q = json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
    delivery = q['lag_bundle_delivery']
    assert delivery['passed']
    extra=q.get('native_layer_delivery',{}).get('compose_sonic_two_query_native_1214')
    latest=extra if extra and extra['passed'] else delivery
    shared = json.loads(Path('build/shared-nightly-download-1212/receipt.json').read_bytes())
    assert shared['passed'] and shared['installed_SHA256'] == latest['image']
    (root/'shared-nightly-current.json').write_text(json.dumps(shared,indent=2)+'\n')
    metal = json.loads(Path('build/metal-warm-header-1214/receipt.json').read_bytes())
    render = json.loads(Path('build/shared-attribute-render-1214/receipt.json').read_bytes())
    sources = {'Bowser':metal['bowser_warm_header_1214'],
               'Sonic':metal['Sonic_contact_exit_1214'],
               'empty_actor':render['empty_actor_1214']}
    assert all(row['passed'] for row in sources['empty_actor']['stages'].values())
    assert sources['Bowser']['passed'] and sources['Sonic']['proof']['passed']
    latest['public_download'] = shared
    Path('build/global-lag-1214/dispatch.json').write_text(json.dumps(q))
    (root/'global-lag-progress-1214.json').write_text(json.dumps(q))
    (root/'shared-lag-bundle-1214.json').write_text(json.dumps(dict(
        parent=delivery['parent'], image=delivery['image'], sources=sources,
        native=q['component_native']['compose_shared_lag_bundle_1214'],
        delivery=delivery, public_download=shared),indent=2)+'\n')
    if extra:
        (root/'sonic-two-query-lag-1214.json').write_text(json.dumps(dict(
            source=metal['Sonic_two_query_exit_1214'],
            native=q['component_native']['compose_sonic_two_query_native_1214'],
            delivery=extra),indent=2)+'\n')
    p=root/'continuation-current.json'
    continuation=json.loads(p.read_bytes())
    continuation['lag_1214_current'] = dict(image=latest['image'],
        scope='ACTIVE lag goal. Delivered CF packed private tail, Sonic contact return, both Bowser warm-header checks and shared empty-actor shortcut. All nine combined owners pass opening/ability/populated comparisons with equal logical measured endpoints. Downloads ability runs match exact private receipts; all four CF airborne images and Burns projectile match. Stable Drive anonymously matches.',
        source='tools/audit/compose_shared_lag_bundle_1214.py',
        inverse='First compose_sonic_two_query_exit_1214.inverse to623ed09e, then shared bundle reverse Empty, Bowser, Sonic, CF packed tail to exact6e72. CF archive journal is docs/qa/cf-packed-tail-lag-1214.json; no parent ROM backup required.',
        receipt='docs/qa/shared-lag-bundle-1214.json',
        next=['Continue global and individual CPU reduction with music enabled. Most heavy owners still lag.',
              'Mr Gimmick current full/busy NMI cost is high. Source attribution is separate from Main, not hardware frame occupancy.',
              'Sonic further typed contact-return variant is private until qualified.',
              'All101 opening/shortability and longer approach observations exist; incomplete cases are not level-clear claims. Heavy upgrades and later rooms remain.'],
        Mesen_queue='Idle controller restored; shared target equals Downloads.',
        CF_resources='Compressed code935..949 uses14975/15360 bytes;385 reserved. Body950..957,shot958;cookie07. DK/Mini959..968 unchanged.',
        storage='No new ROM backup, videos or frame sequences. Reused bounded aggregate roots; retained compact inverse archive journal.')
    p.write_text(json.dumps(continuation,indent=2)+'\n')
    p=Path('AGENTS.md');text=p.read_bytes()
    text=text.replace(b'14,962 bytes',b'14,975 bytes').replace(b'remaining 398 bytes',b'remaining 385 bytes').replace(b'external CF cookie is version 06',b'external CF cookie is version 07')
    p.write_bytes(text.replace(b'\r\n',b'\n'))
    print('Recorded',latest['image'],flush=True)


if __name__=='__main__':main()
