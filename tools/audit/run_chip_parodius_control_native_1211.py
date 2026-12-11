"""Pentarou opening control with its established 16idle/16right window.

The ordinary64-update controller runs beyond this autoscrolling character's
empty opening. Keep actual Main/roster/cadence assertions, shorten both builds
identically, retain the failed earlier parent fixture separately.
"""
import json
from pathlib import Path
from unittest.mock import patch

import run_chip_music_controls_native_1211 as Adapter

B=Adapter.Base
ORIGINAL=B.controller


def controller(raw,row,pin):
    text=ORIGINAL(raw,row,pin)
    assert row['name']=='PENTAROU'
    for old,new in (('ticks<48','ticks<16'),('ticks==48','ticks==16'),
        ('ticks<64','ticks<32'),('ticks==64','ticks==32'),('ticks>=64','ticks>=32'),
        ('idle48','idle16'),('64 actual Main completions','32 actual Main completions'),
        ('empty64-Main','empty32-Main')):
        assert old in text,old
        text=text.replace(old,new)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


if __name__=='__main__':
    import runpy
    try:
        with patch.object(B,'controller',controller):
            runpy.run_path(Adapter.__file__,run_name='__main__')
    finally:
        if Adapter.OUT.exists():
            q=json.loads(Adapter.OUT.read_bytes())
            q['Pentarou_adapter_SHA256']=Adapter.Chip.H(Path(__file__).read_bytes())
            Adapter.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
            print('CHIP_PENTAROU_NATIVE_RECEIPT '+Adapter.Chip.H(Adapter.OUT.read_bytes()),flush=True)
