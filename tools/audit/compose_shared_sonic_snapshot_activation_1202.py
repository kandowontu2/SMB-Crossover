"""Sonic rollback: synchronize at activation, then retain the mutable ranges.

Only the existing Sonic packet code and its complete16-byte cookie change.
The original RestoreFrame, SaveSMC, public entries and authenticated loaders
remain byte-exact. This module writes no ROM or other output.
"""
from hashlib import sha256

PARENT = '84cf6c64c37f79eb5e08900e10470b5aaa411f1c4df5e50af0ba7f29a7bad2de'
CANDIDATE = 'd7371ba942f568db52703f04efe8306fc08401dea5dd23f0c506df5c07af4510'
CHR = 1048592
COOKIE_AT = 1034472
CODE_PAGES = (*range(321,328),330)
PACKET_PAGES = CODE_PAGES + (328,333,334,224,226)
PACKET_HASHES = (
    'f3b091ef889ed6652f0b7870c17e448710a7440556f53a21d722b3ffed4d435a',
    '98167db2c5b20c06ad40826f9f845b0b7ce9b8c2d314a49ae7a33ff235d722fb')
COOKIES = (bytes.fromhex('a72b01f3b091ef889ed6652f0b7870c1'),
           bytes.fromhex('a72b0198167db2c5b20c06ad40826f9f'))
NATIVE_C1 = 'a59ce1e2a8b81a4a6d217b0a7908dc000b021b4d74e7de65d9e445911df16178'
RESTORE = bytes.fromhex('a200bd00c29d00c0e8e0b4d0f5a201bdb4c29d83b5bdb6c29d93b5ca10f160')
SAVE_SMC = bytes.fromhex('a201bd83b59db4c2bd93b59db6c2ca10f160')
FIRST = bytes.fromhex('a205bd10c09d10c2bd20c09d20c2bdaec09daec2ca10eb305f')
SYNC = bytes.fromhex('8d5907a2b44cc7bc')
SECOND = bytes.fromhex('a217bd30c09d30c2bd48c09d48c2bd60c09d60c2bd80c09d80c2bd98c09d98c2ca10df384cd1bc')
SYNC_LOOP = bytes.fromhex('cabd00c09d00c28ad0f6')
OMITTED = tuple(range(0x10))+tuple(range(0x16,0x20))+tuple(range(0x26,0x30))+tuple(range(0x78,0x80))

# FIRST exits with XFF/N1; its BMI replaces a same-cycle JMP. Eight freed
# bytes preserve the original PlayerSize store and enter a bounded sync.
# DEX/TXA/BNE copies indices179..0 without relying on their signed range.
# The sync then falls into the unchanged SaveSMC and its original RTS.
EDITS = (
    (330,0x0C7,bytes.fromhex('00c09d00c2e8e0b4d0f5'),SYNC_LOOP,'retired copy tail'),
    (330,0x318,bytes.fromhex('8d5907'),bytes.fromhex('2029da'),'constructor store hook'),
    (334,0x210,bytes.fromhex('a22cbd00c09d00c2bd2dc09d2dc2bd5ac09d5ac2bd87c09d87c2ca10e5384cd1bc'),
     FIRST+SYNC,'existing33-byte snapshot'),
    (334,0x288,b'\xff'*39,SECOND,'39-byte feedback suffix'),
)


def H(data):
    return sha256(data).hexdigest()


def page(raw, number):
    at = CHR+number*1024
    return raw[at:at+1024]


def kernel(raw):
    return b''.join(page(raw,n) for n in CODE_PAGES)


def payload(raw):
    return b''.join(page(raw,n) for n in PACKET_PAGES)


def static_extents(raw=None):
    return tuple((CHR+pg*1024+offset,old,new) for pg,offset,old,new,_ in EDITS) + (
        (COOKIE_AT,COOKIES[0],COOKIES[1]),)


def guard(raw, reverse=False):
    assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    index = int(reverse)
    assert H(payload(raw))==PACKET_HASHES[index], 'Exact Sonic code/data/art packet'
    assert raw[COOKIE_AT:COOKIE_AT+16]==COOKIES[index]
    assert COOKIES[index]==b'\xa7\x2b\x01'+sha256(payload(raw)).digest()[:13]
    assert H(raw[16+65*8192:16+66*8192])==NATIVE_C1, 'Authenticated public loader/checker'
    code = kernel(raw)
    assert code[0x1CE3:0x1D02]==RESTORE
    assert code[0x1CD1:0x1CE3]==SAVE_SMC
    assert code[0x1CC4:0x1CC7]==bytes.fromhex('4c10da')
    assert code[0x1DB8:0x1DBB]==bytes.fromhex('20bbbe')
    assert code[0x1DBB:0x1DBE]==bytes.fromhex('ad1ac1')
    assert code[0x1F0E:0x1F18]==bytes.fromhex('a9018db4c08d19c1a900')
    assert code[0x1F1B]==0x60


def transform(raw, reverse=False):
    raw=bytes(raw);guard(raw,reverse)
    image=bytearray(raw)
    for at,old,new in static_extents():
        before,after=(new,old) if reverse else (old,new)
        assert len(before)==len(after) and raw[at:at+len(before)]==before
        image[at:at+len(after)]=after
    image=bytes(image);guard(image,not reverse)
    return image


def compose(raw):
    assert H(raw)==PARENT, 'Exact installed84cf parent'
    image=transform(raw)
    assert H(image)==CANDIDATE
    return image


def inverse(image, expected_parent=None):
    raw=transform(image,True)
    assert transform(raw)==image
    if expected_parent is not None:
        assert H(raw)==(expected_parent if isinstance(expected_parent,str) else H(expected_parent))
    if H(image)==CANDIDATE:assert H(raw)==PARENT
    return raw
