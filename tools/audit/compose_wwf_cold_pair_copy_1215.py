"""Strict local same70B WWF cold-copy child; qualification is separate.

Pure compose/inverse accept disjoint descendants and never read an installed
ROM, recover an older image, change a cookie or emit cartridge files.
"""
from hashlib import sha256

BANK=96
START,END=0xdd46,0xdd8c
AT=16+BANK*8192+(START&8191)
OLD=bytes.fromhex('ad07209103c8d0f8e604cad0f3a50438e90485042021dea204ad0720d103f0034cbfddc8d0f3e604cad0eee605a505c918f00ba504c9c0d0c2e6064c35dd20fadeb0034cbfdd')
NEW=bytes.fromhex('ad07209103c8ad07209103c8d0f2e604cad0eda50438e90485042021dea204ad0720d103d053c8d0f6e604cad0f1e605a505c918f00ba504c9c0d0bfe6064c35dd20fade9033')
assert len(OLD)==len(NEW)==END-START==70
H=lambda b:sha256(b).hexdigest()
OLD_SHA='8215bffec5e775e1651c2b9be5e78e013a6004c0e89bb09686c85b4b3ed8a32e'
NEW_SHA='91d090ac4c4889c0fc25f6f37f47df3714d67629e78241f80a480e5c0e1c776d'
assert H(OLD)==OLD_SHA and H(NEW)==NEW_SHA


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168
    actual=raw[AT:AT+70]
    assert actual in(OLD,NEW),'Exact old or new WWF70B cold-copy envelope required'
    following=OLD if reverse else NEW
    if actual==following:return raw
    return raw[:AT]+following+raw[AT+70:]


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
