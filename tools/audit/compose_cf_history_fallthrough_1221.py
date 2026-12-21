"""Exact472B CF history fallthrough child; byte-local, no allocation or IO."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import study_cf_literal_batch_layout_1221 as Frozen

H=lambda b:sha256(b).hexdigest()
AT=Frozen.Fast.AT
LAYOUT_SHA='ed16aad98d0baf297e940c687a2742029744b1132636519d8f1c2cdde9fd8f03'
CURRENT_SHA='b227e39bced8f38df07a26aa0c5d4c7e594003c9b5d2ce6c650bac1060ea7387'
OLD_PREFIX_SHA='78ec056e7ec3ac14ac874666550a809415e8feb3e6209cd11fb8a732f1c73157'
NEW_PREFIX_SHA='4221a13b4badb867c47993d2880db4ac2e962dc93479314e4edf96b2f1617023'
FOOTER=bytes.fromhex('a7000eac3d0fb0fb0effffffffffffff00008000c0000cffffffffffffffffff')


@lru_cache(maxsize=1)
def program():
    assert H(Path(Frozen.__file__).read_bytes())==LAYOUT_SHA
    assert H(Path(Frozen.Current.__file__).read_bytes())==CURRENT_SHA
    old,oldlabels,source,symbols=Frozen.parent()
    text=Frozen.sources(source)[0]
    code,labels=Frozen.Stream.Z.Base.Asm.assemble(text,Frozen.Stream.ORIGIN,symbols)
    assert len(old)==480 and len(code)==472 and len(FOOTER)==32
    new=code.ljust(480,b'\xff')
    assert H(old+FOOTER)==OLD_PREFIX_SHA and H(new+FOOTER)==NEW_PREFIX_SHA
    return (old,oldlabels),(new,labels)


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168
    (old,_),(new,_)=program()
    assert raw[AT:AT+512]in(old+FOOTER,new+FOOTER),'Exact current/child CF prefix required'
    assert H(raw[AT+512:AT+24576])==Frozen.Fast.TAIL_SHA
    assert all(raw[at:at+16]==Frozen.Fast.COOKIE for at in Frozen.Fast.COOKIE_SITES)
    replacement=old if reverse else new
    return raw[:AT]+replacement+raw[AT+480:]


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
