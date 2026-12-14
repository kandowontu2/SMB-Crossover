"""Private MM2 music route for Quick Man. Keep the Bass effect pass intact."""
import json
import check_quick_score_1213 as Score
from compose_turtle_variants_1213 import Selector,off,H,ROOT

PARENT='00b68b6c6e0cf9e0796f8af43e3e61fee86077a298c702a6b32dd97f44e092dd'
OUT=ROOT/'build/quick-host-1213'
START=0xc4b4
SOURCE='''
.segment "QM"
QuickDispatch:
 lda $6002
 cmp #15
 beq QLittleMac
 cmp #9
 bne QOther
 lda $5fe5
 and #$20
 bne QActive
QOther:
 lda #$a6
 jmp $9a06
QLittleMac:
 lda #$fb
 sta $5115
 lda #$b7
 pha
 lda #$ff
 pha
 lda #$a6
 jmp $9a0c
QActive:
 jsr QUpdate
 lda #$a6
 jmp $9a0c
QUpdate:
 lda $0777
 and #1
 beq QRunning
 rts
QRunning:
 lda $0101
 ora $0102
 bmi QStop
 lda $0102
 bne QEvent
 lda $0101
 bne QArea
 lda $6f37
 cmp #9
 bne QDefault
 lda $6f3c
 cmp #3
 beq QStop
 lda #$ff
 jmp QPlay
QStop:
 lda #3
 sta $6f3c
 lda #0
 sta $7320
 jsr $eceb
 jmp QClear
QDefault:
 lda #1
QArea:
 ldx #0
 beq QFind
QEvent:
 ldx #7
QFind:
 lsr a
 bcs QFound
 inx
 bne QFind
QFound:
 lda #9
 sta $6f37
 lda #0
 sta $6f3c
 sta $7320
 ldy #127
QReset:
 sta $6900,y
 dey
 bpl QReset
 ldy #21
QZero:
 sta $6a56,y
 dey
 bpl QZero
 ldy #15
QImage:
 sta $730c,y
 sta $7282,y
 dey
 bpl QImage
 inc $6f38
 lda QTracks,x
QPlay:
 tay
 lda #$e8
 sta $5114
 lda #$89
 sta $5115
 lda $6aac
 pha
 lda #0
 sta $6aac
 ldx #21
QBorrow:
 lda $e0,x
 pha
 lda $6a56,x
 sta $e0,x
 dex
 bpl QBorrow
 tya
 pha
 lda $7320
 jsr $eceb
 ldx #$ff
 jsr $a000
 pla
 cmp #$ff
 beq QSave
 jsr $a003
QSave:
 ldx #0
QRestore:
 lda $e0,x
 sta $6a56,x
 pla
 sta $e0,x
 inx
 cpx #22
 bne QRestore
 pla
 sta $6aac
 lda #$fe
 sta $5114
 lda $72e5
 sta $7320
 ldx #15
QCopy:
 lda $7282,x
 sta $730c,x
 dex
 bpl QCopy
QClear:
 lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
 rts
QTracks:
 .byte 6,7,0,11,23,13,10,65,15,21,23,15,21,11
'''

def program(fast=False,loop_bytes=4):
    src=SOURCE
    if fast:
        # Neither loop needs the stack. Use the MM2 section of the MM host's
        # existing CPU scratch, in the same order as the native MM2 route.
        begin=src.index(' ldx #21\nQBorrow:')
        end=src.index(' tya\n pha',begin)
        imports=''.join(f' lda ${0xe0+i:02x}\n sta ${0x6a8c+i:04x}\n lda ${0x6a56+i:04x}\n sta ${0xe0+i:02x}\n' for i in reversed(range(loop_bytes,22)))
        src=src[:begin]+imports+src[begin:end].replace('ldx #21',f'ldx #{loop_bytes-1}').replace(' pha',' sta $6a8c,x')+src[end:]
        begin=src.index(' ldx #0\nQRestore:')
        end=src.index(' pla\n sta $6aac',begin)
        exports=''.join(f' lda ${0xe0+i:02x}\n sta ${0x6a56+i:04x}\n lda ${0x6a8c+i:04x}\n sta ${0xe0+i:02x}\n' for i in range(loop_bytes,22))
        src=src[:begin]+src[begin:end].replace(' pla',' lda $6a8c,x').replace('cpx #22',f'cpx #{loop_bytes}')+exports+src[end:]
    return Selector.Host.Host.Joint.Kirby.V1.assemble(src,{'QM':(START,0xc76f-START)})

def compose(raw,fast=False):
    assert H(raw)==PARENT
    OUT.mkdir(parents=True,exist_ok=True)
    Score.OUT=OUT
    try:parts=Score.assemble(0x91cc,True)
    finally:
        for name in ('song.s','song.o','song.cfg','song.bin','first.bin','tri.bin'):
            (OUT/name).unlink(missing_ok=True)
    proof=json.loads((ROOT/'docs/qa/quick-score-1213.json').read_bytes())
    assert proof['passed'] and proof['parent']==H(raw)
    assert H(b''.join(parts.values()))==proof['rows'][-1]['sha256']
    out=bytearray(raw)
    def put(bank,pc,before,after):
        pos=off(bank,pc)
        assert len(before)==len(after) and raw[pos:pos+len(before)]==before,(bank,hex(pc))
        out[pos:pos+len(after)]=after
    for part in proof['storage']:
        pc,end=part['CPU']
        old=raw[off(104,pc):off(104,end)]
        assert H(old)==part['current_SHA256']
        put(104,pc,old,parts[pc])
    put(9,0xaa5c,bytes.fromhex('d6aa'),bytes.fromhex('cc91'))
    host=program(fast)['images']['QM']
    original=Selector.Dw.program()['old']['source_payload']
    put(50,START,original[START-0xa000:START-0xa000+len(host)],host)
    put(126,0x99fe,bytes.fromhex('ad0260c90fd008a9fb8d15514c00b84c54c8'),
        bytes.fromhex('a9b28d16514cb4c48d16514c54c88d165160'))
    return bytes(out)

if __name__=='__main__':
    raw=Score.Base.ROM.read_bytes()
    image=compose(raw)
    q=dict(parent=H(raw),candidate=H(image),host_bytes=len(program()['images']['QM']),installed=False)
    (OUT/'receipt.json').write_text(json.dumps(q)+'\n')
    print(q)
