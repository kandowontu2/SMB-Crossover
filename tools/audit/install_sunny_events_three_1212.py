"""Deliver native-qualified Sunny event and faithful hurry behavior."""
from pathlib import Path
from unittest.mock import patch
import json
import sys
import run_sunny_events_three_native_1212 as Test

C,B,H=Test.C,Test.B,Test.H
PIN='06e4a1d44c92ea4080854074663ae708e39a766d486c16c122302385ce027b2e'
OUT=C.ROOT/'build/sunny-events-three-delivery-1212/receipt.json'

def main():
    assert sys.argv[1:]==['--install']and __debug__
    raw=B.ROM.read_bytes();assert H(raw)==C.PARENT
    p=C.program();image=C.apply(raw,p['records']);assert H(image)==PIN and C.inverse(image)==raw
    proofs={}
    for name in('sunny-events-three','sunny-events-three-native'):
        path=C.ROOT/'docs/qa'/f'{name}-1212.json';q=json.loads(path.read_bytes())
        assert q['passed']and q['candidate_SHA256']==PIN
        if name.endswith('native'):assert q['all101_cache_checked']
        proofs[name]=H(path.read_bytes())
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')and not guard['matching_patch_files']
    q=dict(passed=False,installed=False,parent_SHA256=H(raw),candidate_SHA256=PIN,proofs=proofs,
        backups=0,captures=0,releases=0,pre_guard=guard,
        scope='Actual Downloads launch:14Sunny music choices with complete original-player/tempo-API replay,43default music rows andSunny64Main opening. Earlier private101cold/warm census qualifies retained RAM7score. No full-stage/actor-overlap claim.')
    try:
        B.ROM.write_bytes(image);target.write_bytes(image)
        with patch.object(Test,'BASE_PARENT',C.R.recover(raw)):
            q['native']=Test.run(image,B.ROM,p,False)
        assert q['native']['Sunny14']['replay']['counts']['TempoAdd']>=1
        assert q['native']['openings']['SUNNY']['lag']==0
        assert target.read_bytes()==B.ROM.read_bytes()==image and script.read_bytes()==idle
        q['post_guard']=B.check(B.ROM);assert not q['post_guard']['matching_patch_files']
        q.update(passed=True,installed=True,installed_SHA256=H(B.ROM.read_bytes()),
            bindings={Path(f).relative_to(C.ROOT).as_posix():H(Path(f).read_bytes())for f in(__file__,Test.__file__,C.__file__,Test.Observe.__file__)})
    except BaseException as e:
        q['failure']=repr(e)[:1300];B.ROM.write_bytes(raw);target.write_bytes(raw);raise
    finally:
        script.write_bytes(idle);OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n');print('Sunnyevents delivery',q['passed'],flush=True)

if __name__=='__main__':main()
