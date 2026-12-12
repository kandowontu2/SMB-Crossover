"""Fresh installed-byte dispatch audit; stdout only, no ROM or emulator output.

Reuses the real cold/menu/Start source fixture and actual normal NMI entry.
Classifies typed routes omitted by the 1203 inventory. Explicit cue selection
is a source API test; no controller-earned event or full soundtrack claim.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import audit_current_character_music_1203 as A

EXTRA = ('S2HostNmiTick','S2AudioTick','RdaAudioTick','RdsNmiGate',
         'WfAudio_E4DE','WfAudio_E249')


class RouteCPU(A.RouteCPU):
    def step(self):
        m = self.memory
        if getattr(m, 'music_audit_enabled', False) and getattr(self, 'music_active', False):
            if A.T.point(self) == (0xff, 0xf0d8):
                m.music_entries['NativeSMBShared'] += 1
        return super().step()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--names', nargs='+', default=['SONIC','HULK HOGAN','ROGUE DAWN','SMB2 MARIO','DONKEY KONG'])
    args = p.parse_args()
    path = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
    raw = path.read_bytes()
    print('CURRENT_MUSIC_ROM ' + sha256(raw).hexdigest(), flush=True)
    with A.T.context(), patch.object(A, 'WATCH', A.WATCH + EXTRA), \
         patch.object(A.T.N, 'NesMPU', RouteCPU), patch.object(A.T.Q.P.O.UI.F, 'NesMPU', RouteCPU):
        for name in args.names:
            row = A.actual_route(raw, name)
            print('CURRENT_MUSIC_ROUTE ' + json.dumps(row, separators=(',', ':')), flush=True)
    assert path.read_bytes() == raw, 'Installed ROM advanced during audit; rerun for new hash'


if __name__ == '__main__':
    main()
