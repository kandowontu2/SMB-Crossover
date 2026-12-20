"""Require paired menu, lives, repeat, ISR and recovery evidence before install."""
import json
import sys
from pathlib import Path
import install_verified_nightly_v1 as d
import check_jay_raw_pages_1215 as check
import check_jay_raw_retry_1215 as retry
import check_jay_raw_repeat_1215 as repeat

out=d.ROOT/'build/global-lag-1214'
proof='jay-raw-qualification-1215.json'
build=check.build


def qualify():
    raw=d.T.B.ROM.read_bytes()
    image=build.compose(raw)
    assert build.inverse(image)==raw
    key=d.H(image)
    assert key=='5a5bc5615a8492be7b4dcb1c42ca6eb755abc094fc8118ae9a551594c86e5561'
    data=json.loads((out/'dispatch.json').read_bytes())
    cold=data['jay_raw_pages_1215']
    faults=data['jay_raw_retry_1215']
    for test,row in ((check,cold),(retry,faults)):
        assert row['image']==key and row['source']==d.H(Path(build.__file__).read_bytes())
        assert row['test']==d.H(Path(test.__file__).read_bytes())
    assert cold['parent']==d.H(raw) and faults['retries']==4
    controls={}
    for name in ('JAY MCCRAY','STEVE HERMANN'):
        case,=[c for c in cold['cases'] if c['actor']==name]
        assert case['saved']==313511 and case['cuts']==100 and case['transfers']==10110
        assert {(p,a) for n,p,a,_ in faults['cases'] if n==name}=={
            (p,a) for p in (0,255) for a in (0xc400,0xc4ff,0xc500,0xd7ff,0xd3be)}
        pair={}
        for label,sha in [('parent',d.H(raw)),('candidate',key)]:
            item=data['lives_native_foot'][sha][name]
            r=item['receipt']
            q=r['qm']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['native_execution']['ROM_SHA256']==sha
            assert q['name_matches_canonical_menu'] and q['stage_display_contract']['passed']
            assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3]==199
            pair[label]=dict(confirm_to_lives_frames=q['confirm_to_lives_frames'],
                lives_to_stage_frames=q['lives_to_stage_frames'],stage_Main_costs=q['stage_Main_costs'],
                before_free=q['controller_frame_phases']['before_lives']['input_free_frames'],
                screenshots=[i['SHA256'] for i in item['images']],native_execution=r['native_execution'],
                canonical_menu_lives_HUD_and_bottom199_passed=True)
        a,b=pair['parent'],pair['candidate']
        assert a['screenshots']==b['screenshots'] and len(a['screenshots'])==2
        assert a['lives_to_stage_frames']==b['lives_to_stage_frames']
        for field in ('before_free','confirm_to_lives_frames'):
            assert a[field]-b[field]==11
        run=data['lives_init_repeat'][key][name]
        maps=run['maps']
        assert [m['lives'] for m in maps]==[2,1,0]
        assert all(m['early']==0 and m['written']==[416]*5 for m in maps)
        assert all(m['dead']>0 for m in maps[:2]) and maps[-1]['play']==120
        pair['repeat']=dict(script=run['script'],cards=[m['card'] for m in maps])
        controls[name]=pair
    files=[Path(__file__),d.ROOT/'tools/playthroughs/jay_scroll_stdout_1111.lua',
           *(Path(m.__file__) for m in (d,d.Lives,build,build.P,build.tail,check,check.test,check.Q,retry,repeat))]
    record=dict(qualified=True,installed=False,parent_SHA256=d.H(raw),image_SHA256=key,
        sources=[dict(path=p.resolve().relative_to(d.ROOT).as_posix(),SHA256=d.H(p.read_bytes())) for p in files],
        private_native_controls=controls,cold=cold,faults=faults,
        scope='Indexed raw copy and verify only. Both cold delays remain substantial.')
    (out/proof).write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        d.install(d.ROOT/'docs/qa'/proof,build,out,'jay-raw-delivery-1215.json')
    else:
        qualify()
