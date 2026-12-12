"""Measure the delivered compressed-score route before changing it."""
import json
from pathlib import Path
from unittest.mock import patch

import run_darkwing_music_baselines_native_1211 as Prior

OUT = Prior.ROOT / 'build/ryu-music-baselines-native-1211/receipt.json'
PIN = 'c3baa9a4dca418dd47deede61682484ad99a563925013885f3aa304f12fda260'
NAMES = ('RYU HAYABUSA', 'THOMAS')


def main():
    try:
        with patch.multiple(Prior, OUT=OUT, PIN=PIN, NAMES=NAMES):
            Prior.main()
    finally:
        if OUT.exists():
            q = json.loads(OUT.read_bytes())
            q['scope'] = 'Two controller starts on the delivered compressed Ninja Gaiden score. Each measures 64 Main updates.'
            q['adapter_SHA256'] = Prior.H(Path(__file__).read_bytes())
            OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
