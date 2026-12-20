"""Paired natural 5-2 pipe transition and music queue counts."""
from pathlib import Path
from unittest.mock import patch
import json
import run_area_music_water_pipe_1211 as water
import study_stage_tokens_1215 as trial


def run():
    b = water.B
    raw = b.ROM.read_bytes()
    child = trial.compose(raw)
    assert trial.inverse(child) == raw
    script, target = b.SHARED/'controller.lua', b.SHARED/'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    path = Path('build/global-lag-1214/dispatch.json')
    ledger = json.loads(path.read_bytes())
    history = ledger.setdefault('stage_pipe_music_1215',{})
    observations = []
    try:
        for image in (raw, child):
            sha = water.C.H(image)
            with patch.object(water.C, 'parent', lambda: raw):
                text = water.controller(image)
            text = water.A.once(text,' wait(70)',""" ready(function()
  return frame>=70 and r('CrossoverTitleDrawn')==1 and r('DisableScreenFlag')==0
 end,1000,'boot')""")
            text = water.A.once(text, 'results[1]=q', '''results[1]=q
q.cues={}
emu.addMemoryCallback(guarded(function(a,v)
 if v~=0 and r('OperMode')==1 then
  table.insert(q.cues,{v,r('AreaType'),r('OperMode_Task'),frame})
 end
end),emu.callbackType.write,0x101)''')
            script.write_text(text,encoding='utf8')
            target.write_bytes(image)
            result = b.Native.run(script,target,b.SHARED/'capture',sha,150,long_no_capture=True)
            r = result['receipt']
            print(sha[:8],r.get('reason'),r.get('results'),flush=True)
            assert result['passed'] and not result['images'] and not result['outputs_written']
            cues = r['results'][0]['cues']
            observations.append([v[:2] for v in cues])
            history[sha] = r
        assert len(observations[0]) >= 2 and observations[0] == observations[1]
        path.write_text(json.dumps(ledger))
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__=='__main__':
    run()
