local n=0
local finished=false
local function read(a) return emu.read(a,emu.memType.nesDebug) end
emu.addEventCallback(function()
 if finished then return end
 n=n+1
 if read(5)==165 or n>1300 then
  finished=true
  local result=''
  for i=16,79 do result=result..tostring(read(i)) end
  local ok=read(5)==165
  print('SMB_NATIVE_RECEIPT {"ROM_SHA256":"'..os.getenv('SMB_STDOUT_ROM_SHA')..'","passed":'..tostring(ok)..',"frames":'..n..',"mismatch":"'..result..'"}')
  emu.stop(ok and 0 or 1)
 end
end,emu.eventType.endFrame)
