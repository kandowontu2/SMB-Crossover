"""Deliver only the joined Quick music image after native playback verification."""
import json
from pathlib import Path
import check_quick_music_1213 as Source
import run_quick_combined_1213 as Check

B,C,H=Check.B,Check.C,Check.H
PIN='d908c53272151bbb1030ef389f5f5c42965c063f09f55b37094bac383934f761'

def main():
    before=B.check(B.ROM)
    raw=B.ROM.read_bytes()
    image=C.compose(raw)
    assert H(raw)==C.PARENT and H(image)==PIN
    src,menu,combined=[json.loads((C.OUT/(k+'.json')).read_bytes()) for k in ('source','menu','combined')]
    assert src['passed'] and menu['passed'] and combined['passed']
    assert src['candidate']==menu['sha']==combined['sha']==PIN
    assert Source.reverse(image,src['undo'])==raw
    for name,digest in src['sources'].items():
        assert H(Path(__file__).with_name(name).read_bytes())==digest
    assert list(map(len,menu['rows'].values()))==[14]*3
    assert len(combined['rooms'])==8 and len(combined['effects'])==24
    shared,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and shared.read_bytes()==B.ROM.read_bytes()==raw
    assert not before['matching_patch_files'] and before==B.check(B.ROM)
    try:
        B.ROM.write_bytes(image)
        shared.write_bytes(image)
        after=B.check(B.ROM)
        assert not after['matching_patch_files'] and after['ROM_sha256']==PIN
        assert B.ROM.read_bytes()==shared.read_bytes()==image
        actual=Check.run(image,True)
        assert actual['effects']==combined['effects']
        assert actual['rooms']==[r for r in combined['rooms'] if r['role']==0]
        rows=Check.Test.run(image,B.ROM,(43,))
        assert rows['43']==menu['rows']['43']
        assert script.read_bytes()==idle and B.check(B.ROM)==after
        assert B.ROM.read_bytes()==shared.read_bytes()==image
        result=dict(passed=True,installed=PIN,pre_guard=before,post_guard=after,
            exact_menu_choices=14,exact_sfx_choices=24,exact_openings=actual['rooms'])
        (C.OUT/'delivery.json').write_text(json.dumps(result)+'\n')
    except BaseException:
        B.ROM.write_bytes(raw)
        shared.write_bytes(raw)
        assert B.check(B.ROM)==before and script.read_bytes()==idle
        raise

if __name__=='__main__':main()
