"""Mesen navigation and cache dispatch for CV3. Installed player still handles playback."""
from unittest.mock import patch
from run_music_switch_1214 import watch,B,Q,G,native
from compose_cv3_loader_1214 import compose,ROOT,ROM,H,json
OUT=ROOT/'build/cv3-ingress-1214'
def menu(image,z):
    t=G.Quick.Menu.controller(image)
    t=G.one(t,'local function wait(n)',watch(z,True).replace('bankAt(pc)','bank(pc)')+'\nlocal function wait(n)')
    t=G.one(t,'wait(70);press','wait(420);press')
    t=G.one(t,' for i,name in ipairs(heroes)do',""" for j=1,9 do press('down')end
 for i=10,13 do
  local name='row '..i""")
    t=G.one(t,"active=true;press('a');wait(240)","press('a');wait(50);active=true;wait(240)")
    return G.one(t,'..name);press(\'down\')',"""..name)
  results[#results].cache=hits
  press('down')""")
def main():
    raw=ROM.read_bytes()
    image,z,_=compose(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw and not B.check(B.ROM)['matching_patch_files']
    checks={}
    try:
        target.write_bytes(image)
        rows=native(script,target,image,menu(image,z))['results']
        checks['menu']=rows[-1]['cache']
        print(checks,flush=True)
        assert checks['menu']==dict(cold=3,loaded=3,tags=[49,50,51])
        roster=Q.R.PREV.roster(raw)
        for i,name in enumerate(['GRANT','SYPHA','ALUCARD']):
            decl,callbacks=watch(z).split('emu.addMemoryCallback',1)
            with patch.object(Q,'OBS',Q.OBS+decl),patch.object(Q,'WATCH','emu.addMemoryCallback'+callbacks):
                t=Q.controller(image,roster[name],0x25)
            t=G.one(t,'qm=qm,audio=audio','qm=hits,audio={}')
            d=native(script,target,image,t)['qm']
            print(name,d,flush=True)
            assert d['cold']==1 and set(d['tags'])=={49+i}
            checks[name]=d
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(dict(parent=H(raw),candidate=H(image),passed=True,
        checks=checks,scope='Music Test and 1-1 cache loading only. No new playback.'),indent=2)+'\n')
if __name__=='__main__':main()
