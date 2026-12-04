"""Install the exact source/private-native qualified selector, without backups."""
from unittest.mock import patch

import compose_shared_metroid_mask_selector_v2_1203 as C
import install_ff_window_current_1203 as Installer


if __name__ == '__main__':
    with patch.object(Installer, 'C', C), \
            patch.object(Installer, 'PROOF', C.ROOT / 'docs/qa/metroid-mask-selector-source-1203.json'), \
            patch.object(Installer, 'QA', C.ROOT / 'docs/qa/metroid-mask-selector-native-1203.json'):
        Installer.main()
