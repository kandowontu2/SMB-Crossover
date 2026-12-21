"""Qualified bundle only: same-name Downloads install and nine actual launches."""
from pathlib import Path
from hashlib import sha256
import argparse,json
from qualify_cf_history_cursor_1215 import adapt
import install_shared_chr_nightly_1221 as Prior
import compose_lives_next_1221 as Component


def run(out):
    install=adapt(Prior,Prior.run,[
        ('shared-chr-deadline-qualification-1221.json','lives-next-qualification-1221.json'),
        ('shared-chr-lives-1221.json','lives-next-native-1221.json'),
        ('shared-chr-nightly-delivery-1221.json','lives-next-delivery-1221.json'),
        ('SHARED_CHR_NIGHTLY_INSTALLED','LIVES_NEXT_NIGHTLY_INSTALLED'),
        ("('MINI MARIO','PRINCE PERSIA','BURNS')",
         "('MINI MARIO','PRINCE PERSIA','BURNS','SMITH','IRON','BEANS','MEGA MAN','SAMUS ARAN','LINK')"),
        ('private505 character and576 BGM inputs. Loading research excluded; full goal remains open.',
         'private12 character entries,three Prince starts and576 BGM inputs. Cooperative loading and unqualified Elias child excluded; full goal remains open.')])
    install.__globals__['Component']=Component
    install(out)
    path=out/'receipt.json';q=json.loads(path.read_bytes())
    q['adapter_source_SHA256']=sha256(Path(__file__).read_bytes()).hexdigest()
    data=(json.dumps(q,indent=2)+'\n').encode();path.write_bytes(data)
    (Prior.ROOT/'docs/qa/lives-next-delivery-1221.json').write_bytes(data)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
