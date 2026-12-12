"""Rebuild from the installed image in a fresh process with no cached previous ROM."""
import json
from pathlib import Path
import install_tmnt_music_1212 as Delivery

C,H=Delivery.C,Delivery.H
OUT=C.ROOT/'build/tmnt-reopen-1212/receipt.json'


def main():
    image=C.ROM.read_bytes()
    assert H(image)==Delivery.PIN
    prior=C.parent()
    regenerated=C.compose(prior)
    assert image==regenerated and C.inverse(image)==prior
    _,proofs=Delivery.qualify(prior,regenerated)
    assert C.ROM.read_bytes()==image
    q=dict(passed=True,source_only=True,installed_SHA256=H(image),parent_SHA256=H(prior),
           regenerated_SHA256=H(regenerated),proof_SHA256=proofs,ROM_writes=0,
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,Delivery.__file__)})
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Reproduced from installed image in a new process',H(image))


if __name__=='__main__':main()
