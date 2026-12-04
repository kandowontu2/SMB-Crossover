"""Install the exact source/private-native qualified frame cache, without backups."""
from unittest.mock import patch

import compose_shared_ff_frame_cache_1203 as C
import install_ff_window_current_1203 as Installer


if __name__ == '__main__':
    with patch.object(Installer, 'C', C), \
            patch.object(Installer, 'PROOF', C.ROOT / 'docs/qa/shared-ff-frame-cache-source-1203.json'), \
            patch.object(Installer, 'QA', C.ROOT / 'docs/qa/shared-ff-frame-cache-native-1203.json'):
        Installer.main()
