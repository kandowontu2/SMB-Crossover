"""Install the sealed512B child and verify actual same-name Downloads launches.

Uses the established in-memory rollback/queue/capture guard. No backup, patch,
release or Drive upload is created. Root alone executes this installer.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
from qualify_cf_history_cursor_1215 import adapt
import install_shared_chr_nightly_1221 as Prior
import component_music_shared_fetch_1221 as Component

NAMES=('MINI MARIO','BURNS','GRANT','CELESTE MARIO','JAY MCCRAY','STEVE HERMANN','GB PIT')


def run(out):
    install=adapt(Prior,Prior.run,[
        ('shared-chr-deadline-qualification-1221.json','music-shared-fetch-nightly-qualification-1221.json'),
        ('shared-chr-lives-1221.json','music-shared-fetch-native-1221.json'),
        ('shared-chr-nightly-delivery-1221.json','music-shared-fetch-nightly-delivery-1221.json'),
        ('SHARED_CHR_NIGHTLY_INSTALLED','MUSIC_SHARED_FETCH_NIGHTLY_INSTALLED'),
        ("('MINI MARIO','PRINCE PERSIA','BURNS')",repr(NAMES)),
        ("boot['boot']['first_visible']<=5 and boot['boot']['title_ready']<=427",
         "0<=boot['boot']['first_visible']<=5 and 0<=boot['boot']['title_ready']<=427"),
        ('Actual Downloads cold boot and three lives-to-stage controls; private505 character and576 BGM inputs. Loading research excluded; full goal remains open.',
         'Actual same-name Downloads cold boot and seven lives-to-stage controls exactly match the private child; fresh17-character and576-BGM controls. Parent505-menu proof retains its original image scope. Only the512B shared-fetch source packet changed; cooperative/DMA/staging experiments excluded. Full loading/exit/stage-lag goal remains open.')])
    install.__globals__['Component']=Component
    install(out)
    path=out/'receipt.json';result=json.loads(path.read_bytes())
    assert result['passed'] is True and result['installed_SHA256']==Component.CHILD
    assert set(result['native_controls'])==set(NAMES)
    result['adapter_source_SHA256']=sha256(Path(__file__).read_bytes()).hexdigest()
    result['source_packet_bytes']=512
    result['full_goal_complete']=False
    data=(json.dumps(result,indent=2)+'\n').encode();path.write_bytes(data)
    (Prior.ROOT/'docs/qa/music-shared-fetch-nightly-delivery-1221.json').write_bytes(data)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
