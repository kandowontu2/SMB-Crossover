"""Separate natural contact probes from an Full Power menu test."""
import json
import probe_music_gameplay_1214 as P
from probe_music_gameplay_1214 import T,PIN,OUT
def main():
    raw=T.B.ROM.read_bytes()
    assert T.H(raw)==PIN and not T.B.check(T.B.ROM)['matching_patch_files']
    roster=T.Q.R.PREV.roster(raw)
    script=T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    rows={}
    OUT.mkdir(exist_ok=True)
    try:
        for name in ['FF THIEF','ROGUE DAWN','TWINBEE']:
            t=P.controller(raw,roster[name])
            head,rest=t.split('  if f<=24 then pad=64')
            tail=rest.split('  if f>=620 then')[1]
            body="""  pad=1
  if f>=620 then"""
            if name=='FF THIEF':
                head=T.G.one(head,' press(16);ready(function()return r(0x7307)==2',"""
 press(4);press(16)
 assert(r(0x7307)==4,'Options')
 press(4);press(4);press(128)
 assert(r(0x7307)==6,'Cheats')
 for i=1,5 do press(4) end
 press(128);press(64);press(64)
 ready(function()return r(0x7307)==0 and r(0x6004)==1 and r(0x775)==0 end)
 press(16);ready(function()return r(0x7307)==2""")
                head=T.G.one(head,'r(0x7ffb)==0','r(0x7ffb)==16').replace('Natural Easy without cheats','Full Power only')
                body="""  pad=1
  if f==1 then probe.power=r(0x5fc5) end
  if r(0x5c07)>0 then probe.hurt=true end
  if f>=620 then"""
            data=T.native(script,T.B.ROM,raw,head+body+tail)['probe']
            print(name,data,flush=True)
            rows[name]=data
        assert rows['FF THIEF']['reads']['p787']['hits']>0
        assert not any(v['tail'] for d in rows.values() for v in d['reads'].values())
        (OUT/'poses.json').write_text(json.dumps(dict(parent=PIN,rows=rows,
            scope='FF Thief Full Power via Cheats after natural opening. Other rows walk right without attacks.'),indent=2)+'\n')
    finally:script.write_bytes(idle)
if __name__=='__main__':main()
