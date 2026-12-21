"""Strict480B Elias child of the separately qualified CF472 prefix."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import study_cf_elias_accumulator_1221 as Frozen

H=lambda b:sha256(b).hexdigest()
AT=Frozen.Parent.AT
SOURCE_SHA='df7021421320a2710562cc9a287672592b757ec1c9ab55994add4bd66216b89d'
OLD_PREFIX_SHA='4221a13b4badb867c47993d2880db4ac2e962dc93479314e4edf96b2f1617023'
NEW_PREFIX_SHA='3312c4127e3b64b8205c98cebd20d88c338fa034360187fba36f5e49883ee42c'


@lru_cache(maxsize=1)
def program():
    assert H(Path(Frozen.__file__).read_bytes())==SOURCE_SHA
    old,new,layout=Frozen.program();assert layout['new_code_bytes']==480
    footer=Frozen.Parent.FOOTER
    assert H(old[0]+footer)==OLD_PREFIX_SHA and H(new[0]+footer)==NEW_PREFIX_SHA
    return old,new


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168
    (old,_),(new,_)=program();footer=Frozen.Parent.FOOTER
    assert raw[AT:AT+512]in(old+footer,new+footer),'Exact CF472/Elias480 prefix required'
    assert H(raw[AT+512:AT+24576])==Frozen.Parent.Frozen.Fast.TAIL_SHA
    assert all(raw[at:at+16]==Frozen.Parent.Frozen.Fast.COOKIE for at in Frozen.Parent.Frozen.Fast.COOKIE_SITES)
    return raw[:AT]+(old if reverse else new)+raw[AT+480:]


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
