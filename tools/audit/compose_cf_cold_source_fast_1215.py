"""Strict local CF476->480 source-reader child; qualification is separate.

Only the existing512B prefix changes. No installed-parent dependency,
encoder, cartridge output, archive shift, new cookie or storage allocation.
Undo this child before reversing the older CF476 history-batch layer.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import study_cf_cold_source_fast_1215 as Frozen

H=lambda b:sha256(b).hexdigest()
AT=Frozen.AT
PROTOTYPE_SHA='08e509b944d52c50aea5816a1ef2e7171304a99fda83399722dc41401ad1905c'
OLD_SHA='50ecc8b6d53fc2702f69c77f5ee5caba2700a2d094ec7e2bb3f95f88b405cbb4'
NEW_SHA='afe5dd5dd36bec98b8ce011ea4ddb8fdbae15f44e0a8564069eb51aa8d7de11f'
TAIL_SHA=Frozen.Parent.TAIL_SHA
COOKIE=Frozen.Parent.COOKIE
COOKIE_SITES=Frozen.Parent.COOKIE_SITES


@lru_cache(None)
def program():
    assert H(Path(Frozen.__file__).read_bytes())==PROTOTYPE_SHA
    prefixes,layouts=Frozen.programs()
    assert tuple(map(H,prefixes))==(OLD_SHA,NEW_SHA)
    assert prefixes[0][480:]==prefixes[1][480:]
    assert [q['code_bytes']for q in layouts]==[476,480]
    return prefixes,layouts


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168
    (old,new),_=program();actual=raw[AT:AT+512]
    assert actual in(old,new),'Exact current CF476 or CF480 prefix required'
    assert H(raw[AT+512:AT+24576])==TAIL_SHA,'Current v7 compressed/body/shot tail required'
    assert all(raw[at:at+16]==COOKIE for at in COOKIE_SITES),'Both current full external CFv7 cookies'
    target=old if reverse else new
    return raw if actual==target else raw[:AT]+target+raw[AT+512:]


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
