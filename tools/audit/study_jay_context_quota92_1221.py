"""Private zero-growth quota92 trial over the shortened context/Y reader."""
from functools import lru_cache
from unittest.mock import patch
import study_jay_context_smc_span_1221 as Parent

ORIGINAL_REFERENCE=Parent.reference.__wrapped__
ORIGINAL_ASSEMBLE=Parent.ORIGINAL_ASSEMBLE


def assembly(text,*args,**kwargs):
    before='DecodePass:\n lda #88\n sta ReloadQuota+1'
    if before in text:
        assert text.count(before)==1
        text=text.replace(before,'DecodePass:\n lda #92\n sta ReloadQuota+1')
    return ORIGINAL_ASSEMBLE(text,*args,**kwargs)


@lru_cache(None)
def reference():
    with patch.object(Parent,'ORIGINAL_ASSEMBLE',assembly):return ORIGINAL_REFERENCE()


def compose(raw):
    with patch.object(Parent,'reference',reference):return Parent.compose(raw)


def inverse(image,raw):
    with patch.object(Parent,'reference',reference):return Parent.inverse(image,raw)
