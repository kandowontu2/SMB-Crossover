"""Record the exact delivered bundle without preserving another ROM copy."""
import json
from pathlib import Path


def main():
    root = Path('docs/qa')
    q = json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
    delivery = q['lag_bundle_delivery']
    assert delivery['passed']
    extra=q.get('native_layer_delivery',{}).get('compose_sonic_two_query_native_1214')
    boot=q.get('native_layer_delivery',{}).get('compose_fast_music_boot_1214')
    latest=boot if boot and boot['passed'] else extra if extra and extra['passed'] else delivery
    shared = json.loads(Path('build/shared-nightly-download-1212/receipt.json').read_bytes())
    assert shared['passed'] and shared['installed_SHA256'] == latest['image']
    (root/'shared-nightly-current.json').write_text(json.dumps(shared,indent=2)+'\n')
    metal = json.loads(Path('build/metal-warm-header-1214/receipt.json').read_bytes())
    render = json.loads(Path('build/shared-attribute-render-1214/receipt.json').read_bytes())
    m0=render.get('empty_actor_music_M0_1214')
    if m0 and m0.get('passed'):
        (root/'shared-empty-music-m0-1214.json').write_text(json.dumps(m0)+'\n')
    sources = {'Bowser':metal['bowser_warm_header_1214'],
               'Sonic':metal['Sonic_contact_exit_1214'],
               'empty_actor':render['empty_actor_1214']}
    if m0 and m0.get('passed'):
        sources['empty_actor_music_review']=dict(input_SHA256=m0['input_SHA256'],
            receipt='docs/qa/shared-empty-music-m0-1214.json',
            initialized_roster_names=len(m0['rows']),
            scope='7878 actual source NMI executions:101 initialized identities,39 legal cue states,normal and genuine busy contexts. Zero M0 accesses gives trace-induction independence. Native SFX static graphs separately cover current normal/raw9 branches. Imported score prefixes do not claim universal unseen-command coverage.')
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
    if boot and boot['passed']:
        (root/'fast-music-boot-1214.json').write_text(json.dumps(dict(
            parent=boot['parent'],image=boot['image'],
            source={key:value for key,value in metal.items()if key in('Sunny_sentinel_bit_reader_1214','Sunny_inline_bits_1214')},
            native=q['component_native']['compose_fast_music_boot_1214'],
            boot_before=q['native_boot_profile'][boot['parent']],
            boot_after=q['native_boot_Downloads_verified'],
            menu=q['boot_music_menu'],DMA_phase_diagnostic=q['boot_music_menu_DMA_parity'],
            delivery=boot,public_download=shared),indent=2)+'\n')
    p=root/'continuation-current.json'
    continuation=json.loads(p.read_bytes())
    continuation['lag_1214_current'] = dict(image=latest['image'],
        scope='ACTIVE lag goal. Delivered CF packed private tail, Sonic contact return, both Bowser warm-header checks and shared empty-actor shortcut. All nine combined owners pass opening/ability/populated comparisons with equal logical measured endpoints. Downloads ability runs match exact private receipts; all four CF airborne images and Burns projectile match. Stable Drive anonymously matches.',
        source='tools/audit/compose_shared_lag_bundle_1214.py',
        inverse='First compose_sonic_two_query_exit_1214.inverse to623ed09e, then shared bundle reverse Empty, Bowser, Sonic, CF packed tail to exact6e72. CF archive journal is docs/qa/cf-packed-tail-lag-1214.json; no parent ROM backup required.',
        receipt='docs/qa/shared-lag-bundle-1214.json',
        next=['Continue global and individual CPU reduction with music enabled. Most heavy owners still lag.',
              'Mr Gimmick current full/busy NMI cost is high. Source attribution is separate from Main, not hardware frame occupancy.',
              'The second Sonic query layer is delivered; undo it before reversing the four-layer bundle.',
              'All101 opening/shortability and longer approach observations exist; incomplete cases are not level-clear claims. Heavy upgrades and later rooms remain.'],
        Mesen_queue='Idle controller restored; shared target equals Downloads.',
        CF_resources='Compressed code935..949 uses14975/15360 bytes;385 reserved. Body950..957,shot958;cookie07. DK/Mini959..968 unchanged.',
        storage='No new ROM backup, videos or frame sequences. Reused bounded aggregate roots; retained compact inverse archive journal.')
    continuation['current_user_queue_1214'] = dict(
        first='Reduce cold boot/title wait or supply a loading/splash screen. Current native06e99 title visible at393 frames; archive constructor occupiesabout356 frames. User measuredabout368.',
        second='After the boot fix, DETOUR from lag reduction: test and fix lives-left sprite and top name for every character and alternate. Names must be consistent across character select, HUD, lives-left and other game screens.',
        then='Return to the active full-roster lag-reduction goal. Preserve music and gameplay. Three Sol6.1 xhigh helpers; root owns Mesen queue.',
        boot_candidates='Partial lazy loader is SOURCE-ONLY/HOLD until generic decoder readiness and Music/SFX Test full-Sunny/Zelda initialization are preserved. A sentinel bitreader may speed the existing lossless codec without deferral. No boot candidate delivered yet.')
    if boot and boot['passed']:
        continuation['lag_1214_current'].update(
            scope='ACTIVE lag goal temporarily detoured by user to all-character lives-left sprites and consistent names. Boot codec delivered a9d81864, verified393to336frames from Downloads; full eager archive retained.37 Music/SFX choices match static output/APUcounts, raw peak timing differs at most1DMA-phase cycle;18 gameplay comparisons include unchanged Celeste death atMain194.',
            inverse='compose_fast_music_boot_1214.inverse first returns06e99, then Sonic208 inverse623ed, then sharedbundle inverse6e72.',
            receipt='docs/qa/fast-music-boot-1214.json',
            next=['NOW: all101 lives-left sprites and canonical names. Source audit finds5blank portraits and75HUD names differ; source work remains private until nativeverified.',
                  'Then resume lag reduction. Gimmick multiplier candidate is private HOLD pending full ownership/native checks; do not install blindly.'])
        continuation['current_user_queue_1214'].update(
            first='DONE: full archive decoder optimized and delivered a9d81864. Native title393to336frames,57saved; allsource/output-data contracts retained. No splash added.',
            active='Lives-left presentation for all101 identities and alternates, then names consistent across the game.',
            boot_candidates='Delivered sentinel+inline decoder. Lazy loading remains held/not installed. Do not apply partial owner gate.')
    p.write_text(json.dumps(continuation,indent=2)+'\n')
    p=Path('AGENTS.md');text=p.read_bytes()
    text=text.replace(b'14,962 bytes',b'14,975 bytes').replace(b'remaining 398 bytes',b'remaining 385 bytes').replace(b'external CF cookie is version 06',b'external CF cookie is version 07')
    p.write_bytes(text.replace(b'\r\n',b'\n'))
    print('Recorded',latest['image'],flush=True)


if __name__=='__main__':main()
