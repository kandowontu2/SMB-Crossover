"""Compare the first 64 post-queue audio updates on two real controller starts."""
import json
import sys
from pathlib import Path
import capture_lives_native_1214 as Native
import study_lives_early_music_1215 as Music

HOOK = '''
local musicProbe=nil
emu.addMemoryCallback(guarded(function(a,v)
 if not lifeSeen or v==0 or musicProbe then return end
 musicProbe={queue=v,screen=r(0x73f),task=r(0x773),first=frame,ticks={},stream={},total=0,digest=0,sequence={}}
 qm.musicProbe=musicProbe
end),emu.callbackType.write,0x101)
local function audioWrite(a,v)
 if not musicProbe or a==0x4014 then return end
 local i=#musicProbe.ticks+1
 if i>64 then return end
 local p=musicProbe.pending or {count=0,hash=0,mmc=0,pitch=0}
 p.count=p.count+1
 p.hash=(p.hash*65599+(a<<8)+v)&0xffffffff
 musicProbe.total=musicProbe.total+1
 assert(musicProbe.total<=4096)
 musicProbe.sequence[musicProbe.total]=(a<<8)+v
 musicProbe.digest=(musicProbe.digest*65599+(a<<8)+v)&0xffffffff
 if musicProbe.total%16==0 then table.insert(musicProbe.stream,musicProbe.digest) end
 if a>=0x5000 then p.mmc=p.mmc+1 end
 if a==0x4002 or a==0x4006 or a==0x400a or a==0x5002 or a==0x5006 then p.pitch=p.pitch+1 end
 musicProbe.pending=p
end
emu.addMemoryCallback(guarded(audioWrite),emu.callbackType.write,0x4000,0x4015)
emu.addMemoryCallback(guarded(audioWrite),emu.callbackType.write,0x5000,0x5015)
emu.addMemoryCallback(guarded(function()
 if not musicProbe or #musicProbe.ticks>=64 then return end
 local p=musicProbe.pending or {count=0,hash=0,mmc=0,pitch=0}
 table.insert(musicProbe.ticks,{p.count,p.hash,p.mmc,p.pitch})
 musicProbe.pending=nil
end),emu.callbackType.exec,0x82d9)
'''


def run(names):
    t = Native.T
    raw = t.B.ROM.read_bytes()
    rows = t.Q.R.PREV.roster(raw)
    script, target = t.B.SHARED/'controller.lua', t.B.SHARED/'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    path = Path('build/global-lag-1214/dispatch.json')
    data = json.loads(path.read_bytes())
    group = data.setdefault('music_start_1215', {})
    pair = (Music.Parent.compose(raw), Music.compose(raw))
    assert Music.inverse(pair[1]) == raw and Music.Parent.inverse(pair[0]) == raw
    try:
        for name in names:
            observed = []
            for image in pair:
                target.write_bytes(image)
                lua = Native.controller(image, rows[name], transition=True, settled=True, foot=True)
                anchor = 'local stageStart=nil'
                shot = "print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
                assert lua.count(anchor) == 1 and lua.count(shot) == 2
                lua = lua.replace(anchor, anchor+'\n'+HOOK).replace(shot, '-- no capture')
                lua = lua.replace('#qm.stage_Main_costs>=4', '#qm.stage_Main_costs>=66')
                script.write_text(lua, encoding='utf8')
                result = t.B.Native.run(script, target, t.B.SHARED/'capture', t.H(image), 180)
                assert result['passed'] and not result['images'], result['receipt'].get('reason')
                q = result['receipt']['qm']
                probe = q['musicProbe']
                assert len(probe['ticks']) == 64 and len(q['stage_Main_costs']) >= 66, (
                    name, t.H(image), len(probe['ticks']), len(q['stage_Main_costs']), probe['total'], probe['first'])
                probe['script'] = result['script_SHA256']
                group.setdefault(t.H(image), {})[name] = probe
                observed.append(probe)
            a, b = observed
            left, right = a.pop('sequence'), b.pop('sequence')
            common = min(len(left), len(right))
            first = next((i for i in range(common) if left[i] != right[i]), common)
            b['compared_with'] = t.H(pair[0])
            b['identical_prefix_writes'] = first
            assert first > 0 and a['queue'] == b['queue']
            diff = [i for i, (x, y) in enumerate(zip(a['ticks'], b['ticks'])) if x != y]
            mismatch = next((i for i, (x, y) in enumerate(zip(a['stream'], b['stream'])) if x != y), None)
            print(name, a['queue'], b['queue'], 'different updates', len(diff), diff[:5],
                  'writes', a['total'], b['total'], 'exact prefix', first, 'first differing 16-write group', mismatch,
                  'writes/MMC5/pitch', [sum(t[i] for t in b['ticks']) for i in (0,2,3)], flush=True)
            path.write_text(json.dumps(data))
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__ == '__main__':
    run(sys.argv[1:])
