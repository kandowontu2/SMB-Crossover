"""Measure the revised NG driver on the FF class nightly in the one queue."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch
import compose_ryu_class_fast_1211 as C
import run_ryu_music_native_1211 as N

OUT=C.ROOT/'build/ryu-class-fast-native-1211/receipt.json'
MENU_OUT=C.ROOT/'build/ryu-class-fast-menu-1211/receipt.json'
FOREIGN_OUT=C.ROOT/'build/ryu-class-fast-controls-1211/receipt.json'


def run(mode='candidate',menu=False,controls=False):
    out=FOREIGN_OUT if controls else MENU_OUT if menu else OUT
    try:
        with patch.multiple(N,C=C,OUT=OUT,MENU_OUT=MENU_OUT,FOREIGN_OUT=FOREIGN_OUT),\
             patch.object(N.Baseline,'PIN',C.PARENT):
            if controls:
                assert mode=='candidate' and not menu
                N.controls()
            else:
                N.run(mode,menu)
    finally:
        if out.exists():
            q=json.loads(out.read_bytes())
            q['versioned_adapter_SHA256']=C.H(Path(__file__).read_bytes())
            out.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--menu',action='store_true')
    ap.add_argument('--controls',action='store_true')
    args=ap.parse_args()
    run(menu=args.menu,controls=args.controls)
