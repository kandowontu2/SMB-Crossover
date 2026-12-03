"""Controller-only turtle weapon clipping controls for factored D9 tails.

Keeps the existing physical Main clock, identity, no-cheat and empty-enemy
assertions. A mapped execution witness must reach the primary Legacy entry.
No RAM writes, screenshots, recordings or extra ROM files are permitted.
"""
import argparse
from contextlib import ExitStack
from pathlib import Path
import sys
from unittest.mock import patch

import run_metadata_openings_1202 as Opening
import run_stdout_mesen_1110 as Native
from run_wwf_side_parent_baseline_1203 import PARENT, JOURNAL, append

G = Opening.G
NAMES = ('LEONARDO', 'RAPHAEL', 'MICHELANGELO', 'DONATELLO')


def controller(reference, row):
    assert row['name'] in NAMES and row['raw'] == 19
    text = Opening.controller(reference, row)
    def once(old, new):
        nonlocal text
        assert text.count(old) == 1, ('Unique clipping observer edit', old)
        text = text.replace(old, new, 1)
    once('local function finish(ok,why)', 'local primaryLegacy=0\nlocal function finish(ok,why)')
    once('character=C.name,', 'character=C.name,primary_Legacy_calls=primaryLegacy,')
    once("phases[1]={name='idle48',before=state()}",
        "phases[1]={name='Left32',before=state()};pad=2")
    once("local cost=costs[ticks<48 and'idle'or'right']",
        "local cost=costs[ticks<32 and'idle'or'right']")
    once("if ticks==48 then phases[1].after=state();phases[2]={name='Right16',before=state()};pad=1 end", """if ticks==32 then
   phases[1].after=state();phases[2]={name='LeftAttack12',before=state()};pad=66
  elseif ticks==44 then
   phases[2].after=state();phases[3]={name='Release4',before=state()};pad=0
  elseif ticks==48 then
   phases[3].after=state();phases[4]={name='RightAttack16',before=state()};pad=65
  end""")
    once('if ticks==64 then phases[2].after=state();pad=0 end',
        'if ticks==64 then phases[4].after=state();pad=0 end')
    once("assert(ticks==64 and phases[2].after.x>phases[2].before.x,'Right moves through the empty opening')",
        "assert(ticks==64 and primaryLegacy>0 and phases[1].after.x<phases[1].before.x,'Natural turtle attacks reach mapped primary Legacy')")
    once("emu.setInput({right=pad&1~=0,down=pad&4~=0,start=pad&16~=0,select=pad&32~=0},0)",
        "emu.setInput({right=pad&1~=0,left=pad&2~=0,down=pad&4~=0,start=pad&16~=0,select=pad&32~=0,b=pad&64~=0},0)")
    once('local function frames(n)', """emu.addMemoryCallback(guarded(function()
 if not started or not live or not live.observe then return end
 local q=emu.convertAddress(0xae1b)
 if q and q.memType==emu.memType.nesPrgRom and q.address==89*8192+0xe1b then
  primaryLegacy=primaryLegacy+1
 end
end),emu.callbackType.exec,0xae1b)
local function frames(n)""")
    once('Natural roster empty64-Main profile', 'Natural turtle left-edge weapon clipping64-Main control')
    once('naturally zero enemies, idle48 then Right16.',
        'naturally zero enemies, Left32/Left+B12/release4/Right+B16. Mapped primary Legacy execution required; cost buckets are first32 versus last32.')
    G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--component')
    parser.add_argument('--proof', type=Path)
    parser.add_argument('--downloads', action='store_true')
    parser.add_argument('names', nargs='+', choices=NAMES)
    args = parser.parse_args()
    if args.baseline:
        assert not (args.component or args.proof or args.downloads)
        raw = G.Current.Cadence.Previous.Timing.ROM.read_bytes()
        assert G.H(raw) == PARENT
        image = raw
    else:
        assert args.component and args.proof
        raw, image = G.prepare(args.component, args.proof, args.downloads)
    append('tmnt_clip_begin', baseline=args.baseline, Downloads=args.downloads,
        parent_SHA256=G.H(raw), image_SHA256=G.H(image), characters=args.names,
        proof=str(args.proof) if args.proof else None,
        proof_SHA256=G.H(args.proof.read_bytes()) if args.proof else None,
        sources={str(Path(m.__file__).resolve().relative_to(G.Current.Cadence.Previous.Timing.R)).replace('\\', '/'):
            G.H(Path(m.__file__).read_bytes()) for m in (sys.modules[__name__], Opening)})
    original = Native.run
    count = 0
    def observed(*a, **kw):
        nonlocal count
        result = original(*a, **kw)
        count += 1
        append('tmnt_clip_result', index=count, ROM_SHA256=a[3], launch_path=str(a[1]),
            passed=result['passed'], script_SHA256=result['script_SHA256'],
            receipt_SHA256=result['receipt_SHA256'], receipt=result['receipt'],
            outputs_written=result['outputs_written'], images=len(result['images']))
        return result
    aliases = [m for m in tuple(sys.modules.values()) if m is not None and getattr(m, 'run', None) is original]
    try:
        with ExitStack() as scopes:
            for module in aliases:
                scopes.enter_context(patch.object(module, 'run', observed))
            scopes.enter_context(patch.object(G.Compare.Cadence, 'controller', controller))
            if args.baseline or args.downloads:
                Opening.installed(raw, args.names)
            else:
                G.Compare.native(raw, image, args.names,
                    observer_reference=G.Current.current_observer_image, include_baseline=False)
        assert count == len(args.names)
        append('tmnt_clip_end', passed=True, native_results=count)
    except BaseException as error:
        append('tmnt_clip_end', passed=False, native_results=count, error=repr(error))
        raise


if __name__ == '__main__':
    main()
