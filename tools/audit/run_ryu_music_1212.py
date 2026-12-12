"""Use the single shared Mesen queue for the combined music trial, no deployment."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch
import compose_ryu_music_1212 as C
import run_ryu_music_native_1211 as Native


def run(menu=False, version=C, task='ryu-music-native-1212'):
    out=version.ROOT/'build'/task/'receipt.json'
    source={str(Path(f).resolve()):version.H(Path(f).read_bytes()) for f in
            (__file__,version.__file__,C.__file__,C.Area.__file__,C.Legacy.__file__,C.Fast.__file__,
             C.Effects.__file__,C.Effects.Return.__file__,Native.__file__)}
    with patch.multiple(Native,C=version,OUT=out,MENU_OUT=out),patch.object(Native.Baseline,'PIN',version.PARENT):
        Native.run('candidate',menu)
    q=json.loads(out.read_bytes())
    assert q['passed'] and q['parent_SHA256']==version.PARENT and q['candidate_SHA256']==version.PIN
    assert all(version.H(Path(k).read_bytes())==h for k,h in source.items())
    q['bindings'].update(source)
    q['private_only']=True
    q['menu']=menu
    out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('VERIFIED_RYU_TRIAL',version.H(out.read_bytes()),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--menu',action='store_true')
    args=ap.parse_args()
    run(args.menu,task='ryu-music-menu-1212' if args.menu else 'ryu-music-native-1212')
