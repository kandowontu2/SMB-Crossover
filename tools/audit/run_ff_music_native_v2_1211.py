"""Versioned FF fast-dispatch adapter; frozen e208 observations stay intact."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import compose_ff_joint_host_addon_v2_1211 as C
import run_ff_music_native_1211 as N
import run_ff_music_controls_native_1211 as Controls

ROOT=C.ROOT
OUT=ROOT/'build/ff-music-native-v2-1211/receipt.json'
MENU_OUT=ROOT/'build/ff-music-menu-native-v2-1211/receipt.json'
CONTROLS_OUT=ROOT/'build/ff-music-controls-native-v2-1211/receipt.json'


def run(mode,names,menu=False,controls=False):
    out=CONTROLS_OUT if controls else MENU_OUT if menu else OUT
    try:
        if controls:
            assert mode=='candidate'
            order=('KIRBY','MINI MARIO','CHIP','SMB3 MARIO','ROGUE DAWN','BASS')
            with patch.object(Controls,'C',C),patch.object(Controls,'OUT',out),patch.object(Controls,'NAMES',order):Controls.main()
        else:
            with patch.object(N,'C',C),patch.object(N,'OUT',OUT),patch.object(N,'MENU_OUT',MENU_OUT):N.run(mode,names,menu)
    finally:
        if out.exists():
            q=json.loads(out.read_bytes());q['versioned_adapter_SHA256']=C.H(Path(__file__).read_bytes())
            out.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('candidate','downloads'),default='candidate')
    ap.add_argument('--menu',action='store_true');ap.add_argument('--controls',action='store_true')
    ap.add_argument('--names',nargs='+',choices=N.NAMES,default=list(N.NAMES))
    args=ap.parse_args();run(args.mode,args.names,args.menu,args.controls)
