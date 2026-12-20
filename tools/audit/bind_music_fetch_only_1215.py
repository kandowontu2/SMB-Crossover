"""Bind standalone reader delivery to paired card, sound menu and CPU evidence."""
from pathlib import Path
import json
import sys
import install_verified_nightly_v1 as d
import check_music_fetch_only_1215 as cpu
import check_music_fetch_native_1215 as native
import check_music_fetch_bgm_1215 as bgm

component=cpu.change
out=d.ROOT/'build/global-lag-1214'
proof='music-fetch-qualification-1215.json'


def qualify():
    raw=d.T.B.ROM.read_bytes()
    image=component.compose(raw)
    assert component.inverse(image)==raw
    keys=[d.H(raw),d.H(image)]
    ledger=json.loads((out/'dispatch.json').read_bytes())
    songs=ledger['fetch_bgm_1215']
    assert [p['rom'] for p in songs]==keys
    tags=set(range(6,16))
    assert {x['tag'] for x in songs[1]['rows']}==tags
    for a,b in zip(*(p['rows'] for p in songs),strict=True):
        assert all(a[k]==b[k] for k in ('hero','tag','calls','writes','hash'))
        assert b['calls'] and b['writes'] and b['duration']<a['duration']
        assert not (a['irqOpen'] or b['irqOpen'])
    controls={}
    for name,row in ledger['lives_native_foot'][keys[1]].items():
        if not row['receipt']['qm']['musicLoads'][0]['calls']:
            continue
        pair={}
        for label,key in zip(('parent','candidate'),keys):
            entry=ledger['lives_native_foot'][key][name]
            r=entry['receipt']
            q=r['qm']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['native_execution']['ROM_SHA256']==key
            assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
            assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3]==199
            load,=q['musicLoads']
            assert load['control']<128 and load['mask']==load['irqOpen']==0
            pair[label]=dict(confirm_to_lives_frames=q['confirm_to_lives_frames'],
                lives_to_stage_frames=q['lives_to_stage_frames'],stage_Main_costs=q['stage_Main_costs'],
                before_free=q['controller_frame_phases']['before_lives']['input_free_frames'],
                screenshots=[i['SHA256'] for i in entry['images']],native_execution=r['native_execution'],
                canonical_menu_lives_HUD_and_bottom199_passed=True,load=load)
        a,b=pair['parent'],pair['candidate']
        assert a['screenshots']==b['screenshots'] and len(a['screenshots'])==2
        assert a['lives_to_stage_frames']==b['lives_to_stage_frames']
        assert a['before_free']>b['before_free'] and a['confirm_to_lives_frames']>b['confirm_to_lives_frames']
        assert a['load']['calls']==b['load']['calls'] and a['load']['tag']==b['load']['tag']
        tags.remove(b['load']['tag'])
        controls[name]=pair
    assert not tags
    sources=[Path(__file__),*(Path(m.__file__) for m in (component,component.fetch,cpu,native,bgm,d,d.Lives))]
    record=dict(qualified=True,installed=False,parent_SHA256=keys[0],image_SHA256=keys[1],
        sources=[dict(path=p.resolve().relative_to(d.ROOT).as_posix(),SHA256=d.H(p.read_bytes())) for p in sources],
        private_native_controls=controls,bgm=songs,cpu=cpu.run(),
        scope='Generic fetch only. Ten first cues, 60-frame APU write hashes. Delays remain.')
    (out/proof).write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        d.install(d.ROOT/'docs/qa'/proof,component,out,'music-fetch-delivery-1215.json')
    else:
        qualify()
