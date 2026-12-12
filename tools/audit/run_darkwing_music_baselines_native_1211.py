"""Two real pre-port openings on delivered46a3, no captures or ROM copies."""
import json
from hashlib import sha256
from pathlib import Path

import run_music_current_native_1204 as Base
from run_kirby_smb3_music_native_1211 import once

ROOT=Base.ROOT
PIN='46a315125147eace96cfe13f43a7e107677d671428ed01b2b0c291a0bcaa6cc8'
OUT=ROOT/'build/darkwing-music-baselines-native-1211/receipt.json'
NAMES=('DARKWING DUCK','SCROOGE MCDUCK')
H=lambda b:sha256(b).hexdigest()


def controller(image,row):
    text=Base.controller(image,row,H(image))
    return once(text,'if bank~=43 and bank~=119 and bank~=120 and bank~=125 and bank~=127 then return end',
        'if bank~=43 and bank~=109 and bank~=110 and bank~=119 and bank~=120 and bank~=125 and bank~=127 then return end')


def main():
    raw=Base.ROM.read_bytes();assert H(raw)==PIN
    target,script=Base.SHARED/'candidate.nes',Base.SHARED/'controller.lua'
    assert set(Base.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    original=script.read_bytes();guard=Base.check(Base.ROM);assert not guard['matching_patch_files']
    roster=Base.O.G.Current.Cadence.Previous.roster(raw)
    q=dict(passed=False,ROM_SHA256=PIN,cases=[],source_SHA256=H(Path(__file__).read_bytes()),
        captures=0,baseline_only=True,scope='Two real cold title/roster/controller starts,64Main updates; current DuckTales audio, not original Darkwing.')
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        for name in NAMES:
            script.write_bytes(controller(raw,roster[name]).encode())
            result=Base.Native.run(script,Base.ROM,Base.SHARED/'capture',PIN,120,long_no_capture=True)
            q['cases'].append(dict(name=name,result=result));save()
            assert result['passed']and not result['images']and not result['outputs_written']
            assert result['receipt']['measured_Main']==64 and result['receipt']['script_RAM_writes']==0
            print('DARKWING_BASELINE '+json.dumps(dict(name=name,lag=result['receipt']['native_lag_NMI']),separators=(',',':')),flush=True)
        q['passed']=True
    except BaseException as error:q['failure']=repr(error);raise
    finally:
        script.write_bytes(original);save()
        assert Base.ROM.read_bytes()==target.read_bytes()==raw and Base.check(Base.ROM)==guard
        assert set(Base.SHARED.iterdir())=={target,script}


if __name__=='__main__':main()
