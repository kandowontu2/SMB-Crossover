"""Mount the frozen bbox shortcut over the qualified CF decoder nightly."""
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_bbox_default_1202 as BBox
import compose_shared_cf_service_index_1130 as CF
import compose_shared_callback_current_1130 as Previous

BASE=BBox.PARENT
PARENT='9bcdafeb9d210eb1a70846075fe3de37212b897faa1d8122f22795e730d31754'
CANDIDATE='f79b2e30881832f26692fc0c723798531b8d44ee8b92576135539513808dbe97'
ROM=Previous.ROM
H=lambda raw:sha256(raw).hexdigest()
PROOFS={
    Path('docs/qa/shared-bbox-default-source-1202.json'):
        ('414dba079d94fed11e16bf01d440e034b497928fb783d87c33177b05f39953bc',BASE,BBox.CANDIDATE),
    Path('docs/qa/shared-cf-service-index-source-1202.json'):
        ('faaa4c09f0cf173875449ef2b27dcdeffd59637eae53fd16182f96f7c9c97004',BASE,PARENT),
}


def evidence():
    rows=[]
    for path,(digest,parent,candidate)in PROOFS.items():
        assert H(path.read_bytes())==digest,('Frozen component receipt',path)
        proof=json.loads(path.read_text())
        assert proof['passed']and proof['source_CPU_only']and not proof['Mesen']
        assert(proof['parent_SHA256'],proof['candidate_SHA256'])==(parent,candidate)
        for filename,expected in proof['bindings'].items():
            assert H(Path(filename).read_bytes())==expected,('Frozen component source',filename)
        rows.append(dict(path=path.as_posix(),SHA256=digest,parent_SHA256=parent,candidate_SHA256=candidate))
    return rows


def reference(raw=None):
    raw=ROM.read_bytes()if raw is None else bytes(raw)
    if H(raw)==BASE:return raw
    if H(raw)==CANDIDATE:raw=BBox.inverse(raw,PARENT)
    assert H(raw)==PARENT,('Expected installed shared4 or CF nightly',H(raw))
    raw=CF.inverse(raw)
    assert H(raw)==BASE
    return raw


def static_extents(raw=None):
    return BBox.static_extents()


def composition(base=None):
    base=reference(base)
    evidence()
    parent=CF.compose(base);bbox=BBox.compose(base)
    assert H(parent)==PARENT
    first=BBox.transform(parent);second=CF.compose(bbox)
    assert first==second and H(first)==CANDIDATE
    assert BBox.inverse(first,PARENT)==parent
    assert CF.inverse(first)==bbox
    assert CF.inverse(BBox.inverse(first,PARENT))==base
    assert BBox.inverse(CF.inverse(first),BASE)==base
    left={i for at,old,new in BBox.static_extents()for i in range(at,at+len(old))}
    right={i for at,old,new in CF.static_extents(base)for i in range(at,at+len(old))}
    assert not left&right
    assert all(a==b or i in left|right for i,(a,b)in enumerate(zip(base,first)))
    assert parent[CF.CARRIER:CF.CARRIER+24576]==first[CF.CARRIER:CF.CARRIER+24576]
    assert all(parent[at:at+16]==first[at:at+16]for at in CF.COOKIE_FILES)
    return dict(passed=True,base_SHA256=BASE,parent_SHA256=PARENT,
        standalone_bbox_SHA256=BBox.CANDIDATE,candidate_SHA256=CANDIDATE,
        both_orders_exact=True,both_component_and_full_inverses_exact=True,
        bbox_owned_file_bytes=len(left),CF_owned_file_bytes=len(right),overlap_bytes=0,
        all_CF_carrier_code_tables_and_both_cookies_exact=True,
        component_proofs=evidence())


def compose(raw):
    assert H(raw)==PARENT
    evidence()
    image=BBox.transform(raw)
    assert H(image)==CANDIDATE and BBox.inverse(image,PARENT)==raw
    return image


def inverse(image):
    assert H(image)==CANDIDATE
    raw=BBox.inverse(image,PARENT)
    assert H(raw)==PARENT and compose(raw)==image
    return raw
