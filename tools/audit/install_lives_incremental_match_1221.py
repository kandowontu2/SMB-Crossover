"""Reuse the qualified Downloads launch/rollback procedure for the final bundle."""
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256
import argparse,json
from qualify_cf_history_cursor_1215 import adapt
import install_shared_chr_nightly_1221 as Prior
import compose_lives_incremental_match_1221 as Component


def run(out):
    install=adapt(Prior,Prior.run,[
        ('shared-chr-deadline-qualification-1221.json','lives-incremental-match-qualification-1221.json'),
        ('shared-chr-lives-1221.json','lives-incremental-match-controls-1221.json'),
        ('shared-chr-nightly-delivery-1221.json','lives-incremental-match-delivery-1221.json'),
        ('SHARED_CHR_NIGHTLY_INSTALLED','LIVES_INCREMENTAL_NIGHTLY_INSTALLED'),
        ('private505 character and576 BGM inputs. Loading research excluded; full goal remains open.',
         'final576 BGM inputs and three faster Prince starts. Cooperative loading excluded; full goal remains open.')])
    install.__globals__['Component']=Component
    install(out)
    path=out/'receipt.json';q=json.loads(path.read_bytes())
    q['adapter_source_SHA256']=sha256(Path(__file__).read_bytes()).hexdigest()
    blob=(json.dumps(q,indent=2)+'\n').encode();path.write_bytes(blob)
    (Prior.ROOT/'docs/qa/lives-incremental-match-delivery-1221.json').write_bytes(blob)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
