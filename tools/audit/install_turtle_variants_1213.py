"""Install the tested candidate, replay all 56 choices directly from Downloads."""
from pathlib import Path
import json
import compose_turtle_variants_1213 as Build
import run_turtle_variants_1213 as Test

B,H=Test.B,Test.H
PIN='00b68b6c6e0cf9e0796f8af43e3e61fee86077a298c702a6b32dd97f44e092dd'
OUT=Build.ROOT/'build/turtle-delivery-1213/receipt.json'

def main():
    raw=B.ROM.read_bytes()
    image=Build.compose(raw)
    assert H(image)==PIN and Build.inverse(image)==raw
    proofs={}
    for key in ('selector','scores','compose','irq','candidate','rooms'):
        p=Build.ROOT/f'build/turtle-{key}-1213/receipt.json'
        if not p.exists():p=Build.ROOT/f'docs/qa/turtle-{key}-1213.json'
        data=proofs[key]=json.loads(p.read_bytes())
        assert data['passed']
        if key in ('compose','irq','rooms'):assert data['candidate']==PIN
    for name,digest in proofs['compose']['bindings'].items():
        assert H(Path(__file__).with_name(name).read_bytes())==digest,name
    assert len(proofs['rooms']['rows'])==8 and proofs['irq']['cuts']==1824
    candidate=proofs['candidate']
    assert candidate['sha256']==PIN and candidate['distinct']==15 and len(candidate['characters'])==4
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==B.ROM.read_bytes()==raw
    before=B.check(B.ROM)
    assert not before['matching_patch_files']
    try:
        B.ROM.write_bytes(image)
        target.write_bytes(image)
        assert not B.check(B.ROM)['matching_patch_files']
        assert B.ROM.read_bytes()==target.read_bytes()==image
        actual=Test.run(image,installed=True)
        assert actual['characters']==candidate['characters']
        after=B.check(B.ROM)
        assert not after['matching_patch_files'] and script.read_bytes()==idle
        assert B.ROM.read_bytes()==target.read_bytes()==image
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(dict(passed=True,installed=PIN,prior=H(raw),pre_guard=before,
            post_guard=after,choices=56,distinct=actual['distinct'],exact_menu_replay=True))+'\n')
    except BaseException:
        B.ROM.write_bytes(raw)
        target.write_bytes(raw)
        assert B.ROM.read_bytes()==raw and B.check(B.ROM)==before
        raise

if __name__=='__main__':main()
