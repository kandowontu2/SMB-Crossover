"""Exact14B literal child inside the shared-fetch512B packet."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import study_music_literal_inline_1221 as Frozen

H=lambda b:sha256(b).hexdigest()
STUDY_SHA='af7160c57686274f3abdf02d30b05e5c1ca4342c9e026d5e07e3cdc15abcf715'


@lru_cache(maxsize=1)
def program():
    assert H(Path(Frozen.__file__).read_bytes())==STUDY_SHA
    return Frozen.program()


def record(raw):
    raw=bytes(raw);assert len(raw)==2097168;p=program();at,old,new=p['record']
    assert raw[at:at+512]in(old,new),'Exact shared-fetch/literal-inline packet required'
    helper=Frozen.S.Token.Reader.L.W.Routes.S.M
    hook=helper.off(14,0xa2ec);assert raw[hook:hook+660]==p['before']['images']['HOOK']
    return dict(offset=at,before_hex=old.hex(),after_hex=new.hex())


def transform(raw,reverse=False):
    raw=bytes(raw);r=record(raw);data=bytes.fromhex(r['before_hex']if reverse else r['after_hex']);at=r['offset']
    return raw[:at]+data+raw[at+512:]


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
