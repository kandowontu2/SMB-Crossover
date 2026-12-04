"""Memory-only Rogue coin-grid traversal feasibility; not qualified runtime.

Own only the existing171B NoHead..<Pipe span; both genuine Coin JSR PCs and
all public function/pipe/tail addresses stay unchanged. No new RAM is used.
The existing deferred-head page is dead during this loop and cleared before
every native coin/pipe continuation; that lifetime still needs qualification.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/reference'),str(ROOT/'tools/audit')]
import sonic_sms_compact_cold_worker_1110 as Asm

PARENT='b060ef3c145e2be9dcf6d22207c846c21a21f2945e531cb5dfce6c70540f46a9'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
BANK=95
START,COIN,PIPE=0xb468,0xb50d,0xb513
OFFSET=16+BANK*8192+(START&8191)
OLD_SHA='5b295ccd7307fda3e4aa63583bcaff8e079b9a440aa663c80e4d4e32a0c09821'
H=lambda data:sha256(data).hexdigest()
QUALIFIED=False

SOURCE='''
RdX=$5c0e
RdY=$5c0d
RdRoomHi=$5c0c
RdRadiusX=$5c02
RdRadiusY=$5c01
RdHeadPage=$5c3b
Rh2=$5c31
Rh3=$5c32
Rh4=$5c33
Rh5=$5c35
Rh6=$5c36
Rh7=$5c37
.segment "COIN_WALK"
NoHead:
 lda #0
 sta RdHeadPage
 lda RdY
 sec
 sbc RdRadiusY
 sta Rh3
 lda #1
 sta Rh5
Row:
 lda RdX
 sec
 sbc RdRadiusX
 sta Rh4
 lda RdRoomHi
 sbc #0
 sta Rh2
 lda #0
 sta Rh6
Read:
 lda Rh3
 cmp #32
 bcc NextRow
 cmp #240
 bcs NextRow
 jsr $b081
 lda Rh7
 cmp #$c2
 beq CoinClear
 cmp #$c3
 beq CoinClear
NextColumn:
 inc Rh6
 lda Rh6
 cmp #3
 bcs NextRow
 lda Rh4
 tay
 clc
 adc RdRadiusX
 sta Rh4
 bcc SamePage
 inc Rh2
 jmp Read
SamePage:
 tya
 eor Rh4
 and #$f0
 beq NextColumn
 jmp Read
NextRow:
 inc RdHeadPage
 lda RdHeadPage
 cmp #3
 bcs PipeClear
 lda Rh3
 clc
 adc RdRadiusY
 sta Rh3
 jmp Row
PipeClear:
 lda #0
 sta RdHeadPage
 jmp $b513
'''


@lru_cache(None)
def program():
    # No guessed padding: the whole old source loop belongs to this function.
    # Keep oldCoin atB50D; native callees see their original return words.
    tail='''
.segment "COIN_CLEAR"
CoinClear:
 lda #0
 sta $5c3b
.segment "COIN_FIXED"
Coin:
 jsr $b0a5
 jsr $9d2b
'''
    # Resolve the same fixed label in the main branch assembler namespace.
    prefix=f'CoinClear=${COIN-5:04x}\n'
    p=Asm.assemble(prefix+SOURCE+tail,{'COIN_WALK':(START,COIN-5-START),
       'COIN_CLEAR':(COIN-5,5),'COIN_FIXED':(COIN,6)})
    assert len(p['images']['COIN_WALK'])<=COIN-5-START
    code=p['images']['COIN_WALK'].ljust(COIN-5-START,b'\xea')+p['images']['COIN_CLEAR']+p['images']['COIN_FIXED']
    assert len(code)==PIPE-START==171
    assert code[-6:]==bytes.fromhex('20a5b0202b9d')
    assert p['symbols']['NoHead']==START and p['symbols']['CoinClear']==COIN-5
    assert p['symbols']['Coin']==COIN
    return dict(p,code=code,used=len(p['images']['COIN_WALK'])+11,
      spare=COIN-5-START-len(p['images']['COIN_WALK']))


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    assert H(raw[OFFSET:OFFSET+171])==OLD_SHA
    image=bytearray(raw);image[OFFSET:OFFSET+171]=program()['code']
    return bytes(image)


if __name__=='__main__':
    p=program();raw=ROM.read_bytes();image=compose(raw)
    print(json.dumps(dict(passed=True,qualification=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
      used=p['used'],spare=p['spare'],oldbytes=171,
      source_SHA256=H(Path(__file__).read_bytes()),ROM_files=0,Mesen=False),separators=(',',':')),flush=True)
