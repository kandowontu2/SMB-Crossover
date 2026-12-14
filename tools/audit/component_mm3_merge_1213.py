"""Share Proto's expanded MM3 image with the legacy Mega Man consumer.

Pure guarded build(raw)->bytes. Stable sites may be applied after a disjoint
successor: no whole-ROM parent hash is required. The source proof binds the
initial a160 parent. Physical11's foreign B378..<B400 helper stays owned.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='a1609d86b8653ed3ddcb7bf8b2830095b396e4b66b8eb2529ed871e721df6789'
H=lambda data:sha256(data).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
OLD_LOOKUP=bytes.fromhex('0aaabcfea9981dfda9')
LOOKUP=0xa0ef
SHIM,STOP=0xaa39,0xaa65
FREED=((11,0xa000,0xb378),(11,0xb400,0xb500))
RETAINED_FOREIGN=(11,0xb378,0xb400)
SOURCE='''
.segment "GUARD"
 asl a
 tax
 cpx #60
 bcc OutsideHole
 cpx #104
 bcc Null
OutsideHole:
 cpx #2
 bcc Read
 cpx #8
 bcs Read
 lda $73dd
 beq Null
Read:
 clc
 ldy $a9fe,x
 tya
 ora $a9fd,x
 rts
Null:
 lda #0
 tay
 clc
 rts
'''


@lru_cache(None)
def program():
    sys.path.insert(0,str(ROOT/'tools/reference'))
    from sonic_sms_compact_cold_worker_1110 import assemble
    result=assemble(SOURCE,{'GUARD':(SHIM,STOP-SHIM)})
    assert len(result['images']['GUARD'])<=STOP-SHIM
    return result


def plan(raw):
    raw=bytes(raw);a=raw[off(11,0xa000):off(11,0xa000)+0x1500]
    b=raw[off(64,0xa000):off(64,0xa000)+0x1500]
    assert len(a)==len(b)==0x1500
    diff={i for i,(x,y)in enumerate(zip(a[:0x1378],b[:0x1378]))if x!=y}
    assert diff=={0x9ff,0xa01,0xa02,0xa03,0xa04}
    assert a[0x1400:0x1500]==b[0x1400:0x1500]
    assert b[SHIM-0xa000:STOP-0xa000]==bytes(STOP-SHIM)
    assert raw[off(12,0xd454):off(12,0xd454)+5]==bytes.fromhex('a98b8d1551')
    assert raw[off(64,LOOKUP):off(64,LOOKUP)+9]==OLD_LOOKUP
    blob=program()['images']['GUARD']
    hook=b'\x20'+SHIM.to_bytes(2,'little')+b'\xea'*6
    rows=[]
    for bank,pc,after,role in ((12,0xd455,b'\xc0','Mega Man uses shared physicalA64'),
        (64,LOOKUP,hook,'Typed directory lookup seam'),
        (64,SHIM,blob,'Guard in original null entries30..51')):
        at=off(bank,pc);rows.append(dict(bank=bank,CPU=pc,offset=at,
            before=raw[at:at+len(after)],after=bytes(after),role=role))
    return tuple(rows)


def build(raw):
    result=bytearray(raw)
    for row in plan(raw):result[row['offset']:row['offset']+len(row['after'])]=row['after']
    return bytes(result)


def inverse(image,rows):
    result=bytearray(image)
    for row in rows:
        at=row['offset'];assert result[at:at+len(row['after'])]==row['after']
        result[at:at+len(row['before'])]=row['before']
    return bytes(result)
