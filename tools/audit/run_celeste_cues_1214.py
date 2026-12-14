"""Exercise the 14 menu requests through the actual A button."""
from compose_celeste_host_1214 import P,S,build,OUT,patch,json
WATCH="""
local function fresh()
 return {calls=0,ticks=0,changes={},requests={},vol={},off=0,muted=0}
end
local cf=fresh()
local activeHost=false
local function observe(pc)
 if emu.convertAddress(pc).address//8192~=6 then return end
 activeHost=true
 cf.calls=cf.calls+1
end
emu.addMemoryCallback(observe,emu.callbackType.exec,0xdb00)
emu.addMemoryCallback(function()
 activeHost=false
end,emu.callbackType.exec,0xaaaf)
emu.addMemoryCallback(function()
 if activeHost then cf.ticks=cf.ticks+1 end
end,emu.callbackType.exec,%d)
emu.addMemoryCallback(function()
 if activeHost then table.insert(cf.requests,emu.getState()['cpu.y']) end
end,emu.callbackType.exec,%d)
local function sample(a,v)
 if a==0x5015 then
  local pc=emu.getState()['cpu.pc']
  local k='enable'..v..':'..(emu.convertAddress(pc).address//8192)..':'..string.format('%%04x',pc)
  cf[k]=(cf[k] or 0)+1
  if v==0 then cf.off=cf.off+1 end
  if v==0 and pc==0xf0dd and emu.read(0x730a,emu.memType.nesDebug)==4 then cf.muted=cf.muted+1 end
 end
 if not activeHost then return end
 if a==0x4000 or a==0x4004 or a==0x400c or a==0x5000 or a==0x5004 then
  local k='reg'..a
  if (v&15)~=0 then cf.vol[k]=(cf.vol[k] or 0)+1 end
 end
end
emu.addMemoryCallback(sample,emu.callbackType.write,0x4000,0x400f)
emu.addMemoryCallback(sample,emu.callbackType.write,0x5000,0x5015)
"""
def run(image,z,raw):
    script=P.B.SHARED/'controller.lua'
    target=P.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    with patch.object(P.Mini,'watch',lambda *_:WATCH%(z['m_play'],z['songinit'])):
        t=P.Mini.menu_controller(image,z,False).replace('for i=66,66,-1','for i=67,67,-1').replace('Mini ','Celeste ')
    try:
        target.write_bytes(image)
        rows=P.native(script,target,image,t)['results']
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
    assert len(rows)==14
    for i,r in enumerate(rows):print(i,r['driver'],flush=True)
    (OUT/'cues.json').write_text(json.dumps(dict(candidate=S.H(image),rows=rows),indent=2)+'\n')
    for r,song in zip(rows,(23,54,55,56,58,25,59,32,32,35,10,32,35,9)):
        d=r['driver']
        assert d['ticks']>=275 and d['requests'][-2:]==[254,song] and d['vol'],d
        assert d['muted']==0 and d['enable15:6:c704']>=2,d
if __name__=='__main__':
    raw=P.B.ROM.read_bytes()
    run(*build(raw),raw)
