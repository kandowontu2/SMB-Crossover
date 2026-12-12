"""Guard, replace, verify and launch the one local tested MMC5 nightly."""
import json
from pathlib import Path
import sys
import run_pit_native_1212 as Test

C,B,H,PIN=Test.C,Test.B,Test.H,Test.PIN
OUT=C.ROOT/'build/pit-delivery-1212/receipt.json'


def qualify(raw,image):
    assert H(raw)==C.PARENT and H(image)==PIN and C.inverse(image)==raw
    assert len(raw)==len(image)==2097168 and raw[:16]==image[:16]
    proof={}
    for name in ('music-profile','music-core','space','ingress','menu-ingress','openings-base','host-menu','shared','browser','native'):
        path=C.ROOT/f'docs/qa/pit-{name}-1212.json'
        d=json.loads(path.read_bytes())
        assert d['passed'],name
        if name in ('native','host-menu','shared'):
            assert d['parent_SHA256']==C.PARENT and d['candidate_SHA256']==PIN
        if name=='browser':
            assert d['ROM_SHA256']==PIN and len(d['rows'])==42
        if name=='music-core':
            assert len(d['rows'])==7 and sum(t['frames']for t in d['rows'])==30900
        for k,v in d.get('bindings',{}).items():
            if 'pit' in k and '1212' in k:
                p=C.ROOT/k if '/' in k else C.ROOT/('docs/qa'if k.endswith('.json')else 'tools/audit')/k
                assert H(p.read_bytes())==v,k
        proof[name]=H(path.read_bytes())
    assert d['rooms']['passed'] and d['menu']['passed'] and d['openings']['passed']
    assert len(d['rooms']['cases'])==len(d['menu']['rows'])==10
    assert len(d['openings']['cases'])==13 and max(d['lag_delta'].values())<=0
    return d,proof


def main():
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    raw=B.ROM.read_bytes()
    before=B.check(B.ROM)
    idle=script.read_bytes()
    assert not before['matching_patch_files'] and idle.startswith(b'-- Shared Mesen queue idle.')
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    image=C.compose(raw)
    trial,hashes=qualify(raw,image)
    print('QUALIFIED',PIN,flush=True)
    if sys.argv[1:]==['--check']:return
    assert sys.argv[1:]==['--install']
    q=dict(passed=False,installed=False,parent_SHA256=H(raw),candidate_SHA256=PIN,pre_guard=before,
           proof_SHA256=hashes,installer_SHA256=H(Path(__file__).read_bytes()),captures=0,backups=0,releases=0,
           scope='Downloads cold starts and controller Audio Test. Direct room starts, full browser and long music checks are private tests.')
    if OUT.exists():
        prev=json.loads(OUT.read_bytes())
        assert prev['candidate_SHA256']==PIN and not prev['installed']
        q['previous_failure']=dict(receipt_SHA256=H(OUT.read_bytes()),reason=prev['failure'])
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    assert B.check(B.ROM)==before and target.read_bytes()==B.ROM.read_bytes()==raw
    try:
        B.ROM.write_bytes(image)
        target.write_bytes(image)
        q['post_guard']=B.check(B.ROM)
        assert not q['post_guard']['matching_patch_files']and target.read_bytes()==B.ROM.read_bytes()==image
        print('VERIFIED_DOWNLOADS_BYTES',PIN,flush=True)
        q['openings']=Test.Opening.run(image,'downloads',OUT)
        Test.verify_openings(trial['openings'],q['openings'],True)
        q['pit']=Test.playlist(image,True)
        assert q['pit']['rows']==trial['menu']['rows']
        q['FF'],q['menu']=Test.old_playlists(image,OUT)
        q['final_guard']=B.check(B.ROM)
        assert not q['final_guard']['matching_patch_files']
        assert target.read_bytes()==B.ROM.read_bytes()==image and script.read_bytes()==idle
        assert set(B.SHARED.iterdir())=={target,script}
        q.update(passed=True,installed=True,paired_openings=13,FF_selections=28,Parodius_selections=15,Pit_selections=10)
    except BaseException as e:
        q['failure']=repr(e)[:600]
        B.ROM.write_bytes(raw)
        target.write_bytes(raw)
        assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==before
        raise
    finally:
        save()
        print('DELIVERY',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
