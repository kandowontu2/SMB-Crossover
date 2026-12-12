"""Reuse strict scene/control pairs on root's combined reader; separate receipt."""
import json
from pathlib import Path
from unittest.mock import patch
import compose_rogue_reader_music_1212 as C
import check_rogue_fast_music_1212 as Check

T,N,CPU=Check.T,Check.N,Check.CPU
OUT=C.ROOT/'build/rogue-combined-scenes-1212/receipt.json'
PIN='8929446a5d8513f31bab7fdef0cbdd52f3095f5796ed208bf1639de9a0298c92'


def main():
    installed=C.ROM.read_bytes();assert C.H(installed)==C.PARENT
    raw=C.Sky.compose(installed);assert C.H(raw)==C.Fast.PARENT
    image=C.compose(installed);assert C.H(image)==PIN
    assert C.inverse(image)==installed
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,
        installed_SHA256=C.PARENT,parent_sky_SHA256=C.Fast.PARENT,candidate_SHA256=PIN,stages={},
        bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
            (__file__,C.__file__,Check.__file__,C.Fast.__file__,C.Sky.__file__,
             C.ROOT/'src/rogue_dawn_audio_rng_v4.inc')})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    def stage(name,value):q['stages'][name]=value;save();print('COMBINED_ROGUE',name,flush=True)
    try:
        with T.context(),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            old=T.Q.P.start(raw,'ROGUE DAWN');new=T.Q.P.start(image,'ROGUE DAWN')
            assert T.J.state(old)==T.J.state(new),'Separate genuine combined cold full state'
            stage('scene_pairs',Check.scene_pairs(old,raw,image))
            stage('controls',Check.controls(old,raw,image))
        assert C.ROM.read_bytes()==installed
        assert all(C.H(Path(p).read_bytes())==h for p,h in q['bindings'].items())
        q.update(passed=True,scope='1,440 complete paired scene NMIs and 212 paired control NMIs on exact combined 8929446a versus private sky 78003167. Unmasked private state and ordered hardware exact. Root owns C97 primitives, interrupt cuts, native cadence and lag qualification. Stable A62-only receipt is not modified.')
    except BaseException as e:q['failure']=repr(e);raise
    finally:save()


if __name__=='__main__':main()
