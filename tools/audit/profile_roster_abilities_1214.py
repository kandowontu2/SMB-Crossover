"""Native bounded attack/jump samples; one aggregate receipt, no captures."""
import sys,json
from pathlib import Path
import trace_gb_audio_1214 as T

def run(names):
    raw=T.B.ROM.read_bytes()
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    roster=T.Q.R.PREV.roster(raw)
    path=Path('build/global-lag-1214/dispatch.json')
    q=json.loads(path.read_bytes())
    group=q.setdefault('ability_samples',{}).setdefault(T.H(raw),{})
    try:
        for name in names:
            with T.patch.object(T.Q,'WATCH','qm={}\n'):
                scene=T.Q.controller(raw,roster[name],0x25)
            assert 'right=pad&1~=0' in scene
            scene=scene.replace('right=pad&1~=0',
                'a=ticks>=48 and ticks<52,b=ticks>=8 and ticks<40,right=pad&1~=0')
            o=T.native(script,target,raw,scene)
            o.pop('audio',None)
            group[name]=o
            path.write_text(json.dumps(q))
            print(name,o['inclusive_Main_costs'],o['native_lag_NMI'],flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)

if __name__=='__main__':run(sys.argv[1:])
