"""Aggregate entry observations with physical character selection and no captures."""
from run_music_select_game_1214 import Q,B,H,native,patch
WATCH="""
qm={}
for _,a in ipairs({0xc137,0xc118,0xc4b4,0xc4e3,0x9a06,0xa140,0xc150,0xa690,0xaa23}) do
 emu.addMemoryCallback(guarded(function(pc)
  if emu.read(0x6002,emu.memType.nesDebug)~=6 then return end
  local k=string.format('%x:%d:%d:%d:%d',pc,bankAt(0xa000),bankAt(0xc000),bankAt(0xe000),emu.read(0x5fe0,emu.memType.nesDebug))
  qm[k]=(qm[k] or 0)+1
 end),emu.callbackType.exec,a)
end
"""
def inspect(raw,watch=WATCH,names=('GB PIT','PIT')):
    script,target=B.SHARED/'controller.lua',B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    parent=B.ROM.read_bytes()
    assert target.read_bytes()==parent and idle.startswith(b'-- Shared Mesen queue idle.')
    roster=Q.R.PREV.roster(parent)
    try:
        target.write_bytes(raw)
        result={}
        with patch.object(Q,'WATCH',watch):
            for name in names:
                t=Q.controller(raw,roster[name],0x25)
                result[name]=native(script,target,raw,t)['qm']
                print(name,result[name],flush=True)
        return result
    finally:
        target.write_bytes(parent)
        script.write_bytes(idle)
if __name__=='__main__':inspect(B.ROM.read_bytes())
