"""Current opening comparisons, including Getsu's real Start owner transfer.

The menu inventory describes Getsu as Simon/raw5 with alternate4. Starting
gameplay materializes his dedicated raw42 profile. Keep the original menu
identity and every alternate/cadence/gameplay assertion; expect42 and the
retired CV3 active selector0 only in OperMode1. Vic Viper uses16idle+16right
updates so intended autoscroll stays inside the naturally empty opening.
All other controllers are returned byte-exact.
"""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_collision_metadata_1202 as C
import run_shared_source_candidate_1202 as G
from run_wwf_pose_current_1130 import installed

BASE_CONTROLLER = G.Compare.Cadence.controller


def controller(reference, row):
    text = BASE_CONTROLLER(reference, row)
    if row['name'] == 'VIC VIPER':
        for old, new in (('ticks<48', 'ticks<16'), ('ticks==48', 'ticks==16'),
                ('ticks<64', 'ticks<32'), ('ticks==64', 'ticks==32'),
                ('ticks>=64', 'ticks>=32'), ('idle48', 'idle16'),
                ('64 actual Main completions', '32 actual Main completions'),
                ('empty64-Main', 'empty32-Main')):
            assert old in text, old
            text = text.replace(old, new)
        G.Current.Cadence.Previous.LuaRuntime().compile(text)
        return text
    if row['name'] != 'GETSU FUMA':
        return text
    assert (row['slot'], row['cycle'], row['raw']) == (5, 4, 5)
    assert row['variants'] == {'Cv3ActiveVariant': 3, 'Cv3Variant': 4}
    at = 16 + 29*8192 + (0xb97c & 8191)
    transfer = bytes.fromhex('0848e005d00cade75fc904d005a92a8d026068284c6fb4')
    assert reference[at:at+len(transfer)] == transfer, 'Actual slot5/alternate4 Start materialization'
    import check_shared_callback_joint_1130 as J
    assert J.W.address(J.W.Symbols.bundle(), 'OperMode') == 0x771
    old = " assert(r(0x6002)==C.raw,'Native selected character owner')"
    assert text.count(old) == 1
    new = """ local expectedOwner=r(0x771)==1 and 42 or C.raw
 assert(r(0x6002)==expectedOwner,'Native selected character owner after actual Start transfer')"""
    text = text.replace(old, new, 1)
    old = " for _,v in ipairs(C.checks)do assert(r(v.address)==v.value,'Native selected alternate')end"
    new = """ for _,v in ipairs(C.checks)do
  local expected=v.value
  if r(0x771)==1 and v.address==0x5eaf then expected=0 end
  assert(r(v.address)==expected,'Native selected alternate after actual Start retirement')
 end"""
    assert text.count(old) == 1
    text = text.replace(old, new, 1)
    G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--proof', type=Path)
    parser.add_argument('--downloads', action='store_true')
    parser.add_argument('--trial-only', action='store_true')
    parser.add_argument('characters', nargs='+', type=str.upper)
    args = parser.parse_args()
    if args.baseline:
        assert not (args.proof or args.downloads or args.trial_only)
        raw = G.Current.Cadence.Previous.Timing.ROM.read_bytes()
        assert G.H(raw) == C.CURRENT_PARENT
        image = raw
    else:
        assert args.proof
        raw, image = G.prepare(C.__name__, args.proof, args.downloads)
    base = G.Current.Cadence.Previous
    original_run = base.run
    def observe(*a, **k):
        result = original_run(*a, **k)
        if not result['passed']:
            print('OPENING_FAILURE ' + json.dumps(dict(receipt=result['receipt'],
                receipt_SHA256=result['receipt_SHA256'], script_SHA256=result['script_SHA256']),
                separators=(',', ':')), flush=True)
        return result
    with patch.object(G.Compare.Cadence, 'controller', controller), patch.object(base, 'run', observe):
        if args.baseline or args.downloads:
            return installed(raw, args.characters)
        return G.Compare.native(raw, image, args.characters,
            observer_reference=G.Current.current_observer_image,
            include_baseline=not args.trial_only)


if __name__ == '__main__':
    main()
