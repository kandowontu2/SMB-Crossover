"""Bound the repeated roster dispatch cost with real controller input."""
from unittest.mock import patch
import profile_roster_lives_exit_native_1215 as profile


original = profile.calls


def calls(image,row):
    lua=original(image,row)
    return lua.replace('qm.bankCalls={}', '''qm.bankCalls={}
local start=nil
local function here(a,b)
 local p=emu.convertAddress(a)
 return p and p.memType==emu.memType.nesPrgRom and p.address//8192==b
end
emu.addMemoryCallback(guarded(function(a)
 if not stageStart or not here(a,87) then return end
 local s=emu.getState()
 start={s['cpu.cycleCount'],#(qm.stage_Main_costs or {})+1,r(0x6002)}
end),emu.callbackType.exec,0xb08e)
local function stop(a)
 if not start or not here(a,96) then return end
 local key='dispatch/'..start[2]..'/'..start[3]..'/'..a
 local cost=emu.getState()['cpu.cycleCount']-start[1]
 local m=qm.bankCalls
 m[key]=(m[key] or 0)+1
 m[key..'/cycles']=(m[key..'/cycles'] or 0)+cost
 start=nil
end
for _,a in ipairs({0xa5e3,0xa556,0xb7c2}) do
 emu.addMemoryCallback(guarded(stop),emu.callbackType.exec,a)
end
''')


if __name__=='__main__':
    import sys
    from types import SimpleNamespace
    # Keep raw FarCall inventories distinct from these augmented observations.
    def ledger(blob):
        class Data(dict):
            def setdefault(self,k,v):
                assert k=='stage_bank_calls_1215'
                return super().setdefault('card_dispatch_cycles_1215',v)
        return Data(original_json.loads(blob))
    original_json=profile.json
    with patch.object(profile,'calls',calls),patch.object(profile,'json',SimpleNamespace(loads=ledger,dumps=original_json.dumps)):
        profile.run(sys.argv[1:],banks=True)
