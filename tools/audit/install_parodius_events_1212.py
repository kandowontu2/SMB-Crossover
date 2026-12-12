"""Replace one verified nightly, then check its real Downloads launch context."""
from pathlib import Path
from unittest.mock import patch
import json
import sys
import run_parodius_events_native_1212 as Test

C,B,H,PIN=Test.C,Test.B,Test.H,Test.PIN
OUT=C.ROOT/'build/parodius-events-delivery-1212/receipt.json'


def main():
    assert sys.argv[1:]==['--install']and __debug__
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert H(image)==PIN and C.inverse(image)==raw
    assert len(image)==len(raw)==2097168 and image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    proofs={}
    for name in('parodius-events','parodius-events-native'):
        data=(C.ROOT/'docs/qa'/(name+'-1212.json')).read_bytes();p=json.loads(data)
        assert p['passed']and p.get('candidate_SHA256',p.get('ROM_SHA256'))==PIN
        for path,sha in p['bindings'].items():assert H((C.ROOT/path).read_bytes())==sha,path
        proofs[name]=H(data)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert not guard['matching_patch_files']and target.read_bytes()==raw
    assert set(B.SHARED.iterdir())=={target,script}and idle.startswith(b'-- Shared Mesen queue idle.')
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,proofs=proofs,
        backups=0,captures=0,releases=0,pre_guard=guard,
        scope='Downloads launch:42 controller Music Test choices with original-source replay and nine cold gameplay starts. No full 1-1 traversal claim.')
    try:
        C.ROM.write_bytes(image);target.write_bytes(image)
        with patch.object(Test,'OUT',OUT):q['native']=Test.run(image,True)
        private=json.loads((C.ROOT/'docs/qa/parodius-events-native-1212.json').read_bytes())
        assert q['native']['menu']['driver_calls']==private['menu']['driver_calls']
        for a,b in zip(q['native']['menu']['rows'],private['menu']['rows'],strict=True):
            for key in('name','index','requests','ticks','pixel_hash','pitch_SHA256'):
                assert a[key]==b[key],(key,a,b)
        for name,row in q['native']['openings']['cases'].items():
            for key in('lag','measured_Main','APU_SHA256','writes'):
                assert row[key]==private['openings']['cases'][name][key],(name,key)
        assert target.read_bytes()==C.ROM.read_bytes()==image and script.read_bytes()==idle
        q['post_guard']=B.check(B.ROM);assert not q['post_guard']['matching_patch_files']
        q['installed_SHA256']=H(C.ROM.read_bytes())
        q['bindings']={Path(p).relative_to(C.ROOT).as_posix():H(Path(p).read_bytes())for p in(__file__,Test.__file__,C.__file__)}
        q.update(passed=True,installed=True)
    except BaseException as e:
        q['failure']=repr(e)[:650]
        C.ROM.write_bytes(raw);target.write_bytes(raw)
        assert C.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('Parodius event delivery',q['passed'],flush=True)


if __name__=='__main__':main()
