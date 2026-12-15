"""Post-text lives portraits through existing stateless menu publishers.

Factor only the existing32-byte native timer function into two relays. Both
public entry addresses and original A1/X5 call frames remain intact.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse,json
import component_sunny_rom_boot_1212 as Asm
H=lambda b:sha256(b).hexdigest()
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
BANK,ORIGIN,END=111,0xbe1a,0xbefa
LOCAL,LOCAL_END=0xb325,0xb345
OLD=bytes.fromhex('ad9d07d01a8d6a01a9258d6c01a9a38d6d01a984205a01a9078d9d07ee3f0760')
assert len(OLD)==32
GRANT=Path(__file__).resolve().parents[2]/'docs/qa/ui-prg111-grant-1214.json'
off=lambda bank,pc:16+bank*8192+(pc&8191)
SOURCE='''
.segment "LIVES"
WaitSprites:
lda $079d
bne WaitDone
sta $016a
lda #$25
sta $016c
lda #$a3
sta $016d
lda #$84
jsr $015a
Reset:
lda #7
sta $079d
inc $073f
WaitDone:
rts
AfterText:
php
pha
txa
pha
tya
pha
ldx #0
SaveZp:
lda $03,x
pha
inx
cpx #8
bne SaveZp
lda $073f
cmp #6
bne Reject
lda $6002
sec
sbc #35
cmp #8
bcs Reject
tax
lda PortraitIndex,x
bmi Reject
sta $0a
ldx #0
ScanQueue:
lda $04af,x
beq QueueEnd
lda $04b1,x
and #$40
bne Repeat
lda $04b1,x
and #$3f
bne Length
Repeat:
lda #1
Length:
sta $03
txa
clc
adc $03
adc #3
tax
cpx #78
bcc ScanQueue
jmp Restore
QueueEnd:
stx $04ae
lda $0a
cmp #33
beq GetSu
sta $016a
lda #$14
sta $016c
lda #$bc
sta $016d
lda #$cc
jsr $015a
jmp Translate
Reject:
jmp Restore
GetSu:
lda #0
sta $016a
lda #$d4
sta $016c
lda #$af
sta $016d
lda #$db
jsr $015a
Translate:
ldx #0
Part:
lda $0200,x
cmp #239
bcs Next
sec
sbc #71
sta $0200,x
lda $0203,x
sec
sbc #24
sta $0203,x
Next:
inx
inx
inx
inx
bne Part
Restore:
ldx #7
RestoreZp:
pla
sta $03,x
dex
bpl RestoreZp
pla
tay
pla
tax
pla
plp
jmp Reset
PortraitIndex:
.byte 4,3,24,25,$ff,17,$ff,33
'''

@lru_cache(None)
def program():
    compiler=Asm.Compact.Base.Prior.Compiler.Joint.Kirby.V1
    p=compiler.assemble(SOURCE,{'LIVES':(ORIGIN,END-ORIGIN)})
    z=p['symbols'];assert z['WaitSprites']>>8==z['AfterText']>>8==0xbe
    src=f'''.segment "LOCAL"
lda #${z['WaitSprites']&255:02x}
bne Common
Common:
sta $016c
lda #$be
sta $016d
lda #$ef
jmp $015a
'''
    a=compiler.assemble(src,{'LOCAL':(LOCAL,23)});assert len(a['images']['LOCAL'])==17
    local=a['images']['LOCAL'].ljust(23,b'\xea')+bytes((0xa9,z['AfterText']&255,0x4c,a['symbols']['Common']&255,a['symbols']['Common']>>8))+b'\xea'*3+b'\x60'
    assert len(local)==32 and local[-1]==OLD[-1]
    return dict(image=p['images']['LIVES'],local=local,symbols=z|a['symbols'],instructions=p['instructions'],local_source=src)

def allocation(raw):
    q=json.loads(GRANT.read_bytes());assert q['granted'] and q['physical_PRG']==BANK
    assert any(o['start']==ORIGIN and o['end_exclusive']==END and o['capacity']==224 for o in q['owners'])
    assert H(raw[off(BANK,0xa000):off(BANK,ORIGIN)])==q['qualification']['data']['pool_SHA256']
    return q

def transform(raw,reverse=False,*,grant=False):
    assert grant,'Explicit current PRG111 grant required'
    allocation(raw);p=program();blob=p['image'];result=bytearray(raw)
    for at,before,after in((off(3,LOCAL),OLD,p['local']),(off(BANK,ORIGIN),bytes([255])*len(blob),blob)):
        if reverse:before,after=after,before
        actual=bytes(result[at:at+len(before)])
        if actual==after:continue
        assert actual==before,('Exact lives-owned preimage',at,H(actual),H(before))
        result[at:at+len(after)]=after
    return bytes(result)
def compose(raw,*,grant=False):return transform(raw,grant=grant)
def inverse(raw,expected_parent=None,*,grant=False):
    image=transform(raw,True,grant=grant)
    if expected_parent is not None:assert H(image)==expected_parent
    return image

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=ROM.read_bytes();p=program();image=compose(raw,grant=True)
    assert inverse(image,H(raw),grant=True)==raw and compose(image,grant=True)==image
    q=dict(source_only=True,allocation_qualified=True,ROM_files=0,Mesen=False,
        ROM_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        grant_SHA256=H(GRANT.read_bytes()),bank=BANK,PC=ORIGIN,bytes=len(p['image']),capacity=224,
        local_span=[LOCAL,LOCAL_END],local_before=OLD.hex(),local_after=p['local'].hex(),image=p['image'].hex(),
        source=SOURCE,symbols=p['symbols'],scope='Granted reversible source composition. X5/A1 literal; post-A1 palette and true stage continuation proof pending.')
    path=a.output/'receipt.json';allq=json.loads(path.read_bytes());allq['lives_menu_bridge_1214']=q
    path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
    print(json.dumps({k:q[k]for k in('candidate_SHA256','bytes','capacity','local_span')},separators=(',',':')))
if __name__=='__main__':main()
