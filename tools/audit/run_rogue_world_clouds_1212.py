"""Private level-select checks of the four real world/cloud map pairings."""
import json
from pathlib import Path
from unittest.mock import patch
import run_rogue_sky_music_1212 as V

N,B,C,H=V.N,V.B,V.C,V.H
OUT=C.ROOT/'build/rogue-world-clouds-1212/receipt.json'
controller=N.controller
# 0-based World and stage and offset in the room table, followed by its preimage.
CASES=((1,0,5,0x28),(2,0,10,0x24),(4,1,20,0x31),(5,1,24,0x23))


def select_world(world,level):
    def controller_with_selection(image,row):
        text=controller(image,row)
        text=N.once(text,'select=pad&32~=0','select=pad&32~=0,a=pad&128~=0,b=pad&64~=0')
        text=N.once(text,' press(16);ready(function()return r(0x7307)==2',"""
 press(4);press(16)
 assert(r(0x7307)==4,'Options')
 press(4);press(4);press(128)
 assert(r(0x7307)==6,'Cheats')
 press(4)
 for n=1,%d do press(1)end
 press(64);press(64)
 ready(function()return r(0x7307)==0 and r(0x6004)==1 and r(0x775)==0 end)
 press(16);ready(function()return r(0x7307)==2"""%(world*4+level))
        text=N.once(text,'r(0x7ffc)==0 and r(0x7ffb)==0','r(0x7ffc)==%d and r(0x7ffb)==0'%(32+world*4+level))
        text=N.once(text,'Natural Easy without cheats','Easy with only the requested stage selected')
        return N.once(text,'r(0x764)==0 and r(0x761)==0','r(0x764)==%d and r(0x761)==%d'%(world,level))
    return controller_with_selection


def main():
    raw=B.ROM.read_bytes()
    image=C.compose(raw)
    assert H(image)==V.PIN and C.inverse(image)==raw
    row=B.O.G.Current.Cadence.Previous.roster(image)['ROGUE DAWN']
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    previous=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=V.PIN,cases=[],captures=0,Downloads_changed=False,
           scope='Level select plus one private area-table redirect to the authentic cloud map in that same world. No vine traversal.',
           bindings={str(Path(p).resolve()):H(Path(p).read_bytes()) for p in (__file__,V.__file__,N.__file__,C.__file__,B.__file__,B.Native.__file__)})
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        for world,level,offset,old in CASES:
            at=1035633+offset
            value=0x2b if world in (1,4) else 0x34
            with patch.object(N,'controller',select_world(world,level)):
                for version,code in (('current',raw),('trial',image)):
                    assert code[at]==old,(world,level,at,code[at])
                    scene=code[:at]+bytes([value])+code[at+1:]
                    case=dict(room='day' if value==0x2b else 'night',stage=f'{world+1}-{level+1}',version=version,
                              offset=at,old=old,cloud_room=value,redirected=True)
                    q['cases'].append(case)
                    V.launch(scene,row,case)
                    save()
                    assert case['cloud']==[3] and case['area']==[1] and case['tones']>0
                    assert case['theme']==[C.WORLDS[world+int(version=='trial')]]
                a,z=q['cases'][-2:]
                assert a['pitch']!=z['pitch']
        assert all(H(Path(k).read_bytes())==v for k,v in q['bindings'].items())
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:640]
        raise
    finally:
        script.write_bytes(previous)
        target.write_bytes(raw)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        save()
        print('ROGUE_WORLDS',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
