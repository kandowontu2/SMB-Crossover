"""Test whether idle time before Start changes the captured lives palette."""
import sys
import capture_lives_native_1214 as capture
import study_lives_phase_cost_1215 as phase


TRACE = '''
qm.palette_trace={}
local function observe(a,v)
 if not lifeArmed or lifeReady or #qm.palette_trace>=80 then return end
 local pc=emu.getState()['cpu.pc']
 local p=emu.convertAddress(pc)
 local row=string.format('%d/%d %d:%04x %04x=%02x pal=%02x',frame-qm.confirm_frame,r(0x73f),p.address//8192,pc,a,v,emu.read(0x3f11,emu.memType.nesPpuDebug))
 if a==0x4ae and v>0 then
  for i=0,math.min(90,v)-1 do
   if r(0x4af+i)==63 then
    local base=0x4af+i
    row=row..string.format(' [%02x %02x %02x %02x %02x %02x]',r(base+1),r(base+2),r(base+3),r(base+4),r(base+5),r(base+6))
   end
  end
 end
 table.insert(qm.palette_trace,row)
end
emu.addMemoryCallback(guarded(observe),emu.callbackType.write,0x4ae)
emu.addMemoryCallback(guarded(observe),emu.callbackType.write,0x774)
'''


def run(names, trace=False):
    t = capture.T
    raw = t.B.ROM.read_bytes()
    rows = t.Q.R.PREV.roster(raw)
    script = t.B.SHARED / 'controller.lua'
    target = t.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    try:
        for image in (raw, phase.compose(raw)):
            target.write_bytes(image)
            for name in names:
                lua = capture.controller(image, rows[name], transition=True, settled=True, foot=True)
                mark = ' qm.confirm_frame=frame;'
                assert lua.count(mark) == 1
                if trace:
                    anchor = 'local lifeArmed,lifeSeen,lifeNmi,lifeReady,lifeFrames=false,false,false,false,0'
                    assert lua.count(anchor) == 1
                    lua = lua.replace(anchor, anchor + '\n' + TRACE)
                for delay in ((0,) if trace else (0, 1)):
                    script.write_text(lua.replace(mark, ' coroutine.yield()\n' * delay + mark), encoding='utf8')
                    result = t.B.Native.run(script, target, t.B.SHARED/'capture', t.H(image), 180)
                    assert result['passed'] and len(result['images']) == 2
                    q = result['receipt']['qm']
                    if trace:
                        print(*q['palette_trace'], sep='\n')
                    print(t.H(image)[:8], name, delay, q['confirm_frame'], q['lives']['frame'],
                          q['lives']['palette'][17:20], result['images'][1]['SHA256'][:8], flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__ == '__main__':
    run([n for n in sys.argv[1:] if n != '--trace'], '--trace' in sys.argv)
