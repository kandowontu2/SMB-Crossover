"""Longer native BGM window for actual DMC triggers; no driver edits."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import probe_celeste_bgm_registers_1225 as B

H=lambda b:sha256(b).hexdigest()
BASE=B.controller


def controller(raw):
    text=BASE(raw)
    assert text.count('wait(64);diag.armed=false')==1
    text=text.replace('wait(64);diag.armed=false','wait(512);diag.armed=false')
    for address in('5000','5002','5004','5006'):
        old='[0x'+address+']=true';assert text.count(old)==1;text=text.replace(old,'[0x'+address+']=false')
    text=text.replace('64 physical frames','512 physical frames').replace('64 settled frames','512 settled frames')
    return text


def main(a):
    with patch.object(B,'controller',controller):B.main(a)
    path=a.output/'receipt.json';q=json.loads(path.read_bytes())
    d=q['receipt']['diagnostic'];assert d['end_frame']-d['settled_frame']>=512
    q.update(observer_adapter_source_SHA256=H(Path(__file__).read_bytes()),engine_source_SHA256=H(Path(B.__file__).read_bytes()),
        source_scope='Unchanged root engine plus exact controller transformation:512 settled frames, omit four repetitive MMC5 volume/low-period registers to bound output. All DMC control/DAC and expansion status/high writes retained.')
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(q,separators=(',',':'))+'\n');temp.replace(path)
    starts=[r for r in d['registers']if r['kind']=='write'and r['address']==0x4015 and r['value']&16]
    print('CELESTE_DMC_STARTS',len(starts),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
