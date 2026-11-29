"""Shared complete header pairing over the current5aad Prince/renderer nightly.

One existing68B internal envelope and six retargets; no new storage/state.
The full32-byte comparison stays mandatory. Root owns native verification.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import inspect_shared_header_pair_1130 as Headers
import check_shared_header_pair_1130 as Check
import audit_shared_header_ingress_1130 as Ingress

PARENT=Headers.CURRENT
BASE=Path('build/prince-shared-renderer-1130/candidate.nes')
CANDIDATE='a07d0213cc1c489468e78d669a7068f3cde66ebf16dcffd72eda366a07344e3e'
H=lambda b:sha256(b).hexdigest()


def transform(raw,reverse=False):
    assert len(raw)==2097168
    out=bytearray(raw)
    for pc,before,after,_ in Headers.changes()[0]:
        if reverse:before,after=after,before
        at=Headers.off(65,pc)
        assert raw[at:at+len(before)]==before,hex(pc)
        out[at:at+len(after)]=after
    return bytes(out)


def compose(raw):
    assert H(raw)==PARENT
    image=transform(raw)
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image):
    raw=transform(image,True)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def qualify(parent):
    assert H(parent)==PARENT
    image=compose(parent)
    assert inverse(image)==parent
    proof=dict(component=Headers.proposal(parent)[1],ingress=Ingress.inspect(parent))
    proof['unit_CPU']=Headers.check(parent,image,Headers.changes()[1])
    proof['lifecycle_CPU'],cuts=Check.lifecycle(parent,image,full=True)
    proof['interrupts']=Check.interrupts(parent,cuts)
    assert inverse(image)==parent
    owned=set()
    for pc,before,_,_ in Headers.changes()[0]:owned.update(range(Headers.off(65,pc),Headers.off(65,pc)+len(before)))
    changed={i for i,(a,b)in enumerate(zip(parent,image))if a!=b}
    assert changed<=owned
    return image,dict(proof,passed=True,parent_SHA256=H(parent),candidate_SHA256=H(image),
        inverse_exact=True,all_unowned_bytes_exact=True,
        changed_bytes=len(changed),outputs=2,Mesen=False,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),
        source_dependencies={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(Headers,Check,Ingress)})


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',required=True,type=Path)
    ap.add_argument('--parent',type=Path,default=BASE)
    args=ap.parse_args()
    image,proof=qualify(args.parent.read_bytes())
    args.output.mkdir(exist_ok=True)
    candidate=args.output/'candidate.nes'
    if candidate.exists():assert candidate.read_bytes()==image
    else:candidate.write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('SHARED_HEADER_CANDIDATE '+json.dumps({k:proof[k]for k in('passed','parent_SHA256','candidate_SHA256',
        'source_SHA256','inverse_exact','changed_bytes','outputs','Mesen')}|dict(
            unit_cases=proof['unit_CPU']['total_cases'],
            lifecycle={k:v for k,v in proof['lifecycle_CPU'].items()if k not in('actual_public_call_rows','actual_ingress_edges')},
            interrupts=proof['interrupts'])),flush=True)
