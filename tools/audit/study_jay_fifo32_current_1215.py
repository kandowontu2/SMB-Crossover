"""Private 32-byte NMI budget control; no delivery qualification."""
from functools import lru_cache,partial
from unittest.mock import patch
import study_jay_fifo_current_1215 as joined
import study_jay_kernel_early_1215 as early

ORIGINAL_REFERENCE=joined.reference
ORIGINAL_PROGRAM=early.program


@lru_cache(None)
def reference():
    ORIGINAL_REFERENCE.cache_clear()
    try:
        with patch.object(early,'program',partial(ORIGINAL_PROGRAM,quantum=32)):
            return ORIGINAL_REFERENCE()
    finally:ORIGINAL_REFERENCE.cache_clear()


def compose(raw):
    with patch.object(joined,'reference',reference):return joined.compose(raw)


def inverse(image,parent):
    with patch.object(joined,'reference',reference):return joined.inverse(image,parent)
