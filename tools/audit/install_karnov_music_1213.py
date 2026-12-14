"""Deliver only a qualified menu and five-room Karnov candidate."""
import json
from run_karnov_music_1213 import B,C,H,run

def recover(image):
    from check_metroid_reclaim_1213 import W
    out=bytearray(image)
    frozen=W.Symbols.bundle()['raw']
    for pc,end in [(0xa22b,0xa300),(0xa48b,0xb000)]:
        a=C.off(17,pc)
        out[a:a+end-pc]=frozen[a:a+end-pc]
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
    assert pin=='ae7eca3d789bebb6898babe71e090487d3df12e17cca729f69ba57524339c4e6'
    proof=json.loads((C.OUT.parent/'karnov-tiny-music-1213/component.json').read_bytes())
    assert proof['passed'] and proof['source_recipe_SHA256']==H((C.ROOT/'tools/audit/component_karnov_music_1213.py').read_bytes())
    assert proof['qualification']['passed'] and proof['qualification']['paired_ticks']==52032
    controls=json.loads((C.OUT/'controls.json').read_bytes())
    regression=json.loads((C.OUT/'regression.json').read_bytes())
    assert regression['passed'] and regression['parent']==C.PARENT and regression['candidate']==pin
    assert len(regression['rows'])==60 and not regression['differences']
    assert controls['candidate']==pin and len(controls['rooms'])==8
    assert all(not r['driver']['ticks'] for r in controls['rooms'])
    assert len(q['menu'])==14 and len(q['rooms'])==5
    assert len({r['driver']['hash'] for r in q['rooms']})>=3
    extra=json.loads((C.OUT.parent/'ka-controls-1213/comparison.json').read_bytes())
    baseline=json.loads((C.OUT.parent/'ka-controls-1213/baseline.json').read_bytes())
    assert extra['image']==pin and baseline['image']==C.PARENT
    assert extra['menu']==baseline['menu'] and len(extra['menu'])==32
    assert len(extra['rooms'])==10 and extra['rooms']==baseline['rooms']
    assert not guard['matching_patch_files']
    journal=[]
    restored=recover(image)
    for bank in range(128):
        at=16+bank*8192
        delta=[i for i in range(at,at+8192) if raw[i]!=restored[i]]
        if not delta:continue
        assert bank in (14,50,99,114)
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
