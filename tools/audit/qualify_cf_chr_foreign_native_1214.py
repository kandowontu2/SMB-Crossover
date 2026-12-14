"""Native CF repair controls and target-page read counters; no captures."""
import json
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import compose_cf_chr_repair_1214 as Repair

WATCH = '''qm={target_reads=0,settled_target_reads=0,old_CF_atlas_reads=0,protected_FF_reads=0,pages={}}
for physical=935,968 do
 local page=physical
emu.addMemoryCallback(guarded(function(address)
 qm.target_reads=qm.target_reads+1
 qm.pages[tostring(page)]=(qm.pages[tostring(page)]or 0)+1
 if menuDone and active()and settled>=4 then
  if page<959 then qm.settled_target_reads=qm.settled_target_reads+1
  else qm.old_CF_atlas_reads=qm.old_CF_atlas_reads+1 end
 end
end),emu.callbackType.read,page*1024,(page+1)*1024-1,emu.cpuType.nes,emu.memType.nesChrRom)
end
emu.addMemoryCallback(guarded(function()qm.protected_FF_reads=qm.protected_FF_reads+1 end),
 emu.callbackType.read,925*1024,926*1024-1,emu.cpuType.nes,emu.memType.nesChrRom)
'''


def run(names):
    raw = T.B.ROM.read_bytes()
    image, binding = Repair.compose(raw)
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    roster = T.Q.R.PREV.roster(raw)
    path = Path('build/global-lag-1214/dispatch.json')
    q = json.loads(path.read_bytes())
    group = q.setdefault('CF_repair_foreign_native', {}).setdefault(T.H(image), {})
    try:
        target.write_bytes(image)
        for name in names:
            with T.patch.object(T.Q, 'WATCH', WATCH):
                scene = T.Q.controller(image, roster[name], 0x25)
            observed = T.native(script, target, image, scene)
            observed.pop('audio', None)
            watch = observed['qm']
            if roster[name]['raw'] == 31:
                assert watch['settled_target_reads'] > 0, 'Positive CF read witness'
                assert watch['old_CF_atlas_reads'] == 0, 'CF must not read DK Jr./Mini'
            else:
                assert watch['settled_target_reads'] == 0, ('Foreign live read in CF allocation', name, watch)
            group[name] = observed
            path.write_text(json.dumps(q))
            print(name, watch, flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__ == '__main__':
    run(sys.argv[1:] or ['BURNS', 'MINI MARIO', 'DONKEY KONG JR', 'SMB3 BOWSER', 'SMB1 BOWSER'])
