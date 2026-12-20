"""Bind the countdown trial to the exact tested nightly and recovery tests."""
import json,sys
from pathlib import Path
import install_verified_nightly_v1 as d
import check_jay_countdown_faults_1215 as faults
import check_jay_raw_repeat_1215 as repeat

gate=faults.gate
build=gate.build
out=gate.out.parent
proof='jay-countdown-qualification-1215.json'

def qualify():
    raw=d.T.B.ROM.read_bytes()
    image=build.compose(raw)
    key=d.H(image)
    assert key=='dadb04cf7958196ea2eed50f708340f2ae59c90a8bf8ef3b751957ad5c8b80bb'
    assert build.inverse(image)==raw
    data=json.loads(gate.out.read_bytes())
    rec=data['jay_countdown_1215']
    assert rec['parent']==d.H(raw) and rec['image']==key
    for mod,field in ((gate,'test'),(build,'source'),(faults,'fault_test')):
        assert d.H(Path(mod.__file__).read_bytes())==rec[field]
    assert len(rec['faults'])==16 and rec['retries']==4
    controls={}
    for name in ('JAY MCCRAY','STEVE HERMANN'):
        row=rec['results'][name]
        assert row['saved']==386648 and row['cuts']==82 and row['counts']==[10855]*2
        r=data['lives_native_foot'][key][name]['receipt']
        q=r['qm']
        assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3]==199
        assert q['confirm_to_lives_frames']==row['timings'][1]['delay']
        controls[name]=dict(candidate=dict(confirm_to_lives_frames=q['confirm_to_lives_frames'],
            lives_to_stage_frames=q['lives_to_stage_frames'],stage_Main_costs=q['stage_Main_costs'],
            native_execution=r['native_execution'],canonical_menu_lives_HUD_and_bottom199_passed=True))
    files=[Path(__file__),d.ROOT/'tools/playthroughs/jay_scroll_stdout_1111.lua',
           *(Path(m.__file__) for m in (d,d.Lives,build,build.pages,gate,gate.test,faults,faults.f,repeat))]
    record=dict(qualified=True,installed=False,parent_SHA256=d.H(raw),image_SHA256=key,
        sources=[dict(path=p.resolve().relative_to(d.ROOT).as_posix(),SHA256=d.H(p.read_bytes())) for p in files],
        private_native_controls=controls,checks=rec)
    (out/proof).write_text(json.dumps(record,indent=2)+'\n')

if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        d.install(d.ROOT/'docs/qa'/proof,build,out,'jay-countdown-delivery-1215.json')
    else:
        qualify()
