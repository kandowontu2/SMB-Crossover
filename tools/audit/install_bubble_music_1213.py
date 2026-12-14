"""Deliver only a qualified menu and ten-room Bubble Bobble candidate."""
import json
from run_bubble_music_1213 import B,C,H,run

import component_metroid_merge_1213 as Merge

def recover(image):
    from check_metroid_reclaim_1213 import W
    out=bytearray(image)
    a=C.off(15,0xb000)
    out[a:a+4096]=W.Symbols.bundle()['raw'][a:a+4096]
    return out

def inverse(image,journal,parent=C.PARENT):
    out=recover(image)
    for offset,before in journal:
        before=bytes.fromhex(before)
        out[offset:offset+len(before)]=before
    out=Merge.inverse(bytes(out))
    assert H(out)==parent
    return bytes(out)

def main():
    guard=B.check(B.ROM)
    raw=B.ROM.read_bytes()
    image,exports=C.build(raw)
    merged=Merge.build(raw)
    pin=H(image)
    q=json.loads((C.OUT/'candidate.json').read_bytes())
    assert H(raw)==C.PARENT and q['candidate']==pin and not q['installed']
    assert pin=='a1609d86b8653ed3ddcb7bf8b2830095b396e4b66b8eb2529ed871e721df6789'
    assert H(merged)=='8f3367618deca3a5528bdcd3234731ea09c11fc6f6d113b0b12b2f0030d776e9'
    assert H((C.OUT.parent/'metroid-merge-1213/receipt.json').read_bytes())=='94f01fd0b17ac0ee610e4fed171fa9538f19d5e65c27a5ab8dd2f5bb53f82547'
    proof=json.loads((C.OUT.parent/'bubble-music-1213/component.json').read_bytes())
    assert proof['passed'] and proof['source_recipe_SHA256']==H((C.ROOT/'tools/audit/component_bubble_music_1213.py').read_bytes())
    controls=json.loads((C.OUT.parent/'bb-controls-1213/comparison.json').read_bytes())
    regression=json.loads((C.OUT/'regression.json').read_bytes())
    assert regression['passed'] and regression['parent']==C.PARENT and regression['candidate']==pin
    assert len(regression['rows'])==56 and not regression['differences']
    assert controls['image']==pin and len(controls['rooms'])==10 and len(controls['menu'])==32
    assert all(not r['old'] and r['apu'] for r in controls['rooms'])
    assert len(q['menu'])==28 and len(q['rooms'])==10 and len(q['motion'])==8
    for name in ('BUB','BOB'):
        assert len({r['driver']['requests'][-1] for r in q['rooms'] if r['name']==name})==5
    assert not guard['matching_patch_files']
    journal=[]
    restored=recover(image)
    for bank in range(128):
        at=16+bank*8192
        delta=[i for i in range(at,at+8192) if merged[i]!=restored[i]]
        if not delta:continue
        assert bank in (14,18,50,99)
        a=b=delta[0]
        for pos in delta[1:]:
            if pos>b+12:
                journal.append([a,merged[a:b+1].hex()])
                a=pos
            b=pos
        journal.append([a,merged[a:b+1].hex()])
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
                    controls=controls["rooms"],undo=journal,menu=actual['menu'],installed_rooms=actual['rooms'],
                    rooms=q['rooms'],motion=q['motion'])
        (C.OUT/'delivery.json').write_text(json.dumps(result)+'\n')
        print('Installed and verified',pin)
    except BaseException:
        B.ROM.write_bytes(raw)
        shared.write_bytes(raw)
        assert B.check(B.ROM)==guard and script.read_bytes()==idle
        raise

if __name__=='__main__':
    main()
