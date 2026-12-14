"""Rehearse the menu, then repeat gameplay and preview tests on Downloads."""
import json
import run_goku_music_1213 as Game
import run_goku_menu_1213 as Menu
import check_kirby_joint_irq_1211 as IRQ
from run_goku_music_1213 import B,C,H

def reverse(image,undo):
    data=bytearray(image)
    for pos,old in undo:
        old=bytes.fromhex(old)
        data[pos:pos+len(old)]=old
    start=C.off(47,0xc800)
    data[start:start+6144]=C.Space.FF.Joint.source_music(start,6144)
    raw=C.Space.inverse(bytes(data))
    assert H(raw)==C.Menu.PARENT
    return raw

def main():
    before=B.check(B.ROM)
    raw=B.ROM.read_bytes()
    image=C.compose(raw)
    pin=H(image)
    shared,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and shared.read_bytes()==raw
    assert not before['matching_patch_files']
    undo=[[r['offset'],r['before'].hex()] for r in C.Menu.plan(raw)]
    pos=C.off(50,C.Host.START)
    undo.append([pos,raw[pos:C.off(50,0xc76f)].hex()])
    assert reverse(image,undo)==raw
    irq=IRQ.fixed(raw,image)
    rooms=json.loads((C.OUT/'rooms.json').read_bytes())
    assert rooms['candidate']==pin and len(rooms['rooms'])==11
    try:
        shared.write_bytes(image)
        previews=Menu.run(image,shared)
        assert previews['passed'] and script.read_bytes()==idle
        assert B.check(B.ROM)==before and shared.read_bytes()==image
        B.ROM.write_bytes(image)
        after=B.check(B.ROM)
        assert after['ROM_sha256']==pin and not after['matching_patch_files']
        actual=Game.run(image,True)
        assert actual['rooms']==[r for r in rooms['rooms'] if r['role']==0]
        installed=Menu.run(image,B.ROM)
        for k in ('music','SFX'):assert installed[k]==previews[k]
        assert B.check(B.ROM)==after and shared.read_bytes()==B.ROM.read_bytes()==image
        result=dict(passed=True,parent=H(raw),installed=pin,pre_guard=before,post_guard=after,
            undo=undo,irq=irq,menu=installed,installed_rooms=actual['rooms'])
        (C.OUT/'delivery.json').write_text(json.dumps(result)+'\n')
        print('Verified',pin)
    except BaseException:
        if B.ROM.read_bytes()==image:B.ROM.write_bytes(raw)
        shared.write_bytes(raw)
        assert B.check(B.ROM)==before and script.read_bytes()==idle
        raise

if __name__=='__main__':main()
