"""Observe reset/fresh-game archive calls through real roster controls."""
import json
import sys
from pathlib import Path
import trace_gb_audio_1214 as T

WATCH='''qm={constructors={}}
emu.addMemoryCallback(guarded(function(pc)
 local p=emu.convertAddress(pc)
 if not p or p.memType~=emu.memType.nesPrgRom or p.address~=62*8192+0x154 then return end
 qm.constructors[#qm.constructors+1]={frame=frame,cycle=emu.getState()['cpu.cycleCount'],
  owner=r(0x6002),z2=r(0x73f8),mode=r(0x770),task=r(0x772),menu=r(0x6004)}
end),emu.callbackType.exec,0xa154)
'''


def main(names):
    raw=T.B.ROM.read_bytes();rows=T.Q.R.PREV.roster(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
    group=q.setdefault('boot_constructor_routes',{}).setdefault(T.H(raw),{})
    try:
        for name in names:
            with T.patch.object(T.Q,'WATCH',WATCH):scene=T.Q.controller(raw,rows[name],0x25)
            result=T.native(script,target,raw,scene);result.pop('audio',None)
            group[name]=result;path.write_text(json.dumps(q))
            print(name,json.dumps(result['qm']),flush=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':main(sys.argv[1:])
