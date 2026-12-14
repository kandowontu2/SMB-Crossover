"""Test natural left-facing poses and a direct 1-3 pit approach via stage select."""
from probe_music_gameplay_1214 import T,PIN,OUT,controller
import json
def main():
    raw=T.B.ROM.read_bytes()
    assert T.H(raw)==PIN and not T.B.check(T.B.ROM)['matching_patch_files']
    roster=T.Q.R.PREV.roster(raw)
    script=T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    OUT.mkdir(exist_ok=True)
    rows={}
    try:
        for name in ('ROGUE DAWN','TWINBEE'):
            t=controller(raw,roster[name])
            head,rest=t.split('  if f<=24 then pad=64')
            tail=rest.split('  if f>=620 then')[1]
            if name=='ROGUE DAWN':
                head=T.G.one(head,' press(16);ready(function()return r(0x7307)==2',"""
 press(4);press(16)
 assert(r(0x7307)==4,'Options')
 press(4);press(4);press(128)
 assert(r(0x7307)==6,'Cheats')
 press(4);press(1);press(1)
 press(64);press(64)
 ready(function()return r(0x7307)==0 and r(0x6004)==1 and r(0x775)==0 end)
 press(16);ready(function()return r(0x7307)==2""")
                head=T.G.one(head,'r(0x7ffc)==0','r(0x7ffc)==34').replace('Natural Easy without cheats','Stage select 1-3')
                head=T.G.one(head,'r(0x764)==0 and r(0x761)==0','r(0x764)==0 and r(0x761)==2')
                head=T.G.one(head,'r(0x754)==5','r(0x754)==6').replace('Ordinary 1-1','Stage 1-3')
            body="""  if f<=35 then pad=2
  elseif f<=70 then pad=66
  elseif f<=100 then pad=74
  elseif f<=135 then pad=194
  elseif f<=160 then pad=6
  elseif f<=190 then pad=70
  else pad=1 end
  if f>=620 then"""
            data=T.native(script,T.B.ROM,raw,head+body+tail)['probe']
            print(name,data,flush=True)
            rows[name]=data
        # Negative control. The owner art uses 288 bytes, but the PPU
        # actually fetches other tiles from this page on this route.
        assert rows['ROGUE DAWN']['reads']['p686']['tail']>0
        assert rows['ROGUE DAWN']['endLives']<rows['ROGUE DAWN']['startLives']
        (OUT/'contact.json').write_text(json.dumps(dict(parent=PIN,rows=rows,
            scope='Rogue Dawn 1-3 stage select, TwinBee 1-1. Left, B, Up, A, Down combinations then right.'),indent=2)+'\n')
    finally:script.write_bytes(idle)
if __name__=='__main__':main()
