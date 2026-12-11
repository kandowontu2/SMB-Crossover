"""Root-only legacy audio comparisons for the frozen joint music layout.

Reuses exact controller/APU observations. Autoscrolling Parodius heroes use
their established32-update empty opening on both images. One aggregate in
the owned shared queue; no screenshots, installation or backup ROMs.
"""
import argparse
import importlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import run_music_current_native_1204 as Base

NAMES=('MARIO','MINI MARIO','SMB1 BOWSER','SAMUS ARAN','BASS','PIT','RYGAR',
       'RYU HAYABUSA','SOPHIA III','SCROOGE MCDUCK','MIKE JONES','LITTLE MAC',
       'CHIP','DALE','ROGUE DAWN','VIC VIPER','PENTAROU','OCTOPUS','TWINBEE',
       'SONIC','FF FIGHTER')
PIN='70f25376c4970a3e8d0cb0438d50a89c7c89be2c20c658927c1da6c54ec13bb4'
ORIGINAL=Base.controller


def controller(raw,row,pin):
    text=ORIGINAL(raw,row,pin)
    if row['name'] in ('PENTAROU','OCTOPUS','TWINBEE'):
        for old,new in (('ticks<48','ticks<16'),('ticks==48','ticks==16'),
            ('ticks<64','ticks<32'),('ticks==64','ticks==32'),('ticks>=64','ticks>=32'),
            ('idle48','idle16'),('64 actual Main completions','32 actual Main completions'),
            ('empty64-Main','empty32-Main')):
            assert old in text,old
            text=text.replace(old,new)
        Base.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main(names):
    C=importlib.import_module('compose_kirby_smb3_host_1211')
    raw=Base.ROM.read_bytes();image=C.compose(raw)
    assert C.H(image)==PIN and C.inverse(image)==raw
    def construct(value):
        assert value==raw
        return image,C.describe(raw)
    proxy=SimpleNamespace(PARENT=C.PARENT,CANDIDATE=PIN,H=C.H,
        Music=C.Old.Current.Music,construction=construct)
    out=Base.SHARED/'music-current-native.json'
    previous=sys.argv
    try:
        sys.argv=[str(Path(Base.__file__)),'--names',*names]
        with patch.object(Base,'C',proxy),patch.object(Base,'NAMES',NAMES),\
             patch.object(Base,'controller',controller),patch.object(Base,'OUT',out):
            Base.main()
    finally:
        sys.argv=previous
        if out.exists():
            q=json.loads(out.read_bytes())
            q['adapter_SHA256']=C.H(Path(__file__).read_bytes())
            q['joint_composer_SHA256']=C.H(Path(C.__file__).read_bytes())
            out.write_text(json.dumps(q,separators=(',',':'))+'\n')
            print('JOINT_LEGACY_CONTROLS_RECEIPT '+C.H(out.read_bytes()),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--names',nargs='+',choices=NAMES,default=list(NAMES))
    args=ap.parse_args();main(args.names)
