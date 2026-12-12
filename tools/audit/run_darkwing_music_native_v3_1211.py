"""Proven-read/six-cell music observer, including its C51 return boundary."""
import argparse
import importlib
import json
from pathlib import Path
from unittest.mock import patch

import compose_darkwing_joint_host_v3_1211 as C
import run_darkwing_music_native_1211 as Frozen
import run_ff_music_controls_native_1211 as Controls

ROOT=C.ROOT
OUT=ROOT/'build/darkwing-music-native-v3-1211/receipt.json'
MENU_OUT=ROOT/'build/darkwing-music-menu-native-v3-1211/receipt.json'
CONTROLS_OUT=ROOT/'build/darkwing-music-controls-native-v3-1211/receipt.json'
NAMES=('SCROOGE MCDUCK','BASS','ROGUE DAWN','KIRBY','MINI MARIO','SMB3 MARIO','FF FIGHTER','CHIP')


def run(mode,menu=False,controls=False):
    out=CONTROLS_OUT if controls else MENU_OUT if menu else OUT
    original_import=importlib.import_module;original_observer=Frozen.observer
    def component(name,*args,**kwargs):
        return C if name=='compose_darkwing_joint_host_1211'else original_import(name,*args,**kwargs)
    def observer(builder):
        text=original_observer(builder)
        pc=builder.program()['symbols']['JDwCoreReturn']
        text=Frozen.once(text,'local function dwRead(at)',f'DC.return_pc={pc}\nlocal function dwRead(at)')
        return Frozen.once(text,
            'if not dw.pending or(not dwBank(DC.return_pc,109)and not dwBank(DC.return_pc,110))then return end',
            'if not dw.pending or not dwBank(DC.return_pc,51)then return end')
    try:
        if controls:
            assert mode=='candidate'
            with patch.object(Controls,'C',C),patch.object(Controls,'OUT',out),patch.object(Controls,'NAMES',NAMES):Controls.main()
        else:
            with patch.object(Frozen.importlib,'import_module',component),patch.object(Frozen,'observer',observer),\
                 patch.object(Frozen,'OUT',OUT),patch.object(Frozen,'MENU_OUT',MENU_OUT):Frozen.run(mode,menu)
    finally:
        if out.exists():
            q=json.loads(out.read_bytes());q['versioned_adapter_SHA256']=C.H(Path(__file__).read_bytes())
            q['source_return_boundary']='C51 JDwCoreReturn immediately after original API, before six-cell restoration'
            out.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('candidate','downloads'),default='candidate')
    ap.add_argument('--menu',action='store_true');ap.add_argument('--controls',action='store_true');a=ap.parse_args()
    run(a.mode,a.menu,a.controls)
