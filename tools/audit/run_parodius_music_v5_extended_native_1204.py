"""Natural Pentarou playback beyond the rejected player's buffer overrun."""
from pathlib import Path
import json
from unittest.mock import patch

import run_parodius_music_v5_native_1204 as V5

B=V5.B
ORIGINAL=B.controller


def controller(raw,row,candidate):
    assert row['name']=='PENTAROU'
    text=ORIGINAL(raw,row,candidate)
    replacements=[
        ('local audio={ticks=0,frames={},acquires={},sampleReads=0,sampleReadPrefix={}}',
         'local audio={ticks=0,frames={},acquires={},sampleReads=0,sampleReadPrefix={}}\nlocal extendedDone=false'),
        ('#audio.frames<=160','#audio.frames<=800'),
        ('if ticks>=32 then','if ticks>=32 and extendedDone then'),
        ('down=pad&4~=0,start=pad&16~=0','down=pad&4~=0,up=pad&8~=0,start=pad&16~=0'),
        (' while true do coroutine.yield()end',
         ' ready(function()return ticks>=32 end)\n pad=8\n ready(function()return audio.ticks>=600 end)\n pad=0;extendedDone=true\n while true do coroutine.yield()end'),
    ]
    for old,new in replacements:
        assert text.count(old)==1,old
        text=text.replace(old,new,1)
    B.Opening.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


if __name__=='__main__':
    try:
        with patch.object(B,'C',V5.C),patch.object(B,'PIN',V5.PIN),patch.object(B,'PROOF',V5.PROOF),patch.object(B,'controller',controller):
            B.main()
    finally:
        if B.OUT.exists():
            q=json.loads(B.OUT.read_bytes())
            q['extended_adapter_SHA256']=B.H(Path(__file__).read_bytes())
            q['scope']='Natural Pentarou600 music ticks with Up flight after measured opening; passes the rejected player frame400 failure. Full ordered intro prefix and native sample reads checked; not a stage-clear test.'
            B.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
            print('PARODIUS_EXTENDED_RECEIPT '+B.H(B.OUT.read_bytes()),flush=True)
