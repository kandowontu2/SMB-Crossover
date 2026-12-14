"""Natural 1-1 populated approach, aggregate timing, no captures or RAM edits."""
import json
import sys
import re
from pathlib import Path
import trace_gb_audio_1214 as T
from check_ff_stdout_controller_source_1110 import LuaRuntime


def controller(raw, row, walk_first=False):
    with T.patch.object(T.Q, 'WATCH', 'qm={}\n'):
        text = T.Q.controller(raw, row, 0x25)
    if row['name'] in ('VIC VIPER', 'OCTOPUS', 'TWINBEE', 'PENTAROU'):
        for op in ('<', '==', '>='):
            text = text.replace(f'ticks{op}16', f'ticks{op}48')
        text = text.replace('idle16', 'idle48')
    # Normalize the existing character-specific empty sample duration.
    for n in (96, 64, 32):
        for op in ('<', '==', '>='):
            text = text.replace(f'ticks{op}{n}', f'ticks{op}240')
    text = text.replace(" for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end", '')
    begin = text.index('emu.addMemoryCallback(guarded(function()\n local physical=emu.convertAddress(0xe33c)')
    end = text.index('\nlocal function frames(', begin)
    # Count actual hardware writes without storing per-frame event forests.
    text = text[:begin] + '''qm={enemy_updates=0,peak_enemies=0,audio_writes=0,audio_addresses={},enemy_cost={calls=0,cycles=0,maximum=0},clear_cost={calls=0,cycles=0,maximum=0}}
local function audioCount(address)
 if started then qm.audio_writes=qm.audio_writes+1;qm.audio_addresses[address]=(qm.audio_addresses[address]or 0)+1 end
end
for _,pair in ipairs({{0x4000,0x4013},{0x4015,0x4015},{0x4017,0x4017},{0x5000,0x5015}})do
 emu.addMemoryCallback(guarded(audioCount),emu.callbackType.write,pair[1],pair[2])
end
''' + text[end:]
    mark = 'ticks=ticks+1;lastFrame=frame;'
    assert text.count(mark) == 1
    text = text.replace(mark, '''local enemies=0;for i=0,5 do if r(0x10+i)~=0 then enemies=enemies+1 end end
  if enemies>0 then qm.enemy_updates=qm.enemy_updates+1 end;qm.peak_enemies=math.max(qm.peak_enemies,enemies)
  local bucket=enemies>0 and qm.enemy_cost or qm.clear_cost
  bucket.calls=bucket.calls+1;bucket.cycles=bucket.cycles+elapsed;bucket.maximum=math.max(bucket.maximum,elapsed)
  ''' + mark)
    # Establish motion, then jump during the approach to the first enemy.
    text = text.replace('right=pad&1~=0', 'a=ticks>=132 and ticks<150,b=ticks>=48,right=pad&1~=0')
    if walk_first:
        # Inhale/aim modes can intentionally prevent horizontal movement.
        # Reach the approach before holding the character's attack button.
        text = text.replace('b=ticks>=48,', 'b=ticks>=48 and x()>180,')
    text = text.replace('Right16', 'Right192').replace('Right48', 'Right192')
    text = text.replace('Natural roster empty64-Main profile', 'Natural populated240-Main approach')
    text = text.replace('Natural roster empty96-Main profile', 'Natural populated240-Main approach')
    text = text.replace('Natural roster empty32-Main profile', 'Natural populated240-Main approach')
    text, count = re.subn(r"scope='[^']*'", "scope='240 Main updates, idle48 then Right+B192 and A132..149; actual natural enemy approach, music enabled; aggregate audio writes; no RAM edits or route-clear claim'", text)
    assert count == 1
    if walk_first:
        text = text.replace('Right+B192', 'Right192 with B only after world X180')
    assert 'ticks>=240' in text and 'ticks==48' in text
    LuaRuntime().compile(text)
    return text


def run(names):
    walk_first = '--walk-first' in names
    names = [name for name in names if name != '--walk-first']
    raw = T.B.ROM.read_bytes()
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    path = Path('build/global-lag-1214/dispatch.json')
    q = json.loads(path.read_bytes())
    bucket = 'walk_first_approach' if walk_first else 'populated_approach'
    group = q.setdefault(bucket, {}).setdefault(T.H(raw), {})
    rows = T.Q.R.PREV.roster(raw)
    if names == ['--remaining']:
        # Keep earlier observations bound to their own images. A build change
        # does not erase a completed baseline or relabel it as current proof.
        observed = {name for sample in q['populated_approach'].values() for name in sample}
        names = [name for name in rows if name not in observed][:16]
    try:
        for name in names:
            scene = controller(raw, rows[name], walk_first=walk_first)
            # Preserve genuine gameplay failures as observations, not passes.
            script.write_text(scene)
            outcome = T.B.Native.run(script, target, T.B.SHARED / 'capture', T.H(raw),
                                     timeout=320, long_no_capture=True)
            result = outcome.get('receipt', outcome)
            result.pop('audio', None)
            group[name] = result
            path.write_text(json.dumps(q))
            print(name, result.get('passed'), result.get('reason'),
                  'enemy updates', result.get('qm', {}).get('enemy_updates'),
                  'lag polls', result.get('no_controller_read_frames'), flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__ == '__main__':
    run(sys.argv[1:] or ['MARIO'])
