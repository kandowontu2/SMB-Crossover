"""Unqualified, source-disjoint FF/Rogue performance composition on b060.

No ROM writer or installer. Individual component proofs and joint execution
are required separately; exact byte commutation alone is not runtime proof.
"""
from hashlib import sha256
import compose_shared_ff_empty_contact_1204 as FF
import compose_shared_rogue_coin_walk_1204 as Rogue

PARENT=FF.PARENT
assert PARENT==Rogue.PARENT
FF_IMAGE='fb382d41f9967dda1c3404f147867fe0e87e7329e9ff888f3a0be5c3d1f5f0c7'
H=lambda b:sha256(b).hexdigest()
CANDIDATE=None
QUALIFIED=False
ROM=Rogue.ROM


def parts(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    ff=FF.compose(raw);rogue=Rogue.compose(raw)
    assert H(ff)==FF_IMAGE and H(rogue)==Rogue.CANDIDATE
    rows=[]
    for name,other,spans in [('FF',ff,[(FF.PACKET+0x1700,172),
            (FF.PACKET+0x18a0,3),(FF.COOKIE,16)]),
            ('Rogue',rogue,[(Rogue.off(Rogue.START),Rogue.END-Rogue.START)])]:
        owned=set()
        for at,n in spans:
            owned.update(range(at,at+n))
            rows.append(dict(component=name,offset=at,before=raw[at:at+n],after=other[at:at+n]))
        assert all(a==b or i in owned for i,(a,b)in enumerate(zip(raw,other)))
    rows.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return rows


def compose(raw):
    raw=bytes(raw);rows=parts(raw);images=[]
    for order in(rows,list(reversed(rows))):
        image=bytearray(raw)
        for r in order:
            at=r['offset'];assert image[at:at+len(r['before'])]==r['before']
            image[at:at+len(r['after'])]=r['after']
        images.append(bytes(image))
    assert images[0]==images[1]
    if CANDIDATE is not None:assert H(images[0])==CANDIDATE
    return images[0]


def inverse(image,expected_parent=PARENT):
    image=bytes(image);ff=bytearray(image)
    at=Rogue.off(Rogue.START);n=Rogue.END-Rogue.START
    assert image[at:at+n]==Rogue.Study.program()['code']
    ff[at:at+n]=bytes.fromhex(Rogue.OLD_HEX)
    assert H(ff)==FF_IMAGE
    raw=FF.inverse(ff)
    assert H(raw)==expected_parent and compose(raw)==image
    return raw


def describe(raw):
    image=compose(raw);assert inverse(image)==bytes(raw)
    return dict(parent_SHA256=H(raw),candidate_SHA256=H(image),
        FF_component_SHA256=FF_IMAGE,Rogue_component_SHA256=Rogue.CANDIDATE,
        inverse_exact=True,byte_commutation=True,runtime_qualified=False,
        extents=[dict(component=r['component'],offset=r['offset'],bytes=len(r['after']),
            before=r['before'].hex(),after=r['after'].hex())for r in parts(raw)])
