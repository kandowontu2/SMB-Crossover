"""Memory-only Rogue CheckSFXFlag rewrite in its exact existing62B envelope.

Only the executable C97 copy changes. Original authored ROM-data views and
the five native Samus copies remain byte-exact. Source/runtime qualification
is required; this module neither emits nor installs an image.
"""
from hashlib import sha256
from pathlib import Path

import compose_shared_ff_frame_cache_1203 as Parent

ROOT=Path(__file__).resolve().parents[2]
PARENT=Parent.CANDIDATE
CURRENT_PARENT=PARENT
QUALIFIED=False
BANK=97
START,END=0xd4bd,0xd4fb
STATE=0x6f8a
CHANNEL=STATE+15
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
OLD=bytes.fromhex('8d8a6f86e4a0d284e5a000b1e499e000c898c904d0f5b1e48d996fa000ad8a6f480e8a6fb00cc8c898c910d0f4688d8a6f60b1e085e2c8b1e085e34cead4')
SOURCE='''
.segment "MASK"
CheckSFXFlag:
 sta $6f8a
 stx $e4
 ldy #$d2
 sty $e5
 ldy #0
Copy:
 lda ($e4),y
 sta $00e0,y
 iny
 cpy #4
 bne Copy
 lda ($e4),y
 sta $6f99
 ldy #0
 lda $6f8a
 pha
 beq Zero
Scan:
 asl a
 bcs Found
 iny
 iny
 cpy #16
 bne Scan
Exit:
 pla
 rts
Found:
 lda ($e0),y
 sta $e2
 iny
 lda ($e0),y
 sta $e3
 jmp Exit
Zero:
 ldy #16
 sec
 bne Exit
'''


def program():
    q=Parent.Layout.K.Base.Frozen.assemble(SOURCE,{'MASK':(START,END-START)})
    code=q['images']['MASK']
    assert len(OLD)==len(code)==62
    return dict(source=SOURCE,code=code,labels=q.get('labels',{}))


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    at=off(BANK,START);assert raw[at:at+62]==OLD
    result=bytearray(raw);result[at:at+62]=program()['code']
    result=bytes(result)
    assert result[:at]==raw[:at]and result[at+62:]==raw[at+62:]
    return result


def inverse(image,expected_parent=PARENT):
    image=bytes(image);at=off(BANK,START)
    assert image[at:at+62]==program()['code']
    result=bytearray(image);result[at:at+62]=OLD;result=bytes(result)
    assert H(result)==expected_parent==PARENT and compose(result)==image
    return result


def static_extents():
    return [dict(bank=BANK,PC=START,bytes=62,old=OLD.hex(),new=program()['code'].hex())]


def describe(raw):
    image=compose(raw)
    assert inverse(image)==bytes(raw)
    return dict(parent_SHA256=PARENT,candidate_SHA256=H(image),extents=static_extents(),
        no_new_RAM=True,all_original_data_views_preserved=True,source_runtime_qualified=False,
        source_SHA256=H(Path(__file__).read_bytes()))
