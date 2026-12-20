"""Private64-byte BG-only transport and88-output quanta with Mode1 NMI gate.

No installation: the header-local BG mapping and combined lifecycle/native
qualification remain separate. The generic CHR publisher is unchanged.
"""
from functools import lru_cache
from unittest.mock import patch
import study_jay_bg11_fifo_1215 as bg
import study_jay_kernel_space_1215 as base
import study_jay_typed_nmi_bridge_v3_1215 as bridge


@lru_cache(None)
def reference():
    assert base.MAIN.count(' lda #98\n')==1
    with patch.object(base,'MAIN',base.MAIN.replace(' lda #98\n',' lda #88\n',1)):
        return bg.reference(64)


def compose(raw):
    with patch.object(bg.Joined,'reference',reference),patch.object(bg.Joined,'bridge',bridge):
        return bg.Joined.compose(raw)


def inverse(image,raw):
    with patch.object(bg.Joined,'reference',reference),patch.object(bg.Joined,'bridge',bridge):
        return bg.Joined.inverse(image,raw)
