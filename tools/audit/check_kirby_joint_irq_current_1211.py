"""Final typed-voice epoch IRQ gate; preserves the sealed70f receipt/source."""
import argparse
import json
from pathlib import Path
import sys
import traceback

import check_kirby_joint_irq_1211 as K

C,ROOT=K.C,K.ROOT
OUT=ROOT/'build/kirby-joint-irq-current-1211/receipt.json'
CANDIDATE='709e8aa39958852f7a8d52735baea0e33d2b43c77bb8a4e53ff056462774d0eb'
PRIOR='cbaf5a94e52cf7a086c8b4344ec1722b49f0f74cfe4756a587c0128b8f5b0434'


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('all','KIRBY','META KNIGHT','SMB3 MARIO','SMB3 BOWSER'),default='all')
    args=ap.parse_args()
    extras={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())for p in(__file__,C.Voices.__file__)}
    assert C.H(Path(C.__file__).read_bytes())=='5826b6480a599cad5d33f38cbddad6b173d5fc1f8516ca6c60f928ff4370941e'
    assert C.H(Path(C.Voices.__file__).read_bytes())=='eae8df3403777cabebdd885dbe2c689ed79db7895b3da37f09b553977822ece3'
    assert C.H(C.compose(C.parent()))==CANDIDATE
    argv=sys.argv
    try:
        sys.argv=[str(K.__file__),'--output',str(OUT),'--stage',args.stage]
        K.main()
        q=json.loads(OUT.read_bytes());assert q['passed']and q['candidate_SHA256']==CANDIDATE
        q['bindings'].update(extras)
        for name,digest in q['bindings'].items():assert C.H((ROOT/name).read_bytes())==digest,('Final voice IRQ binding changed',name)
        q['prior_sealed_coverage']=dict(SHA256=PRIOR,candidate_prefix='70f25376',current_qualification=False,unchanged=True)
        q['typed_voice_helper_bound']=extras[Path(C.Voices.__file__).resolve().relative_to(ROOT).as_posix()]
        q['scope']='Actual source-CPU IRQ/resumed-NMI semantics on the final typed-voice image. Physical DMC/DMA progression, nested-NMI/timing and native acceptance remain root-owned.'
        q['writer_stopped']=q['complete']
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('CURRENT_IRQ_RECEIPT '+C.H(OUT.read_bytes()),flush=True)
    except Exception as error:
        if OUT.exists():
            q=json.loads(OUT.read_bytes());q['passed']=False;q['complete']=False;q['writer_stopped']=False
            q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
            OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        raise
    finally:sys.argv=argv


if __name__=='__main__':main()
