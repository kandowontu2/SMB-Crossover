"""Cold effect first, BGM, prior/next and back with real inputs."""
from compose_celeste_host_1214 import S,P,build,OUT,json
def run(image,z):
    t=P.G.Quick.Menu.controller(image)
    t=t.replace('wait(70);press','wait(420);press')
    t=t[:t.index(' for i,name in ipairs(heroes)do')]+"""
 local runs={}
 local current=nil
 emu.addMemoryCallback(guarded(function(pc)
  if current and emu.convertAddress(pc).address//8192==6 then current.calls=current.calls+1 end
 end),emu.callbackType.exec,0xdb00)
 emu.addMemoryCallback(guarded(function(pc,v)
  if current and (pc==0x4002 or pc==0x4006 or pc==0x400e) then current.writes=current.writes+1 end
 end),emu.callbackType.write,0x4000,0x400f)
 local function play(id,kind)
  assert(r('SoundTestHero')==id and r('SoundTestKind')==kind,'selection '..id)
  current={calls=0,writes=0,id=id,kind=kind}
  press('a');wait(185)
  assert(current.writes>0,'missing APU '..id)
  assert((current.calls>0)==(id==66),'wrong player '..id..'/'..current.calls)
  table.insert(runs,current)
  current=nil
  press('start');wait(15)
 end
 press('up');press('select');play(66,1)
 press('select');play(66,0)
 press('down');play(0,0)
 press('down');play(1,0)
 press('up');press('up');play(66,0)
 press('up');play(65,0)
 press('down');play(66,0)
 press('b')
 assert(r('CrossoverMenuState')==4,'Back to Options')
 results=runs
"""+t[t.index(" summary:close()",t.index(' for i,name in ipairs(heroes)do')):]
    raw=P.B.ROM.read_bytes()
    target,script=P.B.SHARED/'candidate.nes',P.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        rows=P.native(script,target,image,t)['results']
        assert len(rows)==7
        print(rows)
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    (OUT/'switch.json').write_text(json.dumps(dict(candidate=S.H(image),rows=rows))+'\n')
if __name__=='__main__':run(*build(S.ROM.read_bytes()))
