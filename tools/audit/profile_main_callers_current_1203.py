"""Read-only native costs separated by normal and catch-up Main callers.

Controller-only, no state injection/captures. Root runs this through the
existing bounded two-file Mesen queue; results remain on stdout.
"""
from contextlib import ExitStack
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

import run_metadata_openings_1202 as Opening
import run_stdout_mesen_1110 as Native

G = Opening.G
PARENT = 'daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'
BASE = Opening.controller


def controller(raw, row):
    text = BASE(raw, row)
    def once(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new, 1)
    once('local function finish(ok,why)',
        "local callers={normal={calls=0,cycles=0,minimum=1e12,maximum=0},catchup={calls=0,cycles=0,minimum=1e12,maximum=0}}\nlocal function finish(ok,why)")
    once('inclusive_Main_costs=costs,', 'Main_caller_costs=callers,inclusive_Main_costs=costs,')
    once("assert(elapsed>=0,'Monotonic native CPU clock');", """assert(elapsed>=0,'Monotonic native CPU clock');
  local c=callers[observed.ret==0x82be and'normal'or'catchup']
  assert(observed.ret==0x82be or observed.ret==0x82d0,'Known literal Main caller')
  c.calls=c.calls+1;c.cycles=c.cycles+elapsed
  c.minimum=math.min(c.minimum,elapsed);c.maximum=math.max(c.maximum,elapsed)
  """)
    G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='+', type=str.upper)
    args = parser.parse_args()
    raw = G.Current.Cadence.Previous.Timing.ROM.read_bytes()
    assert sha256(raw).hexdigest() == PARENT
    original = Native.run
    def observed(*a, **kw):
        result = original(*a, **kw)
        assert result['passed'] and not result['outputs_written'] and not result['images']
        row = result['receipt']
        assert row['ROM_SHA256'] == PARENT
        assert sum(r['calls'] for r in row['Main_caller_costs'].values()) == row['measured_Main']
        print('MAIN_CALLER_PROFILE '+json.dumps(dict(character=row['character'],
            ROM_SHA256=PARENT, receipt_SHA256=result['receipt_SHA256'],
            script_SHA256=result['script_SHA256'], callers=row['Main_caller_costs'],
            inclusive_video_frames=row['inclusive_video_frames'],
            native_lag_NMI=row['native_lag_NMI'], measured_Main=row['measured_Main'],
            source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest()), separators=(',', ':')), flush=True)
        return result
    aliases = [m for m in tuple(sys.modules.values()) if m is not None and getattr(m, 'run', None) is original]
    with ExitStack() as scopes:
        for module in aliases:
            scopes.enter_context(patch.object(module, 'run', observed))
        scopes.enter_context(patch.object(G.Compare.Cadence, 'controller', controller))
        # The original runner's summary is redundant with the bound receipt.
        scopes.enter_context(patch.object(sys.modules[Opening.installed.__module__], 'print', lambda *a, **kw: None, create=True))
        Opening.installed(raw, args.names)


if __name__ == '__main__':
    main()
