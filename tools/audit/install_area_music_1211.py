"""Install only the three playlist bytes. Verify every unmodified native route."""
import json
from pathlib import Path
import run_area_music_water_pipe_1211 as Pipe

A,B,C=Pipe.A,Pipe.B,Pipe.C
OUT=C.ROOT/'build/area-music-delivery-1211/receipt.json'
PROOFS={
    'source':'a962f28bfdabefd59af02e9ab05b113c71bb9c191fa5ae17023724eb4bbe125b',
    'native':'bcc961001387ad5222a42f1244782604f61019797c9712fe00e49eab33e09dcc',
    'water-pipe':'d8f463fb3037fd36d63c3360b56012bc4a53a24c58b4dfd06dc22fb33721086c',
}


def proof(key):
    data=(C.ROOT/f'docs/qa/area-music-{key}-1211.json').read_bytes()
    assert C.H(data)==PROOFS[key]
    q=json.loads(data)
    assert q['passed']
    for p,h in q['bindings'].items():
        assert C.H(Path(p).read_bytes())==h,p
    return q


def same(a,b):
    for k in ('script_SHA256','receipt_SHA256','emulator_SHA256','ROM_SHA256'):
        assert a[k]==b[k],k
    assert a['ROM_SHA256']==A.PIN


def main():
    source=proof('source')
    private=proof('native')
    pipe=proof('water-pipe')
    for p in (source,private):
        assert p['parent_SHA256']==C.PARENT and p['candidate_SHA256']==A.PIN
    assert private['mode']==pipe['mode']=='candidate'
    assert source['changed_offsets']==[613884,613977,842467]
    assert set(source['rows'])==set((*C.S2,C.DARKWING))
    assert pipe['result']['ROM_SHA256']==A.PIN
    assert pipe['result']['receipt']['results'][0]['driver']==2
    tests=[case for case in private['cases'] if case['result']['ROM_SHA256']==A.PIN]
    assert len(tests)==10
    assert not private['fixture']['delivered'] and private['fixture']['SHA256']!=A.PIN
    rom=B.ROM
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}
    raw=rom.read_bytes()
    guard=B.check(rom)
    assert not guard['matching_patch_files'] and C.H(raw)==C.PARENT and target.read_bytes()==raw
    image=C.compose(raw)
    assert C.H(image)==A.PIN and C.inverse(image)==raw
    assert image[private['fixture']['offset']]==1
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=A.PIN,
           proof_SHA256=PROOFS,installer_SHA256=C.H(Path(__file__).read_bytes()),pre_guard=guard,
           backups=0,captures=0,releases=0)
    try:
        assert rom.read_bytes()==raw and target.read_bytes()==raw
        rom.write_bytes(image)
        target.write_bytes(image)
        q['post_guard']=B.check(rom)
        assert not q['post_guard']['matching_patch_files'] and rom.read_bytes()==image
        actual=q['actual']=A.run('downloads',OUT)
        assert actual['passed'] and len(actual['cases'])==len(tests)
        for a,b in zip(actual['cases'],tests):
            assert (a['name'],a['room'],a['observed'])==(b['name'],b['room'],b['observed'])
            same(a['result'],b['result'])
        extra=q['pipe']=Pipe.run('downloads',OUT)
        assert extra['passed']
        same(extra['result'],pipe['result'])
        q['final_guard']=B.check(rom)
        assert not q['final_guard']['matching_patch_files']
        assert rom.read_bytes()==target.read_bytes()==image and set(B.SHARED.iterdir())=={target,script}
        q.update(passed=True,installed=True,exact_controller_replays=11,
                 natural_2_2=actual['natural_2_2'],water_verified_via='5-2 SMB2 Luigi, invincibility on')
    except BaseException as exc:
        q['failure']=repr(exc)[:1000]
        rom.write_bytes(raw)
        target.write_bytes(raw)
        assert B.check(rom)==guard and target.read_bytes()==rom.read_bytes()==raw
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('AREA_DELIVERY',q['installed'],C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
