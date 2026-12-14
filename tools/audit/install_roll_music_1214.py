"""Verify installed Roll music, Quick Man and Bass before releasing the shared file."""
from roll_music_1214 import B,H,OUT,PIN,ROLL,build,verify,json
def main():
    raw=B.ROM.read_bytes()
    assert H(raw)==PIN
    image=build(raw)
    assert build(image,True)==raw
    proof=json.loads((OUT/'proof.json').read_bytes())
    assert proof['candidate']==H(image) and len(proof['rooms'])==11
    assert all(len(proof['menu'][str(i)])==14 for i in (17,18,43))
    guard=B.check(B.ROM)
    target=B.SHARED/'candidate.nes'
    assert not guard['matching_patch_files'] and target.read_bytes()==raw==B.ROM.read_bytes()
    try:
        B.ROM.write_bytes(image)
        target.write_bytes(image)
        after=B.check(B.ROM)
        assert after['ROM_sha256']==H(image) and not after['matching_patch_files']
        actual=verify(image,installed=True)
        assert actual['menu']['18']==proof['menu']['18']
        assert actual['rooms']==proof['rooms'][::5]
        assert target.read_bytes()==B.ROM.read_bytes()==image
        receipt=dict(parent=PIN,installed=H(image),tracks=ROLL,pre_guard=guard,post_guard=after,
                     passed=True,downloads=actual,scope='14 Roll menu cues plus three 1-1 openings on Downloads.')
        (OUT/'delivery.json').write_text(json.dumps(receipt)+'\n')
        print('Verified',H(image))
    except BaseException:
        target.write_bytes(raw)
        B.ROM.write_bytes(raw)
        raise
if __name__=='__main__':main()
