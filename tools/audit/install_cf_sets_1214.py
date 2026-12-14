"""Require full member/area coverage and launch all four from Downloads."""
from cf_area_sets_1214 import S,C,R,OUT,PIN,SETS,Z,build,json
B=R.B

def main():
    raw=B.ROM.read_bytes()
    assert S.H(raw)==PIN
    image=build(raw)
    pin=S.H(image)
    proof=json.loads((OUT/'proof.json').read_bytes())
    assert proof['candidate']==pin and build(image,True)==raw
    assert len(proof['menu'])==56 and len(proof['rooms'])==20
    for k,name in enumerate(C.NAMES):
        for role in range(14):
            d=proof['menu'][(3-k)*14+role]['driver']
            assert d['requests'][-1]==SETS[k][role] and d['pitch']
        for role in range(5):
            r=proof['rooms'][5*k+role]
            assert (r['name'],r['role'])==(name,role) and r['driver']['requests'][0]==SETS[k][role]
    target=B.SHARED/'candidate.nes'
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files'] and target.read_bytes()==raw==B.ROM.read_bytes()
    try:
        B.ROM.write_bytes(image)
        target.write_bytes(image)
        after=B.check(B.ROM)
        assert after['ROM_sha256']==pin and not after['matching_patch_files']
        rows=R.run(image,Z,brief=True,installed=True,game_only=True,sets=SETS)['rooms']
        assert rows==proof['rooms'][::5] and B.ROM.read_bytes()==target.read_bytes()==image
        result=dict(parent=PIN,installed=pin,pre_guard=guard,post_guard=after,sets=dict(zip(C.NAMES,SETS)),
                    installed_rooms=rows,passed=True,scope='Candidate menu 56 and 20 room openings. Downloads four 1-1 openings.')
        (OUT/'delivery.json').write_text(json.dumps(result,indent=2)+'\n')
        print('Verified',pin)
    except BaseException:
        target.write_bytes(raw)
        B.ROM.write_bytes(raw)
        raise
if __name__=='__main__':main()
