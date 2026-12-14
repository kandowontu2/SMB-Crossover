"""Replace the nightly only after CV3 menu, game and regression checks."""
import json
from run_cv3_rooms_1214 import run,ROM,ROOT,H,B,build,NAMES
from compact_cv3_music_pages_1214 import CHR,END,PARENT
from compose_mini_music_1214 import off
OUT=ROOT/'build/cv3-delivery-1214'
def recover(image):
    out=bytearray(image)
    out[CHR+460*1024:END]=(ROOT/'chr/characters/cv3.chr').read_bytes()[:34*1024]
    out[off(125,0xf681):off(125,0xfaf7)]=(ROOT/'audio/bass/water-shield.dmc').read_bytes()[0x541:0x9b7]
    return out
def inverse(image,journal):
    out=recover(image)
    for offset,old in journal:out[offset:offset+len(old)//2]=bytes.fromhex(old)
    assert H(out)==PARENT
    return bytes(out)
def main():
    raw=ROM.read_bytes()
    assert H(raw)==PARENT
    image,_=build(raw)
    pin=H(image)
    def proof(folder,name):
        result=json.loads((ROOT/'build'/('cv3-'+folder+'-1214')/(name+'.json')).read_bytes())
        assert result['candidate']==pin
        return result
    menu=proof('play','menu')['rows']
    rooms=proof('room','rooms')['rooms']
    fx=proof('fx','fx')['rooms']
    regression=proof('regression','regression')
    assert len(menu)==42 and len(rooms)==15
    assert len({r['driver']['hash'] for r in rooms})==15
    assert regression['parent']==PARENT and regression['passed'] and set(regression['differences'])==set(NAMES)
    assert len(fx)==3 and all(d['driver']['lost']==0 for d in fx)
    assert all(d['driver']['owner'] and d['driver']['slots']['197'] for d in fx[:2])
    restored=recover(image)
    journal=[]
    for bank in range(128):
        at=16+bank*8192
        delta=[i for i in range(at,at+8192) if raw[i]!=restored[i]]
        if not delta:continue
        assert bank in (14,28,66,83,85),bank
        a=b=delta[0]
        for pos in delta[1:]:
            if pos>b+3:
                journal.append([a,raw[a:b+1].hex()])
                a=pos
            b=pos
        journal.append([a,raw[a:b+1].hex()])
    assert inverse(image,journal)==raw
    guard=B.check(ROM)
    assert not guard['matching_patch_files']
    target=B.SHARED/'candidate.nes'
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==ROM.read_bytes()==raw
    try:
        ROM.write_bytes(image)
        target.write_bytes(image)
        after=B.check(ROM)
        assert after['ROM_sha256']==pin and not after['matching_patch_files']
        installed=run(image,installed=True)
        assert installed==[r for r in rooms if r['role']==0]
        assert script.read_bytes()==idle and target.read_bytes()==ROM.read_bytes()==image
        result=dict(passed=True,parent=PARENT,installed=pin,pre_guard=guard,post_guard=after,
                    undo=journal,menu=menu,rooms=rooms,installed_rooms=installed,attacks=fx)
        OUT.mkdir(exist_ok=True)
        (OUT/'delivery.json').write_text(json.dumps(result)+'\n')
        print('Installed and verified',pin)
    except BaseException:
        ROM.write_bytes(raw)
        target.write_bytes(raw)
        assert B.check(ROM)==guard
        raise
if __name__=='__main__':main()
