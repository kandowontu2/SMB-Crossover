"""Install the private-native-qualified scan update with the frozen installer.

Only the component and two retained proof paths differ. Its exact binding,
byte, patch-guard, ownership and direct replacement checks remain unchanged.
"""
from unittest.mock import patch

import compose_shared_wwf_scan_current_1203 as C
import install_ff_window_current_1203 as Installer


if __name__=='__main__':
 with patch.object(Installer,'C',C),\
  patch.object(Installer,'PROOF',Installer.ROOT/'docs/qa/shared-wwf-scan-current-source-1203.json'),\
  patch.object(Installer,'QA',Installer.ROOT/'docs/qa/shared-wwf-scan-current-native-1203.json'):
  Installer.main()
