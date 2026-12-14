"""Deliver only a qualified menu and ten-room Ice Climber candidate."""
import json
from run_ice_music_1213 import B,C,H,run

def inverse(image,journal,parent=C.PARENT):
    out=bytearray(image)
    for offset,before in journal:
        before=bytes.fromhex(before)
        out[offset:offset+len(before)]=before
    assert H(out)==parent
    return bytes(out)

def main():
    guard=B.check(B.ROM)
    raw=B.ROM.read_bytes()
    image,exports=C.build(raw)
    pin=H(image)
    q=json.loads((C.OUT/'candidate.json').read_bytes())
    assert H(raw)==C.PARENT and q['candidate']==pin and not q['installed']
    assert pin=='874ba2268036e6ab17498ac765b84dcefde1d3f64b80f38508cc8c2a92058ac7'
    for path,sha in (('ice-music-1213/component','d31cfe1df699f947504fc44647d3c7c018406c111d41d7965bf6fb8fd1527964'),
                     ('music-menu-text-1213/receipt','8026da14204d1aa3a8c8a6c05afa9cd7a55c82886f000d1da815222fb327b4be')):
        assert H((C.OUT.parent/(path+'.json')).read_bytes())==sha
    controls=json.loads((C.OUT/'controls.json').read_bytes())
    assert controls['candidate']==pin and len(controls['rooms'])>=10
    assert all(not r['driver']['ticks'] for r in controls['rooms'])
    assert len(q['menu'])==28 and len(q['rooms'])==10
    for i,name in enumerate(('POPO','NANA')):
        rooms=q['rooms'][i*5:i*5+5]
        assert all(r['name']==name for r in rooms)
        assert len({r['driver']['hash'] for r in rooms})==5
    assert not guard['matching_patch_files']
    journal=[]
    for bank in range(128):
        at=16+bank*8192
        delta=[i for i in range(at,at+8192) if raw[i]!=image[i]]
        if not delta:continue
        assert bank in (47,48,49,50,99)
        a=b=delta[0]
        for pos in delta[1:]:
            if pos>b+12:
                journal.append([a,raw[a:b+1].hex()])
                a=pos
            b=pos
        journal.append([a,raw[a:b+1].hex()])
    assert inverse(image,journal,C.PARENT)==raw
    shared=B.SHARED/'candidate.nes'
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    assert shared.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
    try:
        B.ROM.write_bytes(image)
        shared.write_bytes(image)
        after=B.check(B.ROM)
        assert after['ROM_sha256']==pin and not after['matching_patch_files']
        actual=run(image,exports,True)
        assert actual['menu']==q['menu']
        assert actual['rooms']==[r for r in q['rooms'] if r['role']==0]
        assert shared.read_bytes()==B.ROM.read_bytes()==image
        assert script.read_bytes()==idle and B.check(B.ROM)==after
        result=dict(passed=True,parent=H(raw),installed=pin,pre_guard=guard,post_guard=after,
                    controls=controls["rooms"],undo=journal,menu=actual['menu'],installed_rooms=actual['rooms'],rooms=q['rooms'])
        (C.OUT/'delivery.json').write_text(json.dumps(result)+'\n')
        print('Installed and verified',pin)
    except BaseException:
        B.ROM.write_bytes(raw)
        shared.write_bytes(raw)
        assert B.check(B.ROM)==guard and script.read_bytes()==idle
        raise

if __name__=='__main__':
    main()
