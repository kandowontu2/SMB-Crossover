"""Private32-byte FIFO with a Mode1-only NMI loan; never installs a ROM."""
from unittest.mock import patch
import study_jay_fifo32_current_1215 as parent
import study_jay_typed_nmi_bridge_v3_1215 as bridge

reference=parent.reference


def compose(raw):
    with patch.object(parent.joined,'bridge',bridge):return parent.compose(raw)


def inverse(image,raw):
    with patch.object(parent.joined,'bridge',bridge):return parent.inverse(image,raw)
