"""CurrentV2 Main wrapper with the established actual cold-Main observer.

Frozen finite and comparison modules are not changed. The only additional
bindings are Scan.CompleteMain and P.E.Cold=T.Trace during cold/menu/Start.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import ctypes
import json
import os

import check_shared_metroid_mask_v2_1203 as V2

C,Leaf,Main,Inputs=V2.C,V2.Leaf,V2.Main,V2.Inputs
T=Main.T
H=lambda b:sha256(b).hexdigest()


def qualify(raw,image,name):
    with patch.object(Leaf,'C',C),patch.object(Main,'C',C),patch.object(T.J.Scan,'CompleteMain',T.Trace),patch.object(T.Q.P.E,'Cold',T.Trace):
        return Main.qualify(raw,image,name)


def main():
    p=argparse.ArgumentParser();p.add_argument('--names',nargs='+',default=['ROGUE DAWN']);a=p.parse_args()
    raw=C.Old.Parent.Begin.ROM.read_bytes();assert H(raw)==C.PARENT;image=C.compose(raw)
    result=json.loads(Inputs.OUT.read_text());assert not result['passed']
    for name in a.names:
        key='Main_V2_'+name;assert key not in result['stages']
        result['stages'][key]=qualify(raw,image,name)
        for k,v in Inputs.bindings().items():
            assert k not in result['bindings']or result['bindings'][k]==v,(k,'Historical source changed')
            result['bindings'][k]=v
        Inputs.OUT.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
        row=result['stages'][key]
        print(json.dumps(dict(stage=key,passed=True,updates=row['updates'],savings=row['cycle_saving_histogram'],masks=row['masks'],receipt_SHA256=H(Inputs.OUT.read_bytes()))),flush=True)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    main()
