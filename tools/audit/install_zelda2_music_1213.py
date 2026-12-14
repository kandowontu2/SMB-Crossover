"""Deliver only a qualified menu and five-room Zelda II candidate."""
import json
from run_zelda2_music_1213 import B,C,H,run

def inverse(image,journal,parent=C.PARENT):
    out=bytearray(image)
    for p in C.A.PAGES:
        at=1048592+p*1024
        out[at:at+1024]=bytes([255 if p==933 else 0])*1024
    for offset,before in journal:
        before=bytes.fromhex(before)
        out[offset:offset+len(before)]=before
    assert H(out)==parent
    return bytes(out)

def main():
    guard=B.check(B.ROM)
    raw=B.ROM.read_bytes()
    image,z,parts=C.build(raw)
    pin=H(image)
    q=json.loads((C.OUT/'candidate.json').read_bytes())
    assert H(raw)==C.PARENT and q['candidate']==pin and not q['installed']
    assert pin=='91c643aafd622570c154f84161c8e1263998c59b7ceeed9539dbde2b22f9ecdf'
    controls=json.loads((C.OUT/'controls.json').read_bytes())
    archive=C.OUT.parent/'zelda2-archive-1213'/'receipt.json'
    assert H(archive.read_bytes())=='757a8859c901ac3acc67b77a71a7b93be33fef4f5cc27106363153c1f520a661'
    assert json.loads(archive.read_bytes())['in_memory_candidate_SHA256']==pin
    assert controls['candidate']==pin and len(controls['rooms'])==9
    assert len(q['menu'])==14 and len(q['rooms'])==7
    for rows in (q['menu'],q['rooms']):
        assert len({r['driver']['hash'] for r in rows[:5]})==5
    for r in q['rooms'][5:]+controls['rooms']:assert not r['driver']['ticks']
    assert not guard['matching_patch_files']
    journal=[]
    for bank in range(256):
        at=16+bank*8192
        delta=[i for i in range(at,at+8192) if raw[i]!=image[i] and (i-1048592)//1024 not in C.A.PAGES]
        if not delta:continue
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
        actual=run(image,z,True)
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
