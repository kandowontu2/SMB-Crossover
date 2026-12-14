"""Install the verified candidate and reproduce 1-1 from Downloads."""
from run_arthur_music_1214 import rooms,B,A,json,H
from compose_arthur_music_1214 import CD,OUT,ROOT,ROM,build,S,CHR
def recover(image):
    out=bytearray(image)
    out[CHR+412*1024:CD.END]=(ROOT/'chr/characters/chip-dale.chr').read_bytes()[:13*1024]
    out[S.EXT:S.EXT+512]=S.assemble()['images']['EXT'].ljust(512,b'\0')
    return out
def inverse(image,journal):
    data=recover(image)
    for addr,before in journal:data[addr:addr+len(before)//2]=bytes.fromhex(before)
    assert H(data)==CD.PARENT
    return bytes(data)
def main():
    raw=ROM.read_bytes()
    assert H(raw)==CD.PARENT
    image,z=build(raw)
    pin=H(image)
    def proof(name):
        r=json.loads((ROOT/f'docs/qa/{name}-1214.json').read_bytes())
        assert r['candidate']==pin,name
        return r
    assert len(proof('arthur-loader')['rows'])==8
    rows=proof('arthur-menu')['rows']
    assert len(rows)==14 and all(r['driver']['mask']==7 for r in rows)
    areas=proof('arthur-rooms')['rows']
    assert len({r['driver']['hash'] for r in areas})==5
    regression=proof('arthur-regression')
    assert regression['passed'] and regression['differences']==[] and len(regression['rows'])==67
    journal=[]
    out=recover(image)
    for bank in range(128):
        base=16+bank*8192
        diff=[i for i in range(base,base+8192)if out[i]!=raw[i]]
        if not diff:continue
        assert bank in (14,50,66,80,99,102),bank
        a=b=diff[0]
        for i in diff[1:]:
            if i>b+3:
                journal.append([a,raw[a:b+1].hex()])
                a=i
            b=i
        journal.append([a,raw[a:b+1].hex()])
    assert inverse(image,journal)==raw
    guard=B.check(ROM)
    target=B.SHARED/'candidate.nes'
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and not guard['matching_patch_files']
    assert target.read_bytes()==ROM.read_bytes()==raw
    try:
        ROM.write_bytes(image)
        target.write_bytes(image)
        after=B.check(ROM)
        assert after['ROM_sha256']==pin and not after['matching_patch_files']
        actual=rooms(image,installed=True)
        assert actual==areas[:1] and script.read_bytes()==idle
        assert target.read_bytes()==ROM.read_bytes()==image
        receipt=dict(installed=pin,parent=CD.PARENT,pre_guard=guard,post_guard=after,undo=journal,
                     installed_rooms=actual,passed=True,scope='Installed 1-1 opening. Candidate area fixtures, music cues and prior menu traces. Three native channels with adapted events.')
        (OUT/'delivery.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print('Installed and verified',pin)
    except BaseException:
        ROM.write_bytes(raw)
        target.write_bytes(raw)
        assert B.check(ROM)==guard
        raise
if __name__=='__main__':main()
