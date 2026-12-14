"""Exercise actual character selection in the five room fixtures."""
from compose_celeste_host_1214 import S,build,OUT,patch,json
import run_cv3_rooms_1214 as R
WATCH="""
local cv={ticks=0,pitch=0,starts={},hash=2166136261,muted=0}
local function owner(pc)return emu.convertAddress(pc).address//8192==6 end
emu.addMemoryCallback(guarded(function(pc)
 if owner(pc) then cv.ticks=cv.ticks+1 end
end),emu.callbackType.exec,%d)
emu.addMemoryCallback(guarded(function(pc)
 local y=emu.getState()['cpu.y']
 if owner(pc) and y~=254 then table.insert(cv.starts,y) end
end),emu.callbackType.exec,%d)
emu.addMemoryCallback(guarded(function(pc,v)
 if cv.ticks==0 then return end
 if pc==0x5015 and v==0 and emu.getState()['cpu.pc']==0xf0df then cv.muted=cv.muted+1 end
 if owner(0xc000) and pc<0x5008 then
  cv.pitch=cv.pitch+1
  cv.hash=((cv.hash~((pc<<8)|v))*16777619)&0xffffffff
 end
end),emu.callbackType.write,0x5000,0x5015)
"""
def run(image,z,installed=False,*,areas=(23,54,55,56,58)):
    with patch.multiple(R,WATCH=WATCH%(z['m_play'],z['songinit']),NAMES=['CELESTE MARIO'],
                        GROUPS=[dict(cues=list(areas))],cues=lambda r:r):
        rows=R.run(image,installed)
    assert all(r['driver']['muted']==0 for r in rows)
    return rows
if __name__=='__main__':
    image,z=build(S.ROM.read_bytes())
    rows=run(image,z)
    (OUT/'rooms.json').write_text(json.dumps(dict(candidate=S.H(image),rows=rows))+'\n')
