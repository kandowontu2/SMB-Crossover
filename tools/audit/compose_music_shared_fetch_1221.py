"""Strict source-packet child of the delivered generic token/copy loader."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import study_music_shared_fetch_1221 as Frozen

H=lambda b:sha256(b).hexdigest()
STUDY_SHA='5df874bfb5bdfd9f5ca6cc3f4fd04d3b883bcbc60efb98d145b560f7544329c0'


@lru_cache(maxsize=1)
def program():
    assert H(Path(Frozen.__file__).read_bytes())==STUDY_SHA
    normalized,_=Frozen.Pin.read();return Frozen.program(normalized)


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168;p=program();at,old,new=p['source_record']
    assert raw[at:at+512]in(old,new),'Exact delivered/shared-fetch512B packet required'
    hook=Frozen.Token.Reader.L.W.Routes.S.M.off(14,0xa2ec)
    assert raw[hook:hook+660]==p['before']['images']['HOOK']
    return raw[:at]+(old if reverse else new)+raw[at+512:]


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
