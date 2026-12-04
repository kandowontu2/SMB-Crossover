"""Profile the installed MMC5 image directly; no prior-image relabelling.

Reuse the instruction/call counters, not the old candidate composer. Current
cold/menu/Start, sixteen warm updates and three idle/Right samples per hero.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
from unittest.mock import patch

import study_shared_frame_cache_costs_1203 as S

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/shared-current-main-costs-1204/receipt.json'
PIN='b060ef3c145e2be9dcf6d22207c846c21a21f2945e531cb5dfce6c70540f46a9'
H=lambda b:sha256(b).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('names',nargs='*',default=['FF FIGHTER','HULK HOGAN','SONIC'])
    args=ap.parse_args()
    raw=S.C.Begin.ROM.read_bytes();assert H(raw)==PIN
    q=dict(passed=False,source_CPU_only=True,Mesen=False,input_installed_SHA256=PIN,
        rows={},planned_names=args.names,ROM_files=0,output_files=1,
        source_SHA256={Path(p).relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in(__file__,S.__file__)},
        scope='Current b060 cold/menu/Start +16 warm updates then3idle/3Right paired Main/NMI cost samples. Actual mapped PC/SP call scopes; DECabs hardware timing correction in counters only. Not native lag/FPS evidence; no runtime optimization.')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    with patch.object(S.C,'compose',lambda image:image),patch.object(S.C,'CANDIDATE',PIN):
        for name in args.names:
            q['rows'][name]=S.characterize(raw,name);save()
            print('CURRENT_MAIN_COST '+json.dumps(dict(name=name,
                Main=q['rows'][name]['source_Main_cycles'],NMI=q['rows'][name]['source_NMI_cycles'])),flush=True)
    assert S.C.Begin.ROM.read_bytes()==raw
    q['passed']=True;save();print('CURRENT_MAIN_COST_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
