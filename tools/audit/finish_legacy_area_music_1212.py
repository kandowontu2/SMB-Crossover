"""Complete an interrupted post-install FF replay without rewriting either ROM."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import install_legacy_area_music_1211 as I

C,B,Test,FF=I.C,I.B,I.Test,I.FF
OUT=C.ROOT/'build/legacy-area-music-finish-1212/receipt.json'
FIRST='62c26536fcc6b4170911da9b19d79f95871be45e4ef137c282e2cfc5db52ebd3'
INTERRUPTED='18f348a66fb06ef3e2d788ad3f1f7893e650ccb16b05814fec56f22b3f9493dd'
IDLE=b'-- Shared Mesen queue idle. The next authorized test supplies its own controller.\n'


def main():
    data=I.OUT.read_bytes()
    assert C.H(data)==FIRST
    actual=json.loads(data)
    source,private,previous=[I.proof(k) for k in I.PROOFS]
    assert actual['passed'] and actual['mode']=='downloads'
    assert actual['audio_ticks']==20193 and len(actual['result']['receipt']['results'])==30
    assert source['changed']==[220453,220455,236839]
    assert previous['ROM_SHA256']==C.PARENT and len(previous['rows'])==28
    assert private['mode']=='candidate'
    assert actual['bindings']==private['bindings']
    for key in ('script_SHA256','receipt_SHA256','emulator_SHA256','ROM_SHA256'):
        assert actual['result'][key]==private['result'][key],key
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    image=B.ROM.read_bytes()
    assert set(B.SHARED.iterdir())=={target,script}
    assert target.read_bytes()==image and C.H(image)==Test.PIN
    assert C.compose(C.inverse(image))==image
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    assert script.read_bytes()==IDLE or (C.H(script.read_bytes())==INTERRUPTED and
                                         script.read_bytes()==FF.controller(image).encode())
    Test.A.Prev.require_free_workspace(B.ROOT,B.ROM,allow_interactive=True)
    script.write_bytes(IDLE)
    q=dict(passed=False,installed=True,ROM_rewritten_during_recovery=False,actual=actual,
           candidate_SHA256=Test.PIN,parent_SHA256=C.PARENT,proof_SHA256=I.PROOFS,
           interrupted_after='The 30 area selections completed. The process ended during the extra FF replay.',
           first_result_SHA256=FIRST,interrupted_script_SHA256=INTERRUPTED,idle_script_SHA256=C.H(IDLE),
           installer_SHA256=C.H(Path(I.__file__).read_bytes()),recovery_SHA256=C.H(Path(__file__).read_bytes()),
           before_replay_guard=guard,captures=0,backups=0,releases=0)
    try:
        with patch.multiple(FF,Area=C,Latest=SimpleNamespace(PIN=Test.PIN,Prev=Test.A.Prev),OUT=OUT):
            FF.main()
        ff=q['FF']=json.loads(OUT.read_bytes())
        assert ff['passed'] and ff['ROM_SHA256']==Test.PIN
        assert ff['rows']==previous['rows'] and ff['distinct_pitch_signatures']==14
        q['final_guard']=B.check(B.ROM)
        assert not q['final_guard']['matching_patch_files']
        assert B.ROM.read_bytes()==target.read_bytes()==image and script.read_bytes()==IDLE
        assert set(B.SHARED.iterdir())=={target,script}
        q.update(passed=True,area_selections_replayed=30,FF_selections_replayed=28)
    except BaseException as error:
        q['failure']=repr(error)[:600]
        raise
    finally:
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('RECOVERED_DOWNLOADS',q['passed'],C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
