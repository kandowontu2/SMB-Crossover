"""Install the source/private-native-qualified joint routing update directly.

Reuse the frozen installer with all binding, inverse, ownership and patch
checks intact. No backups, patches, releases or candidate publishing.
"""
from unittest.mock import patch

import compose_shared_routes_current_1203 as C
import install_ff_window_current_1203 as Installer


if __name__ == '__main__':
    with patch.object(Installer, 'C', C), \
         patch.object(Installer, 'PROOF', Installer.ROOT / 'docs/qa/shared-routes-current-source-1203.json'), \
         patch.object(Installer, 'QA', Installer.ROOT / 'docs/qa/shared-routes-current-native-1203.json'):
        Installer.main()
