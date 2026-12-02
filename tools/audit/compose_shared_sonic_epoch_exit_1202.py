"""UNQUALIFIED source prototype: direct Sonic epoch-success leaf dispatch.

The existing eligibility predicates, full-auth miss path and public entries
remain. Only the successful DA7A tail,148FF bytes and full16-byte cookie change.
No new state/cache is used. Source continuation/ISR qualification must finish
before Root may treat this pinned in-memory composition as a native candidate.
"""
from functools import lru_cache
from hashlib import sha256

import compose_shared_sonic_snapshot_activation_1202 as Snapshot
import compose_shared_d5_epoch_inline_1130 as Epoch
from sonic_sms_compact_cold_worker_1110 import assemble

PARENT='d553bc2e838f9fd86cf50fdc1d17ca6444d3925660260a8afc0cd8aa70e34992'
CANDIDATE='162150086b92963695fcf40a9b39791d1eaf5744d7d7f0f73c205092086c5216'
QUALIFIED=False
ORIGIN,END=0xDAAF,0xDB43
HOOK=0xDA7A
PARENT_PACKET=Snapshot.PACKET_HASHES[1]
PACKET='b568ff7b89b0b4529033cf11e3c09f9b894c648a4341333b500a3f7f5a3391f2'
OLD_COOKIE=Snapshot.COOKIES[1]
COOKIE=bytes.fromhex('a72b01b568ff7b89b0b4529033cf11e3')
WORKER_SHA256='28e8110bd52df1b8bcfdeb4580174a37cf6f3e133697179bb731d8503447573b'
SOURCE=r'''
.segment "EXIT"
Worker:
 cpx #43
 beq Maybe
 jmp $b082
Maybe:
 tsx
 lda $0104,x
 cmp #$c1
 bne Fallback
 lda $0105,x
 cmp #$3c
 bne Fallback
 lda $0106,x
 cmp #$a7
 bne Fallback
 jmp Accepted
Fallback:
 ldx #43
 jmp $b082
Accepted:
 lda #3
 sta $0145
 sta $5115
 lda $bfe0
 cmp #$a7
 bne CodeMiss
 lda $bfe1
 cmp #43
 bne CodeMiss
 lda $0107,x
 sta $016c
 lda #$d1
 sta $016d
 lda #3
 sta $0162
 lda $0101,x
 sta $0179
 lda $0110,x
 sta $016a
 lda #$6d
 sta $0103,x
 lda #1
 sta $0104,x
 lda #$c1
 sta $0105,x
 lda #$3a
 sta $0106,x
 lda #$ab
 sta $0107,x
 inx
 inx
 txs
 dex
 dex
 lda $0111,x
 pha
 ldy $010e,x
 lda $010f,x
 tax
 plp
 lda $016a
 jmp ($016c)
CodeMiss:
 lda #$d5
 sta $0145
 sta $5115
 ldx #43
 jmp $b082
'''
H=lambda data:sha256(data).hexdigest()
off=lambda tag,pc:16+(tag&127)*8192+(pc&8191)


@lru_cache(maxsize=1)
def program():
    p=assemble(SOURCE,{'EXIT':(ORIGIN,END-ORIGIN)})
    assert p['used']['EXIT']==148 and H(p['images']['EXIT'])==WORKER_SHA256
    assert p['symbols']['Accepted']==0xDAD4 and p['symbols']['CodeMiss']==0xDB36
    assert all(i['mode']not in('zpg','zpx','zpy','inx','iny')for i in p['instructions'])
    return p


@lru_cache(maxsize=1)
def static_extents(raw=None):
    return (
        (Snapshot.COOKIE_AT,OLD_COOKIE,COOKIE),
        (Snapshot.CHR+334*1024+(HOOK-0xD800),bytes.fromhex('4c82b0'),bytes.fromhex('4cafda')),
        (Snapshot.CHR+334*1024+(ORIGIN-0xD800),b'\xff'*(END-ORIGIN),program()['images']['EXIT']),
    )


def guard(raw,reverse=False):
    assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    expected=PACKET if reverse else PARENT_PACKET
    cookie=COOKIE if reverse else OLD_COOKIE
    assert H(Snapshot.payload(raw))==expected,'Exact Sonic source/code/data/art packet'
    assert raw[Snapshot.COOKIE_AT:Snapshot.COOKIE_AT+16]==cookie
    assert cookie==bytes.fromhex('a72b01')+sha256(Snapshot.payload(raw)).digest()[:13]
    assert H(raw[off(0xC1,0xA000):off(0xC1,0xA000)+8192])==Snapshot.NATIVE_C1
    assert raw[off(0xC1,0xA738):off(0xC1,0xA740)]==bytes.fromhex('a9d5205a014cd5a7')
    assert raw[off(0xFE,0x80C2):off(0xFE,0x80C2)+7]==bytes.fromhex('8da17d8d165160')
    # Every old D5 gate/prefix/epoch check and both independent veneers remain.
    for at,_,new in Epoch.static_extents():
        assert raw[at:at+len(new)]==new
    for pc in(0xB0B0,0xB0BC):
        assert raw[off(0xD5,pc):off(0xD5,pc)+3]==bytes.fromhex('4cdca8')


def transform(raw,reverse=False):
    raw=bytes(raw);guard(raw,reverse)
    image=bytearray(raw)
    for at,old,new in static_extents():
        before,after=(new,old)if reverse else(old,new)
        assert len(before)==len(after) and raw[at:at+len(before)]==before
        image[at:at+len(after)]=after
    image=bytes(image);guard(image,not reverse)
    return image


def compose(raw):
    assert H(raw)==PARENT,'Exact current FF/Sonic d553 parent'
    image=transform(raw)
    assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    raw=transform(image,True)
    assert transform(raw)==image
    if H(image)==CANDIDATE:assert H(raw)==PARENT
    if expected_parent is not None:
        assert H(raw)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
    return raw

