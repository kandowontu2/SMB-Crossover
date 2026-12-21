"""Private marker4 loader with the menu-fast source-qualified bridge."""
from unittest.mock import patch
import study_jay_mount_marker4_1215 as Parent
import study_jay_bg11_current_1215 as BG
import study_jay_typed_nmi_bridge_v4_1215 as Bridge

reference=Parent.reference


def compose(raw):
    with patch.object(BG,'bridge',Bridge):return Parent.compose(raw)


def inverse(image,raw):
    with patch.object(BG,'bridge',Bridge):return Parent.inverse(image,raw)
