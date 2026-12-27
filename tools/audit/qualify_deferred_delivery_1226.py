"""Bind the final composition to completed source and native evidence.

This writes one compact qualification manifest. It does not install a ROM.
Older component proofs are reused only through their exact matching bytes.
"""
from pathlib import Path
import json
import compose_deferred_music_1226 as C

EXPECTED='0293b56c55700e0ae3627921847c9475acbc3deae64cdbdc04ea0e28336dbb39'
QA=Path(__file__).resolve().parents[2]/'docs/qa'


def qualify():
    parent=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert C.H(parent)==C.PARENT
    image,meta,records=C.build(parent)
    assert C.H(image)==EXPECTED and C.inverse(image,records)==parent
    evidence={}
    def read(name):
        data=(QA/name).read_bytes()
        evidence[name]=C.H(data)
        return json.loads(data)
    def final(name,key='candidate_SHA256'):
        value=read(name)
        assert value['passed'] and value[key]==EXPECTED,name
        return value
    def sources(values):
        for name,digest in values.items():
            assert C.H(Path('tools/audit',name).read_bytes())==digest,name
    def matching(rows):
        for row in rows:
            at=row['offset'];size=row.get('size',row.get('bytes'))
            assert C.H(parent[at:at+size])==row['before_SHA256']
            assert C.H(image[at:at+size])==row['after_SHA256']

    core=read('deferred-music-core-source-1226.json')
    assert core['reset_subcomponent_passed'] and core['exact_rebased_inverse']
    assert core['private_rebased_candidate_SHA256']==meta['core_candidate_SHA256']
    assert core['source_SHA256']==meta['source_files']['component_deferred_music_boot_1226.py']
    matching(core['scoped_records'])
    guard=read('deferred-bgm-guard-final-1226.json')
    assert guard['passed'] and guard['local_parent_SHA256']==C.PARENT
    assert guard['sources']['component_deferred_bgm_guard_1226.py']==meta['source_files']['component_deferred_bgm_guard_1226.py']
    matching(guard['preimages'])
    funding=read('deferred-audio-return-funding-1226.json')
    assert funding['passed'] and funding['parent_SHA256']==C.PARENT
    matching(funding['records'])
    assert funding['sources']['component_lag_menu_irq_1226.py']==meta['source_files']['component_lag_menu_irq_1226.py']
    for bank in C.LagNmi.BANKS:
        start=C.LagNmi.off(bank,0xf05d)
        assert image[start:start+0x92]==parent[start:start+0x92]

    consumers=final('deferred-music-consumers-final-1226.json')
    cv3=final('deferred-cv3-sfx-source-1226.json')
    sources(consumers['source_files_SHA256']);sources(cv3['source_files_SHA256'])
    assert consumers['consumers']['actions_total']==158
    assert len(consumers['faults'])==9 and all(r['passed'] for r in consumers['faults'])
    public=final('deferred-public-interrupts-1226.json','tested_candidate_SHA256')
    sources(public['sources'])
    assert public['private_owner_direct_calls']==0 and public['actual_UI_LoadPHP_captures']==9
    assert len(public['public_Load_cases'])==20 and public['minimum_SP']>=0x99
    lag=final('deferred-lag-menu-irq-source-1226.json')
    assert lag['IRQ8000_literal'] and lag['exact_inverse']
    assert lag['component_source_SHA256']==meta['source_files']['component_lag_menu_irq_1226.py']
    assert lag['source_SHA256']==C.H(Path('tools/audit/qualify_lag_menu_irq_1226.py').read_bytes())
    for name,digest in lag['static_lifetimes']['authored_producer_sources'].items():
        assert C.H(Path('src',name).read_bytes())==digest,name

    generic=final('deferred-all-generic-final-native-1226.json')
    owners=final('deferred-owner-final-native-1226.json')
    sfx=final('deferred-cv3-SFX-final-native-1226.json')
    for report in (generic,owners,sfx):
        q=report['receipt']['deferred_music']
        assert q['blank_frames']==q['visible_writes']==0
        assert q['NMI_entries']==q['NMI_returns']
        assert q['boot_D900_entries']==0 and q['title_ready_frame']==39
        assert q['audio_frames']['max_tick_depth']==1
    assert len(generic['receipt']['deferred_music']['loads'])==15
    assert len(owners['receipt']['deferred_music']['loads'])==9
    games=final('deferred-final-game-native-1226.json')
    assert len(games['rows'])==6 and all(row['passed'] for row in games['rows'].values())
    jukebox=final('deferred-jukebox-final-native-1226.json')
    assert len(jukebox['receipt']['jukebox']['events'])==3
    pixels=read('deferred-menu-IRQ-game-pixels-1226.json')
    isolated,_=C.LagNmi.candidate(parent)
    assert pixels['passed'] and pixels['candidate_SHA256']==C.H(isolated)
    assert len(pixels['rows'])==5
    for filename in ('deferred-menu-IRQ-game-pixels-1226-baseline.json',
                     'deferred-menu-IRQ-game-pixels-1226-trial.json'):
        assert read(filename)['passed']

    report=dict(passed=True,parent_SHA256=C.PARENT,candidate_SHA256=EXPECTED,
        source_files=meta['source_files'],evidence=evidence,
        gates={key:True for key in ('first_consumers','public_interrupts','generic_music_native',
            'owner_music_native','game_entry_native','jukebox_native','menu_IRQ_native')},
        reused_proofs=dict(core=meta['core_candidate_SHA256'],
            guard=guard['combined_candidate_SHA256'],funding=funding['candidate_SHA256'],
            exact_component_records_and_current_sources_checked=True),
        boot=dict(title_frames=39,first_visible_frame=39,prior_title_frames=426,
            eager_owner_producer_entries=0,separate_loading_splash=False),
        first_use='Music loads on demand. Measured cold Sunny298, Zelda128 and Celeste90 request frames; cached and other driver costs vary.',
        scope='Final source/consumer/readback-fault/real-frame IRQ-NMI proofs; all15 generic music families;9 owner/cache controls;4 CV3SFX controls;6 actual menu/lives/stage entries;3 jukebox transitions. Isolated gate preserves5 paired menu/lives/full initial-stage pictures after36 Main updates. No new full-level, all-SFX, physical-console audio or simultaneous2P claim.',
        qualified_for_delivery=True,installed=False,
        qualification_writer_SHA256=C.H(Path(__file__).read_bytes()))
    (QA/'deferred-music-final-qualification-1226.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print('DEFERRED_QUALIFIED',EXPECTED,len(evidence),'evidence files',flush=True)
    return report


if __name__=='__main__':
    qualify()
