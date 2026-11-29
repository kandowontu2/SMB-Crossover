"""Stdout-only assembled Prince completed-climb cap checks; no emulator."""

import argparse
import json
from pathlib import Path

import compose_prince_climb_cap_1129 as Cap


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Execute the actual helper CPU admission/geometry matrix')
    args = parser.parse_args()
    rom = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
    raw = rom.read_bytes()
    import compose_prince_fourth_landing_1129 as Landing
    if Cap.H(raw) == Landing.CANDIDATE:
        raw = Landing.inverse(raw)
    parts, proof = Cap.components(raw)
    proof = dict(proof, ROM_SHA256=Cap.H(raw), source_SHA256=Cap.H(Path(Cap.__file__).read_bytes()))
    assert parts[:3] == Cap.Pipe.extract(raw)[0][:3]
    if args.check:
        proof['CPU'] = Cap.check(raw)
    assert rom.read_bytes() == raw
    print('PRINCE_COMPLETED_CLIMB_CAP ' + json.dumps(proof, separators=(',', ':')), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
