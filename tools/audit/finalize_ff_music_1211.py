"""Grant only the reviewed FF addon and its exact native verification scope."""
import argparse
import json
from pathlib import Path

import compose_ff_joint_host_addon_v2_1211 as C
import run_ff_music_native_v2_1211 as N

ROOT=C.ROOT
OUT=ROOT/'build/ff-music-qualified-1211/receipt.json'
PARENT_PROOF='83edc73c6265f92f3714695598d9b34b985980490edca2780f2b99c5fd12b8f6'
FILES=('ff-music-host-source-1211','ff-music-independent-review-1211',
       'ff-music-openings-native-1211','ff-music-menu-native-1211','ff-music-controls-native-1211')


def qualify(source_sha,review_sha):
    proofs={};bindings={}
    parent=ROOT/'docs/qa/kirby-smb3-qualified-1211.json'
    assert C.H(parent.read_bytes())==PARENT_PROOF
    prior=json.loads(parent.read_bytes());assert prior['passed']and prior['candidate_SHA256']==C.PARENT
    for name,pin in(('kirby-smb3-qualified-1211',PARENT_PROOF),*zip(FILES,(source_sha,review_sha,None,None,None))):
        path=ROOT/('docs/qa/'+name+'.json');data=path.read_bytes()
        if pin:assert C.H(data)==pin,(name,'Frozen receipt')
        q=json.loads(data);assert q['passed'],name
        proofs[name]=q;bindings[str(path)]=C.H(data)
        for n,h in q.get('bindings',{}).items():
            p=Path(n);p=p if p.is_absolute()else ROOT/p
            assert C.H(p.read_bytes())==h,('Changed evidence input',name,n)
            bindings[str(p.resolve())]=h
    raw=C.parent();assert C.H(raw)==C.PARENT
    image=C.compose(raw);pin=C.H(image);assert C.inverse(image)==raw
    for name in FILES:assert proofs[name]['candidate_SHA256']==pin,(name,'Image mismatch')
    source=proofs[FILES[0]];review=proofs[FILES[1]]
    assert source['bindings_unchanged_at_end']and source['source_host_prefix_qualified']
    assert all(source['stages'][n]['passed']for n in('lifecycle','foreign','music_test_source_UI','fresh_installed_addon_inverse'))
    assert len(source['stages']['openings'])==4
    assert review.get('source_review_complete',False)and review.get('source_unchanged',False),'Complete independent IRQ review required'
    assert {'fixed_IRQ','IRQ_normal','IRQ_paused'}<=set(review['stages'])
    assert all(r['passed']for r in review['stages'].values())
    native,menu,controls=[proofs[n]for n in FILES[2:]]
    for q in(native,menu):
        assert q['mode']=='candidate'and q['versioned_adapter_SHA256']==C.H(Path(N.__file__).read_bytes())
        assert q['composer_SHA256']==C.H(Path(C.__file__).read_bytes())
    assert [r['name']for r in native['cases']]==list(N.N.NAMES)
    for row in native['cases']:
        assert row['original_source']['passed']and row['original_source']['all100_original_source_bytes']
        assert row['result']['passed']and row['result']['receipt']['script_RAM_writes']==0
    assert len(menu['cases'])==1 and menu['cases'][0]['result']['receipt']['characters']==41
    assert menu['cases'][0]['original_source']['passed']
    assert {r['name']for r in controls['cases']}=={'KIRBY','MINI MARIO','CHIP','SMB3 MARIO','ROGUE DAWN','BASS'}
    assert all(r['passed']and r['lag'][0]==r['lag'][1]and r['exact_APU_prefix_frames']>=64 for r in controls['cases'])
    for module in(C,N,N.N,N.Controls):bindings[str(Path(module.__file__).resolve())]=C.H(Path(module.__file__).read_bytes())
    for p in(Path(__file__),ROOT/'tools/audit/install_ff_music_1211.py'):
        bindings[str(p.resolve())]=C.H(p.read_bytes())
    return dict(passed=True,source_qualified=True,qualification_complete=True,parent_SHA256=C.PARENT,candidate_SHA256=pin,
        bindings=bindings,evidence={name:dict(path='docs/qa/'+name+'.json',SHA256=bindings[str(ROOT/('docs/qa/'+name+'.json'))])for name in FILES},
        physical_grant=dict(core_bank=47,score_bank=48,source_RAM=[0x7400,0x7465],new_RAM=0,
            scope='Only exact authenticated free-pool FF spans, versioned A/E/gate and41-row existing UI-owned blocks in the reviewed journal.',
            mapper_header_CHR_and_RAM_sizes_unchanged=True),
        measured_lag_per64Main={r['name']:r['result']['receipt']['native_lag_NMI']for r in native['cases']},
        scope='Original FF1 executable music for four classes,12 role mapping, shared SFX/lifecycle, exact original-state/intents native openings,41-row static MusicTest andsix unchanged-lag foreign-world controls. Not complete1-1/all-powerup or lag-free.',
        remaining=['Direct Downloads replacement and exact actual-context replay hashes.'],ROM_files=0,Mesen_rerun=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source-sha',required=True);ap.add_argument('--review-sha',required=True);a=ap.parse_args()
    q=qualify(a.source_sha,a.review_sha);OUT.parent.mkdir(parents=True,exist_ok=True);assert not OUT.exists()
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('FF_QUALIFIED '+json.dumps(dict(passed=True,SHA256=C.H(OUT.read_bytes()),bindings=len(q['bindings']))),flush=True)
