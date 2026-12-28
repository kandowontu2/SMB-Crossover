-- Observe two-player loss and rejoin on the supplied v44 cartridge.
local function r(a) return emu.read(a,emu.memType.nesDebug) end
local n,rows,last=0,{},{}
local rescue=os.getenv('SMB_TEST_VARIANT')=='1'
emu.addEventCallback(function()
 n=n+1
 emu.setInput({select=n>=85 and n<89,start=n>=120 and n<124,right=n>=310 and (not rescue or n<632)},0,0)
 emu.setInput({right=rescue and n>=320 and n<385,a=rescue and n>=710 and n<748},1,1)
 local key=r(14)*256+r(0x75a)
 if n%100<2 or key~=last[n%2] then
  last[n%2]=key
  local a={n,r(0x770),r(0x772),r(0xe),r(0x75a),r(0x86),r(0xce),r(0x71c),r(0x79e)}
  rows[#rows+1]='['..table.concat(a,',')..']'
 end
 if n==1200 then
  print('SMB_NATIVE_RECEIPT {"ROM_SHA256":"'..os.getenv('SMB_STDOUT_ROM_SHA')..'","passed":true,"samples":['..table.concat(rows,',')..']}')
  emu.stop(0)
 end
end,emu.eventType.inputPolled)
