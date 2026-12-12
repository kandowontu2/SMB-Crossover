"""Root live Sunny music opening, with complete original API replay in memory."""
from pathlib import Path
import json
import compose_sunny_music_1212 as C
import run_sunny_cache_native_1212 as CacheOpen
import sunny_native_observer_1212 as Observe

B,H=CacheOpen.B,C.H
OUT=C.ROOT/'build/sunny-music-native-1212/receipt.json'


def controller(image,row):return Observe.decorate(CacheOpen.controller(image,row))


def main():
    raw=B.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and set(B.SHARED.iterdir())=={target,script}and not guard['matching_patch_files']
    q=dict(passed=False,installed=False,allocation_granted=False,parent_SHA256=H(raw),candidate_SHA256=H(image),captures=0,
        scope='Controller-only Sunny title/roster/lives/64Main opening and live original API replay. No full-stage, final art lease or delivery claim.')
    try:
        target.write_bytes(image);roster=B.O.G.Current.Cadence.Previous.roster(image)
        script.write_text(controller(image,roster['SUNNY']),encoding='utf8')
        result=B.Native.run(script,target,B.SHARED/'capture',H(image),120,long_no_capture=True)
        obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],(obs.get('reason'),obs.get('sunny'))
        replay=Observe.compare(obs)
        assert obs['script_RAM_writes']==0 and obs['cache']['foreign_tail_reads']==0
        assert len(obs['cache']['calls'])>=2 and all(c['PPUDATA_reads']==0 for c in obs['cache']['calls'][1:])
        q.update(passed=True,replay=replay,Main=obs['measured_Main'],lag=obs['native_lag_NMI'],cache=obs['cache'],result=result,
            source_SHA256=H(Path(__file__).read_bytes()),observer_SHA256=H(Path(Observe.__file__).read_bytes()))
        print('Sunny native music',q['Main'],q['lag'],replay,flush=True)
    except BaseException as e:q['failure']=repr(e)[:1300];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
