"""Observe WWF audio across six genuine 1-1 entries before rotating any songs."""
from pathlib import Path
import json
import run_parodius_openings_1212 as Base
import audit_wrestler_music_1212 as WWF
import run_scrooge_fast_native_1212 as Latest

H,ROOT=WWF.H,WWF.ROOT
OUT=ROOT/'build/wrestler-music-base-1212/receipt.json'


def run(raw,out=OUT):
    assert H(raw)==Latest.PIN
    b=Base.B
    target,script=b.SHARED/'candidate.nes',b.SHARED/'controller.lua'
    guard=b.check(b.ROM)
    assert not guard['matching_patch_files'] and target.read_bytes()==b.ROM.read_bytes()==raw
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and set(b.SHARED.iterdir())=={target,script}
    roster=b.O.G.Current.Cadence.Previous.roster(raw)
    q=dict(passed=False,ROM_SHA256=H(raw),cases={},captures=0,
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,WWF.__file__,Base.__file__)},
           scope='Six Downloads controller starts with the full WWF 48 idle and 48 right updates. Distinct opening register sequences only.')
    try:
        for name in WWF.ORDER:
            script.write_bytes(Base.controller(raw,roster[name]).encode())
            result=b.Native.run(script,b.ROM,b.SHARED/'capture',H(raw),120,long_no_capture=True)
            obs=result.pop('receipt')
            assert result['passed']and not result['images']and not result['outputs_written'],(name,obs.get('reason'))
            assert obs['measured_Main']==96 and not obs['script_RAM_writes']
            frames=obs['audio']['frames']
            assert len(frames)>=96
            hw=[f['events']for f in frames[:96]]
            row=q['cases'][name]=dict(result=result,measured_Main=obs['measured_Main'],lag=obs['native_lag_NMI'],
                APU_SHA256=H(json.dumps(hw,separators=(',',':')).encode()),writes=sum(map(len,hw)))
            assert row['writes']
            print(name,row['lag'],row['writes'],row['APU_SHA256'][:12],flush=True)
        assert len(q['cases'])==len(set(r['APU_SHA256'] for r in q['cases'].values()))==6
        q['passed']=True
    except BaseException as error:q['failure']=repr(error)[:500];raise
    finally:
        script.write_bytes(idle)
        assert b.ROM.read_bytes()==target.read_bytes()==raw and b.check(b.ROM)==guard
        assert set(b.SHARED.iterdir())=={target,script}
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    return q


if __name__=='__main__':run(Base.B.ROM.read_bytes())
