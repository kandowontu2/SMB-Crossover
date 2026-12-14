"""Deliver only a qualified menu and five-room DK candidate."""
import json
from run_dk_music_1213 import B,C,H,run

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
    jr=exports['DkActive']==0x6f4f
    assert len(q['menu'])==14 and len(q['rooms'])==9+jr
    assert len({r['dk']['hash'] for r in q['rooms'][:5]})==5
    for r in q['rooms'][5:]:assert not r['dk']['ticks']
    assert not guard['matching_patch_files']
    journal=[]
    for bank in range(128):
        at=16+bank*8192
        delta=[i for i in range(at,at+8192) if raw[i]!=image[i]]
        if not delta:continue
        assert bank in ((47,48,99) if jr else (47,50,63,99))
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
        actual=run(image,exports,C.MASKS,True)
        assert actual['menu']==q['menu']
        assert actual['rooms']==[r for r in q['rooms'] if r['role']==0]
        assert shared.read_bytes()==B.ROM.read_bytes()==image
        assert script.read_bytes()==idle and B.check(B.ROM)==after
        result=dict(passed=True,parent=H(raw),installed=pin,pre_guard=guard,post_guard=after,
                    undo=journal,menu=actual['menu'],installed_rooms=actual['rooms'],rooms=q['rooms'])
        (C.OUT/'delivery.json').write_text(json.dumps(result)+'\n')
        print('Installed and verified',pin)
    except BaseException:
        B.ROM.write_bytes(raw)
        shared.write_bytes(raw)
        assert B.check(B.ROM)==guard and script.read_bytes()==idle
        raise

if __name__=='__main__':
    import sys
    if '--jr' in sys.argv:import compose_dkjr_music_1213 as C
    main()
