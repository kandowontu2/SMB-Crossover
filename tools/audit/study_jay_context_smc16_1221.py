"""Private16-byte SMC span child under the typed NextBank=1 proof.

Preserve016A/016C/016D/0179. No DMA change or removed verification pass.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import study_jay_context_quota92_1221 as Parent

PARENT_SHA='7272f8605b97396cf15f8bcd46d93fa9881e56050437a8fe594c760f36a41fcc'
ORIGINAL_REFERENCE=Parent.reference.__wrapped__
ORIGINAL_ASSEMBLE=Parent.ORIGINAL_ASSEMBLE

def assembly(text,*args,**kwargs):
    if ' ldx #23\nSaveSmc:'in text:
        for before,after in(
            (' ldx #23\nSaveSmc:',' ldx #15\nSaveSmc:'),
            (' lda $0162,x',' lda $016a,x'),
            (' ldx #23\nLoadSmc:',' ldx #15\nLoadSmc:'),
            (' sta $0162,x',' sta $016a,x')):
            assert text.count(before)==1,before;text=text.replace(before,after)
    return ORIGINAL_ASSEMBLE(text,*args,**kwargs)

@lru_cache(None)
def reference():
    assert sha256(Path(Parent.__file__).read_bytes()).hexdigest()==PARENT_SHA
    with patch.object(Parent,'ORIGINAL_ASSEMBLE',assembly):return ORIGINAL_REFERENCE()

def compose(raw):
    with patch.object(Parent,'reference',reference):return Parent.compose(raw)

def inverse(image,raw):
    with patch.object(Parent,'reference',reference):return Parent.inverse(image,raw)
