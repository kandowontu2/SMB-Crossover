"""Cold 1-1 controls for three sky playlists and all four FF heroes.

A hardware prefix hash covers all writes, including their order and NMI
boundaries. Keep only the digest. No frames, images or audio are saved.
"""
from pathlib import Path
import json
import run_darkwing_music_baselines_native_1211 as N
import compose_mega_sky_music_1212 as M

B=N.Base
H=M.H
NAMES=('MEGA MAN','PROTO MAN','SAMUS ARAN','FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')
BASE=M.ROOT/'build/sky-openings-baseline-1212/receipt.json'


def controls(image,mode,out):
    installed=B.ROM.read_bytes()
    assert H(installed)==(M.PARENT if mode!='downloads' else H(image))
    assert mode in ('baseline','candidate','downloads')
    if mode=='baseline':assert image==installed
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    before=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    roster=B.O.G.Current.Cadence.Previous.roster(image)
    q=dict(passed=False,mode=mode,parent_SHA256=M.PARENT,ROM_SHA256=H(image),cases={},captures=0,
           bindings={str(Path(p).resolve()):H(Path(p).read_bytes()) for p in
                     (__file__,N.__file__,B.__file__,B.Native.__file__,M.__file__)})
    def save():
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        if mode=='candidate':target.write_bytes(image)
        for name in NAMES:
            script.write_bytes(N.controller(image,roster[name]).encode())
            result=B.Native.run(script,target if mode=='candidate' else B.ROM,B.SHARED/'capture',H(image),120,long_no_capture=True)
            obs=result.pop('receipt')
            assert result['passed'] and not result['images'] and not result['outputs_written'],(name,obs.get('reason'))
            assert obs['measured_Main']==64 and obs['script_RAM_writes']==0
            frames=obs['audio']['frames']
            assert len(frames)>=64
            hw=[f['events'] for f in frames[:64]]
            row=q['cases'][name]=dict(result=result,measured_Main=64,lag=obs['native_lag_NMI'],
                 first64_APU_SHA256=H(json.dumps(hw,separators=(',',':')).encode()),writes=sum(map(len,hw)))
            assert row['writes']
            print('OPENING',mode,name,row['lag'],row['writes'],row['first64_APU_SHA256'][:12],flush=True)
            save()
        assert all(H(Path(p).read_bytes())==h for p,h in q['bindings'].items())
        q['passed']=True
    except BaseException as exc:
        q['failure']=repr(exc)[:600]
        raise
    finally:
        script.write_bytes(before)
        if mode=='candidate':target.write_bytes(installed)
        assert B.ROM.read_bytes()==target.read_bytes()==installed and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        save()
        print('SKY_OPENINGS',q['passed'],H(out.read_bytes()),flush=True)
    return q


if __name__=='__main__':
    controls(B.ROM.read_bytes(),'baseline',BASE)
