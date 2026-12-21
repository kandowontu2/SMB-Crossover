"""Named root-queue controls with one bounded aggregate and no PNG files."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from hashlib import sha256
import argparse,importlib,json
import probe_lives_shared_controls_1221 as Controls


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component');p.add_argument('--baseline',type=Path)
    p.add_argument('--names',default='MARIO|MINI MARIO|PRINCE PERSIA|BURNS|MR GIMMICK|ZELDA II LINK|OCTOPUS')
    a=p.parse_args();module=importlib.import_module(a.component)if a.component else SimpleNamespace(compose=lambda raw:raw)
    names=tuple(a.names.split('|'));assert names and len(set(names))==len(names)
    with patch.object(Controls,'NAMES',names):q=Controls.run(a.output,module,a.baseline)
    q['selector_source_SHA256']=sha256(Path(__file__).read_bytes()).hexdigest()
    (a.output/'receipt.json').write_text(json.dumps(q,indent=2)+'\n')
