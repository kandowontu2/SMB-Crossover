"""Cache swaps using the real music browser. Compare original Sunny, CF and repeat."""
import json
from run_mini_music_1214 import B,C,H,G,native
from run_music_switch_1214 import watch
OUT=C.ROOT/'build/mini-switch-1214'
def controls(image,z,baseline=False):
    t=G.Quick.Menu.controller(image)
    t=G.one(t,'local function wait(n)',watch(z,True).replace('bankAt(pc)','bank(pc)')+"""
local hash,count,armed=0,0,false
local function sample(pc,v)
 if armed and (pc==0x4002 or pc==0x4006 or pc==0x400a) and v>0 then armed=false end
 if not armed and count<1500 then count=count+1;hash=((hash~((pc<<8)|v))*16777619)&0xffffffff end
end
emu.addMemoryCallback(guarded(sample),emu.callbackType.write,0x4000,0x4013)
emu.addMemoryCallback(guarded(sample),emu.callbackType.write,0x5000,0x5015)
local function wait(n)""")
    t=G.one(t,'wait(70);press','wait(420);press')
    t=G.one(t,' for i,name in ipairs(heroes)do',""" for j=1,%d do press('up')end
 for _,name in ipairs(%s)do
  if name=='CF' then for j=1,22 do press('down')end end
  if name=='MINI' then press('down')end
  if name=='RESTORED' then for j=1,23 do press('up')end end
  local i=(name=='CF' or name=='REPEAT') and 65 or ((name=='MINI' or name=='AGAIN') and 66 or 43)"""%(
      23 if baseline else 24,"{'SUNNY'}"if baseline else"{'SUNNY','CF','REPEAT','MINI','AGAIN','RESTORED','WARM'}"))
    t=G.one(t,"active=true;press('a');wait(240)","""hash=2166136261;count=0;armed=true;buttons={a=true};wait(2);buttons={}
  for w=1,190 do
   if r('SoundTestPlaying')==1 and r('SoundTestCommand')==0 then break end
   wait(0)
  end
  assert(r('SoundTestPlaying')==1 and r('SoundTestCommand')==0,'Cold music did not start')
  active=true;wait(500);assert(count==1500)""")
    return G.one(t,"..name);press('down')","""..name)
  local out=results[#results]
  out.cache=hits;out.apu={hash,count}""")
def check(image,z):
    raw=C.ROM.read_bytes()
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw and not B.check(B.ROM)['matching_patch_files']
    try:
        prior=native(script,target,raw,controls(raw,z,True))['results'][0]
        print('Sunny before',prior,flush=True)
        target.write_bytes(image)
        rows=native(script,target,image,controls(image,z))['results']
        for row in rows:print(row,flush=True)
        assert rows[-1]['cache']==dict(cold=3,loaded=7,tags=[83,67,67,77,77,83,83])
        for i in (0,5,6):
            assert rows[i]['pixel_hash']==prior['pixel_hash']
            assert rows[i]['apu'][1]>0
        assert rows[0]['apu']==prior['apu']==rows[6]['apu']==rows[5]['apu']
        assert rows[3]['apu']==rows[4]['apu']!=rows[1]['apu']
        assert rows[1]['apu']==rows[2]['apu']
        return dict(parent=H(raw),candidate=H(image),passed=True,prior=prior,rows=rows)
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
if __name__=='__main__':
    q=check(*C.build(C.ROM.read_bytes()))
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(q,indent=2)+'\n')
