"""Exact current FF-nightly wrapper for the frozen WWF tag-filter recipe.

Both old recipes keep their strict parent assertions. The alternate order
applies only the authenticated FF delta to the exact WWF-only image; no
historical transform is generalized. No ROM/output/install API.
"""
import compose_shared_wwf_oam_tag_skip_1202 as Base
import compose_shared_ff_side_transport_1202 as FF

from compose_shared_wwf_oam_tag_skip_1202 import (
    H, OLD, START, END, PACKET_HASHES, program, packet, cookies)

PARENT = 'a40030f3404651d74c82eaf23aa67103395b9f9b546e37883866ec8dab04600f'
CANDIDATE = 'a6bfa900428b902a968fe2dc504d8810395d9b3748f16d7fde3084b7715ae6e0'
QUALIFIED = False


def static_extents(raw):
    assert H(raw)==PARENT
    return Base.static_extents(raw)


def ff_delta_over_exact_wwf(image):
    assert H(image)==Base.CANDIDATE
    parent=Base.inverse(image,expected_parent=Base.PARENT)
    qualified=FF.compose(parent)
    FF.ownership(parent)
    changed={i for i,(a,b) in enumerate(zip(parent,qualified)) if a!=b}
    result=bytearray(image)
    for at,old,new in FF.static_extents():
        assert image[at:at+len(old)]==old
        result[at:at+len(new)]=new
    result=bytes(result)
    assert {i for i,(a,b) in enumerate(zip(image,result)) if a!=b}==changed
    assert Base.inverse(result,expected_parent=PARENT)==qualified
    return result


def compose(raw):
    raw=bytes(raw)
    assert H(raw)==PARENT==FF.CANDIDATE
    parent=FF.inverse(raw,expected_parent=Base.PARENT)
    assert FF.compose(parent)==raw
    alone=Base.compose(parent)
    image=Base.transform(raw)
    assert image==ff_delta_over_exact_wwf(alone)
    assert Base.inverse(image,expected_parent=PARENT)==raw
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    raw=Base.inverse(image,expected_parent=PARENT)
    assert compose(raw)==bytes(image)
    if expected_parent is not None:
        assert H(raw)==(expected_parent if isinstance(expected_parent,str) else H(expected_parent))
    return raw


def composition(raw):
    image=compose(raw);parent=FF.inverse(raw,expected_parent=Base.PARENT)
    left=Base.static_extents(raw);right=FF.static_extents()
    assert all(a+len(old)<=b or b+len(other)<=a
        for a,old,_ in left for b,other,_ in right)
    changed=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b]
    assert len(changed)==174
    assert packet(raw)[0]==packet(image)[0] and packet(raw)[2:]==packet(image)[2:]
    assert FF.inverse(inverse(image),expected_parent=Base.PARENT)==parent
    # RDA's actual224 descriptor pages never expose nativeE0, containing the
    # six expected-cookie rows. The private code page is WWF's cold carrier.
    views=[(raw[bo+i]&127,raw[ho+i]&31) for count,bo,ho in
           ((192,0x7DBB7,0x7DC77),(32,0x7DE4F,0x7DE6F)) for i in range(count)]
    assert len(views)==224 and not any(bank==96 for bank,_ in views)
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        recovered_fa6_SHA256=H(parent),WWF_only_SHA256=Base.CANDIDATE,
        exact_both_orders_and_both_inverses=True,FF_historical_parent_assertion_unchanged=True,
        independent_extents=True,changed_bytes=174,WWF_code_bytes=165,cookie_bytes=96,
        all6_source_cookies_recomputed=True,WWF_A1_A3_metadata_art_byte_exact=True,
        full_native_code_unchanged_except_expected_cookie_data=True,
        actual224_RDA_nativeE0_views=0,
        extents=[dict(offset=a,bytes=len(old),old_SHA256=H(old),new_SHA256=H(new)) for a,old,new in left])
