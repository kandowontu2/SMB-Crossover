"""Zero-growth BG64/88 source child; no frozen file edits or installer."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from unittest.mock import patch
import argparse,json
import study_jay_bg11_current_1215 as Parent
import study_jay_kernel_space_1215 as K

H=lambda b:sha256(b).hexdigest()
PARENT_SOURCE='72ffcecf5d390c17dff7340afd076a9713367a259e689a39b885ab101ee2c9c1'
BG_SOURCE='6a18e99f7fa29a225d9bd347faf9241cda169e14fe7ea58361f444f960eb7413'
ORIGINAL_REFERENCE=Parent.reference.__wrapped__


@lru_cache(None)
def reference():
    assert H(Path(Parent.__file__).read_bytes())==PARENT_SOURCE
    assert H(Path(Parent.bg.__file__).read_bytes())==BG_SOURCE
    main,context=K.MAIN,K.CONTEXT
    old='ReloadQuota:\n lda #225\n sta $bfc3\n jsr Yield'
    assert main.count(old)==1
    main=main.replace(old,' jsr Yield')
    old='Yield:\n php\n pha\n txa\n pha\n tya\n pha\n ldy #0'
    new='Yield:\n php\n pha\n txa\n pha\n tya\n pha\nReloadQuota:\n lda #225\n sta $bfc3\n ldy #0'
    assert context.count(old)==1
    context=context.replace(old,new)
    with patch.object(K,'MAIN',main),patch.object(K,'CONTEXT',context):
        return ORIGINAL_REFERENCE()


def compose(raw):
    with patch.object(Parent,'reference',reference):return Parent.compose(raw)


def inverse(image,raw):
    with patch.object(Parent,'reference',reference):return Parent.inverse(image,raw)


def layout(output):
    raw=K.P.Inputs.S.T.ROM.read_bytes();image=compose(raw);_,_,info=reference()
    assert info['fit']['header_used']==1280 and inverse(image,raw)==raw
    q=dict(passed=True,layout_only=True,source_only=True,installable=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        frozen_BG64_source_SHA256=PARENT_SOURCE,frozen_BG11_source_SHA256=BG_SOURCE,
        header_used=1280,packet_used=10043,packet_spare=5,inverse_exact=True,
        output_budget=88,quantum=64,ReloadQuota=info['labels']['ReloadQuota'],
        change='Move existing5B ReloadQuota setter after saved P/A/X/Y in cold Yield; same per-Main bound, no added waits or controller reads.',
        return_scope='Quota A/NZ are dead before typed Direct/PutByte continuations; C/V and saved incoming registers are retained.',
        IRQ_scope='Normal NMI gates on Sprite0HitDetect; IRQ handler is not a no-op. Lag-NMI arm on DisableScreenFlag0 still requires native no-busy/timing qualification.')
    output.mkdir(parents=True,exist_ok=True);path=output/'receipt.json'
    old=json.loads(path.read_bytes())if path.exists()else{};old['BG64_quota_reset']=q
    path.write_text(json.dumps(old,separators=(',',':'))+'\n')
    print('JAY_QUOTA_RESET_LAYOUT',H(image),1280,flush=True)
    return q


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);args=ap.parse_args()
    layout(args.output)
