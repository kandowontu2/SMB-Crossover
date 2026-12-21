"""Private95/96-output trials; retain64-byte transport and native DMA."""
from functools import lru_cache
from types import SimpleNamespace
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import study_jay_context_smc16_1221 as Parent

PARENT_SHA='f593b314981a26555ca4d55b955de089feea69eefd8db31d0832e9db4bb57b38'
ORIGINAL_REFERENCE=Parent.reference.__wrapped__
ORIGINAL_ASSEMBLE=Parent.ORIGINAL_ASSEMBLE

@lru_cache(None)
def reference(budget=96):
    assert budget in(95,96)
    assert sha256(Path(Parent.__file__).read_bytes()).hexdigest()==PARENT_SHA
    def assembly(text,*a,**kw):
        before='DecodePass:\n lda #92\n sta ReloadQuota+1'
        if before in text:
            assert text.count(before)==1;text=text.replace(before,f'DecodePass:\n lda #{budget}\n sta ReloadQuota+1')
        return ORIGINAL_ASSEMBLE(text,*a,**kw)
    with patch.object(Parent,'ORIGINAL_ASSEMBLE',assembly):return ORIGINAL_REFERENCE()

def compose(raw,budget=96):
    with patch.object(Parent,'reference',lambda:reference(budget)):return Parent.compose(raw)

def inverse(image,raw,budget=96):
    with patch.object(Parent,'reference',lambda:reference(budget)):return Parent.inverse(image,raw)

def for_budget(budget):
    assert budget in(95,96)
    return SimpleNamespace(Parent=Parent,__file__=__file__,reference=lambda:reference(budget),
        compose=lambda raw:compose(raw,budget),inverse=lambda image,raw:inverse(image,raw,budget))
