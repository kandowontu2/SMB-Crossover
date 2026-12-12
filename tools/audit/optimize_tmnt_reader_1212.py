"""Fast middle-of-range reads, with the proven full lookup at page seams."""
from unittest.mock import patch
import json
import compose_tmnt_packed_1212 as Packed

slow=Packed.reader


def reader(base,body):
    text,fixed=slow(base,body)
    piece=json.loads(Packed.FULL.read_bytes())['pieces']['envelope_tables_and_all256_Y_windows']
    assert all(Packed.translate(i)==i for lo,hi in piece['ranges']for i in range(lo,hi))
    # The six E2 sites are exactly the static envelope sites in the
    # full-space analysis. All 256 Y offsets are literal in the loaded
    # A/C windows, even across BFFF. Keep every instruction label stable.
    sites={pc:r for pc,r in base['code'].items()if r['mode']=='iny' and r['value']==0xe2}
    assert set(sites)=={0x8706,0x871a,0x8774,0x886a,0x887e,0x88f8}
    assert Packed.M.ZP[0xe2]==0xe0 and Packed.M.ZP[0xe0]==0xde
    for pc,r in sites.items():
        target='TnReadE2' if r['name']=='LDA' else f'TnIndirect{pc:04X}'
        text=Packed.M.one(text,f' jsr {target} ; source{pc:04X}',
            f' {r["name"].lower()} ($e0),y ; source{pc:04X}\n nop')
    # A pointer + byte Y can only spill into the next page. Fast path
    # #A0..A8 uses the same -$1500 bias for either page. C is clear on
    # SBC, giving -$15. Fall through to the full lookup on $9F and $A9.
    text=Packed.M.one(text,'TnReadE0:\n php\n tya','''TnReadE0:
 php
 lda $df
 cmp #$a0
 bcc TnReadLower
 cmp #$a9
 bcs TnReadUpper
 sbc #$14
 sta $04
 lda $de
 sta $03
 plp
 lda ($03),y
 rts
TnReadLower:
 cmp #$9a
 bcc TnReadSeam
 cmp #$9f
TnReadUpper:
 beq TnReadSeam
 plp
 lda ($de),y
 rts
TnReadSeam:
 tya''')
    return text,fixed


def program():
    with patch.object(Packed,'reader',reader):
        return Packed.program.__wrapped__()
