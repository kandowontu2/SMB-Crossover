"""Deliver only a qualified menu and five-room Mini Mario candidate."""
import json
from run_mini_music_1214 import B,C,H,run

def recover(image):
    out=bytearray(image)
    a=1048592+110*1024
    out[a:a+4096]=(C.ROOT/'chr/characters/crossover-samus.chr').read_bytes()[18*1024:22*1024]
    return out

def inverse(image,journal,parent=C.PARENT):
    out=recover(image)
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
    assert pin=='8c8f558b77fe6f399f44579c15b69769d720f7c23b8a26fa7c4be2f927b5530e'
    proof=json.loads((C.OUT.parent/'mini-samus-1214/proof.json').read_bytes())
    assert proof['passed'] and proof['parent']==C.PARENT and proof['candidate']==pin
    assert proof['tests'][0]['frames']==proof['tests'][1]['frames']
    assert len(proof['tests'][0]['frames'])==43
    controls=json.loads((C.OUT.parent/'mini-switch-1214/proof.json').read_bytes())
    regression=json.loads((C.OUT/'regression.json').read_bytes())
    assert regression['passed'] and regression['parent']==C.PARENT and regression['candidate']==pin
    assert len(regression['rows'])==65 and not regression['differences']
    assert controls['candidate']==pin and controls['passed'] and controls['parent']==C.PARENT
    assert len(q['menu'])==14 and len(q['rooms'])==5
    assert len({r['driver']['hash'] for r in q['rooms']})>=5
    assert not guard['matching_patch_files']
    journal=[]
    restored=recover(image)
    for bank in range(128):
        at=16+bank*8192
        delta=[i for i in range(at,at+8192) if raw[i]!=restored[i]]
        if not delta:continue
        assert bank in (10,13,14,50,63,66,99,102)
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
        actual=run(image,exports,installed=True)
        assert actual['menu']==q['menu']
        assert actual['rooms']==[r for r in q['rooms'] if r['role']==0]
        assert shared.read_bytes()==B.ROM.read_bytes()==image
        assert script.read_bytes()==idle and B.check(B.ROM)==after
        result=dict(passed=True,parent=H(raw),installed=pin,pre_guard=guard,post_guard=after,
                    controls=controls["rows"],undo=journal,menu=actual['menu'],installed_rooms=actual['rooms'],rooms=q['rooms'])
        (C.OUT/'delivery.json').write_text(json.dumps(result)+'\n')
        print('Installed and verified',pin)
    except BaseException:
        B.ROM.write_bytes(raw)
        shared.write_bytes(raw)
        assert B.check(B.ROM)==guard and script.read_bytes()==idle
        raise

if __name__=='__main__':
    main()
