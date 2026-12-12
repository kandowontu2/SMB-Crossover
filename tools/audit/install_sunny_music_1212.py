"""Install final Sunny music only after bounded source and real native proofs."""
from pathlib import Path
import json
import sys
import run_sunny_final_menu_1212 as Menu
import run_sunny_music_native_1212 as Opening

C,B,H=Menu.C,Menu.B,Menu.H
PIN='06f1730d748fb14b4ceb5b63b6904a93cddeffb9700880819273a2138d49f1f0'
OUT=C.ROOT/'build/sunny-music-delivery-1212/receipt.json'

def main():
    assert sys.argv[1:]==['--install']and __debug__
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert H(image)==PIN and C.inverse(image)==raw
    proofs={}
    for name in('sunny-storage','sunny-final-menu','sunny-all-menu','sunny-rooms-native'):
        f=C.ROOT/'docs/qa'/f'{name}-1212.json';p=json.loads(f.read_bytes())
        assert p['passed']and p['candidate_SHA256']==PIN,name
        if name=='sunny-storage':assert p['allocation_granted']
        proofs[name]=H(f.read_bytes())
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert not guard['matching_patch_files']and target.read_bytes()==raw
    assert set(B.SHARED.iterdir())=={target,script}and idle.startswith(b'-- Shared Mesen queue idle.')
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,proofs=proofs,
        backups=0,captures=0,releases=0,pre_guard=guard,
        scope='Actual Downloads launch: Sunny14 music and9 common SFX choices, original music replay, static pixels and once-per-NMI cadence; cold Sunny64Main opening. Five private scene starts separately qualified. No full-stage or overlapping actor SFX claim.')
    try:
        C.ROM.write_bytes(image);target.write_bytes(image)
        q['menu']=Menu.run(image,B.ROM)
        row=B.O.G.Current.Cadence.Previous.roster(image)['SUNNY']
        script.write_text(Opening.controller(image,row),encoding='utf8')
        result=B.Native.run(script,B.ROM,B.SHARED/'capture',PIN,120,long_no_capture=True)
        obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],obs.get('reason')
        q['opening']=dict(Main=obs['measured_Main'],lag=obs['native_lag_NMI'],replay=Opening.Observe.compare(obs),result=result)
        assert obs['measured_Main']==64 and obs['native_lag_NMI']==0
        assert obs['script_RAM_writes']==0 and obs['cache']['foreign_tail_reads']==0
        script.write_bytes(idle)
        assert target.read_bytes()==C.ROM.read_bytes()==image
        q['post_guard']=B.check(B.ROM);assert not q['post_guard']['matching_patch_files']
        q['installed_SHA256']=H(C.ROM.read_bytes())
        q['bindings']={Path(p).relative_to(C.ROOT).as_posix():H(Path(p).read_bytes())for p in(__file__,Menu.__file__,Opening.__file__,C.__file__)}
        q.update(passed=True,installed=True)
    except BaseException as e:
        q['failure']=repr(e)[:1000]
        C.ROM.write_bytes(raw);target.write_bytes(raw);raise
    finally:
        script.write_bytes(idle)
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('Sunny delivery',q['passed'],flush=True)

if __name__=='__main__':main()
