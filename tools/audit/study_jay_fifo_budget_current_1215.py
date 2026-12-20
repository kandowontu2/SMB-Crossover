"""Private 88-output scheduling control in the same native owned spans."""
from functools import lru_cache
from unittest.mock import patch
import study_jay_fifo_current_1215 as joined
import study_jay_kernel_space_1215 as base

ORIGINAL_REFERENCE=joined.reference
OUTPUT_QUOTA=88


@lru_cache(None)
def reference():
    assert base.MAIN.count(' lda #98\n')==1
    text=base.MAIN.replace(' lda #98\n',f' lda #{OUTPUT_QUOTA}\n',1)
    ORIGINAL_REFERENCE.cache_clear()
    try:
        with patch.object(base,'MAIN',text):return ORIGINAL_REFERENCE()
    finally:ORIGINAL_REFERENCE.cache_clear()


def compose(raw):
    with patch.object(joined,'reference',reference):return joined.compose(raw)


def inverse(image,parent):
    with patch.object(joined,'reference',reference):return joined.inverse(image,parent)
