"""Attribute current Sonic Main with the current eight-bank music cache.

Genuine menu/Start and complete source instructions; no emulator, ROM output,
old snapshot recipe or historical scene extraction.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import study_cf_main_hot_lag_1214 as Cache
Main = Cache.Main
H = lambda data: sha256(data).hexdigest()


def run(output):
    raw = Main.T.ROM.read_bytes()
    result = dict(current_SHA256=H(raw), passed=False, source_only=True,
        source_SHA256=H(Path(__file__).read_bytes()), Mesen=False, ROM_files=0,
        initialized_current8bank_music=Cache.boot_banks(raw)[1], rows=[])
    path = output / 'receipt.json'; combined = json.loads(path.read_bytes())
    with Main.T.context(), patch.object(Main.T.W, 'ControllerBus', Cache.Bus64), \
            patch.object(Main.T.B.Profile, 'normal_nmi', Cache.normal_nmi):
        for name in ('SONIC', 'SUPER SONIC'):
            m = Main.T.Q.P.start(raw, name)
            for _ in range(4): Main.T.B.main_step(m, 0, Main.Calls())
            for phase, pad, warm in (('idle', 0, 0), ('walk', 1, 4), ('B+A', 192, 4)):
                for _ in range(warm): Main.T.B.main_step(m, pad, Main.Calls())
                trace = Main.Calls(); main, nmi = Main.T.B.main_step(m, pad, trace)
                row = dict(name=name, phase=phase, Main=main, NMI=nmi,
                    minimum_SP=trace.minimum, banks=dict(trace.banks),
                    top_regions=[dict(tag=tag, PC=hex(pc), cycles=count)
                        for (tag, pc), count in trace.regions.most_common(30)],
                    completed=Main.summary(trace.closed, 40), elided=Main.summary(trace.elided, 30),
                    far=[dict(tag=tag, PC=hex(pc), calls=count)
                        for (tag, pc), count in trace.far.most_common(40)])
                result['rows'].append(row)
                print('SONIC_CURRENT_MAIN ' + json.dumps(row), flush=True)
    result.update(passed=True, scope='Actual current cold archive/music, genuine menu/Start and bounded ordinary Main calls. Exact CPU instruction attribution excludes physical DMA/scanline IRQ cadence; no native observation or snapshot modification.')
    combined['Sonic_current_Main_profile_1214'] = result
    path.write_text(json.dumps(combined, indent=2) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--output', type=Path, required=True)
    run(ap.parse_args().output)
