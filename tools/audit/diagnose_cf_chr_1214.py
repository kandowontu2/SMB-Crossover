"""Four native CF jump snapshots, returned in memory with mapper/OAM evidence."""
import json
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
from check_ff_stdout_controller_source_1110 import LuaRuntime


def controller(raw, row, sample_tick=58):
    with T.patch.object(T.Q, 'WATCH', 'qm={}\n'):
        text = T.Q.controller(raw, row, 0x25)
    donor = Path('tools/playthroughs/ff_full_stage_stdout_1110_v5.lua').read_text()
    begin = donor.index("local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    end = donor.index("guarded('setup'", begin)
    helper = donor[begin:end]
    text = text.replace('right=pad&1~=0', 'a=ticks>=48 and ticks<52,b=ticks>=8 and ticks<40,right=pad&1~=0')
    watcher = '''qm={chr_registers={},upper=0,ppu_ctrl=0}
emu.addMemoryCallback(guarded(function(address,value)
 if address==0x5130 then qm.upper=value&3
 else qm.chr_registers[tostring(address)]=value+256*qm.upper end
end),emu.callbackType.write,0x5120,0x5130)
emu.addMemoryCallback(guarded(function(address,value)qm.ppu_ctrl=value end),emu.callbackType.write,0x2000)
'''
    text = text.replace('qm={}\n', watcher)
    marker = " frame=frame+1;assert(frame<=2000,'Physical bound')"
    assert text.count(marker) == 1
    text = text.replace(marker, marker + '''
 if ticks>=SAMPLE_TICK and not qm.snapshot then
  qm.snapshot={frame=frame,ticks=ticks,x=x(),y=r(0xbd),oam={},hardware_oam={},palette={}}
  local function cf(at)return emu.read(2*8192+at,emu.memType.nesWorkRam)end
  local function cf3(at)return emu.read(3*8192+(at&8191),emu.memType.nesWorkRam)end
  qm.snapshot.cf_frame=cf(0x31a)
  qm.snapshot.cf_variant=cf(0xb1)
  qm.snapshot.cf_frame_index=cf(0xa46+qm.snapshot.cf_frame)
  qm.snapshot.cf_body_base=cf3(0xb433)+256*cf3(0xb43a)
  qm.snapshot.cf_desired_page=qm.snapshot.cf_body_base+cf(0xb06+qm.snapshot.cf_frame_index)
  for i=0,63 do
   local at=0x200+4*i
   qm.snapshot.oam[#qm.snapshot.oam+1]={r(at),r(at+1),r(at+2),r(at+3)}
   local cell={};for j=0,3 do cell[#cell+1]=emu.read(4*i+j,emu.memType.nesSpriteRam)end
   qm.snapshot.hardware_oam[#qm.snapshot.hardware_oam+1]=cell
  end
  for i=0,31 do qm.snapshot.palette[#qm.snapshot.palette+1]=emu.read(0x3f00+i,emu.memType.nesPpuDebug)end
  print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
 end''')
    text = text.replace('SAMPLE_TICK', str(sample_tick))
    location = text.index('emu.addEventCallback(guarded(function()\n frame=frame+1;')
    text = text[:location] + helper + text[location:]
    LuaRuntime().compile(text)
    return text


def run(names):
    raw = T.B.ROM.read_bytes()
    before_header = '--before-cf-header' in names
    repair = '--repair-candidate' in names
    shot = '--shot' in names
    assert not (repair and before_header)
    names = [name for name in names if name not in ('--before-cf-header', '--repair-candidate', '--shot')]
    image = raw
    if before_header:
        import compose_cf_header_lag_1214 as Header
        image = Header.transform(raw, reverse=True)
    if repair:
        import compose_cf_chr_repair_1214 as Repair
        image, _ = Repair.compose(raw)
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    rows = T.Q.R.PREV.roster(raw)
    path = Path('build/global-lag-1214/dispatch.json')
    q = json.loads(path.read_bytes())
    group = q.setdefault('CF_CHR_shot_snapshots' if shot else 'CF_CHR_snapshots', {}).setdefault(T.H(image), {})
    try:
        target.write_bytes(image)
        for name in names or ('BURNS', 'SMITH', 'IRON', 'BEANS'):
            script.write_text(controller(image, rows[name], 16 if shot else 58), encoding='utf8')
            response = T.B.Native.run(script, target, T.B.SHARED / 'capture', T.H(image), 180)
            assert response['passed'] and len(response['images']) == 1
            receipt = response['receipt'];receipt.pop('audio', None)
            group[name] = dict(receipt=receipt, images=response['images'])
            path.write_text(json.dumps(q))
            print(json.dumps(dict(name=name, image_SHA256=response['images'][0]['SHA256'])), flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__ == '__main__':
    run(sys.argv[1:])
