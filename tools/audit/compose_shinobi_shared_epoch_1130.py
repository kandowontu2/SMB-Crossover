"""Raw36 accepted-update reuse of the existing shared epoch transport.

All fragments stay in source-owned native65/native85 envelopes. No new RAM,
CHR packet, carrier lease, Downloads write or emulator is used here.
"""
from hashlib import sha256
from pathlib import Path
import json

import inspect_shared_header_pair_1130 as Hdr
import compose_bub_epoch_1123 as Bub
import compose_prince_epoch_current_1123 as Prince
import compose_shared_argument_transport_1130 as Transport

Asm=Hdr.Asm
off=Hdr.off
BASE=Path('build/shared-engine-costs-1130/candidate.nes')
PIN='f099c547ff4701dd7a3b77664f8a342457ba2944f3d48b1cff09033c1f4ac611'
CANDIDATE='e0bf3cfdad79a53514fdab0942592986356eb9c29ec7781d6ea37a67a861e372'

RETIRE='''
 lda $7da1
 pha
 ldx #3
Bank:
 stx $7da1
 stx $5116
 ldy #15
Byte:
 lda $dfe0,y
 cmp $aa78,y
 bne Next
 dey
 bpl Byte
 lda #0
 sta $dfe0
Next:
 dex
 cpx #1
 bne Bank
 pla
 jsr $80c2
 rts
FullRoute:
 cpy #$b0
 bcc $a800
 jmp $aee2
RejectCall:
 jsr $015a
 jmp $ab58
'''

SH_READER='''
 tya
 beq BadEpoch
 lda $c800
 cmp #$a7
 bne BadEpoch
 lda $c803
 beq BadEpoch
 lda $c802
 bcs EpochLoaded
BadEpoch:
 lda #0
 rts
'''

READER='''
 cpx #40
 bcc Foreground
 cpx #41
 lda $c8ff
 bcc EpochLoaded
 lda $c3f0
 bcs EpochLoaded
'''

LOADED='''
 beq BadEpoch
 cmp $0e
 bne BadEpoch
 jmp Classify
'''

FOREGROUND='''
 lda $5fff
 lsr a
 bcc BadEpoch
 lda $01fa
 cmp #$83
 bne BadEpoch
 lda $01f9
 cmp #$52
 bne BadEpoch
 lda $0777
 lsr a
 bcs BadEpoch
 lda $0f
 eor #8
 ora $074a
 bne BadEpoch
 cpx #36
 beq ShReader
 cpx #39
 beq BubEpoch
 lda $c0aa
 beq BadEpoch
 lda $c0a9
 bcc EpochLoaded
BubEpoch:
 lda $c3ff
 bcs EpochLoaded
Classify:
 cpx #43
 txa
 rts
'''


def program():
    source=Prince.selector_source()
    source=Bub.Shared.Shared.Fit.once(source,''' cpx #4
 txa
 adc #0
 lsr
 bcc MiniFullCheck
 sty FarLo
 bcs MiniTry
 nop''',''' cpx #0
 beq MiniFullCheck
 cpx #5
 beq MiniFullCheck
 sty FarLo
 jmp MiniTry''')
    once=Prince.Shared.Fit.once
    source=once(source,'CoCheckCode=$aee2','CoCheckCode=$a871')
    source=once(source,' ldy FarHi\n cpy #$aa\n beq PrSh\n lda Selected',' ldy FarHi\n lda Selected\n cpy #$aa\n beq PrSh')
    source=once(source,'lda SourceBanks-37,x','lda SourceBanks-36,x')
    source=once(source,'PrSh:\n lda FarLo','PrSh:\n cmp #36\n bne DkLocalNo\n lda FarLo')
    source=once(source,''' sta FarLo
 jsr ShCheckCode
 bcc DkLocalNo
 lda #$a0
 bne Shared''',''' pha
 tay
 lda #$b0
 sta FarLo
 sta FarHi
 bne MiniTry''')
    source=once(source,'.byte $a5,$df,$a0,$a0,$a0,$a0,$d1','.byte $a0,$a5,$df,$a0,$a0,$a0,$a0,$d1')
    selector=Prince.Shared.M.assemble(source,dict(SELECTOR=(0xa740,133)))
    assert selector['used']['SELECTOR']==132,selector['used']
    retire,rl=Asm.assemble(RETIRE,0xa849)
    assert rl['FullRoute']==0xa871 and rl['RejectCall']==0xa878 and len(retire)==53,(rl,len(retire))
    fields=dict(BadEpoch=0xb07f,EpochLoaded=0xb0b3,Classify=0xb0f9,
        ShReader=0xb06b,Foreground=0xb0bf)
    sh,sl=Asm.assemble(SH_READER,0xb06b,fields)
    choose,cl=Asm.assemble(READER,0xb08e,fields)
    loaded,ll=Asm.assemble(LOADED,0xb0b3,fields)
    fg,fl=Asm.assemble(FOREGROUND,0xb0bf,fields)
    assert len(sh)==23 and sl['BadEpoch']==0xb07f,(len(sh),sl)
    assert len(choose)<=34,(len(choose),cl)
    assert len(loaded)==9
    assert fl['Classify']==0xb0f9 and len(fg)==62,(len(fg),fl)
    return selector,retire,dict(ShReader=(0xb06b,sh),Reader=(0xb08e,choose),
        Loaded=(0xb0b3,loaded),Foreground=(0xb0bf,fg)),dict(fields,**rl,**selector['symbols'])


def changes(raw):
    selector,retire,blocks,labels=program()
    assert raw[off(65,0xa800):off(65,0xa80e)]==bytes.fromhex('ad0260c924d005a2074cedae1860')
    # Original exact current selector is reconstructed from the retained Prince
    # source and the later Bub admission; no historical ROM is recovered.
    source=Prince.selector_source()
    source=Prince.Shared.Fit.once(source,''' cpx #4
 txa
 adc #0
 lsr
 bcc MiniFullCheck
 sty FarLo
 bcs MiniTry
 nop''',''' cpx #0
 beq MiniFullCheck
 cpx #5
 beq MiniFullCheck
 sty FarLo
 jmp MiniTry''')
    original=Prince.Shared.M.assemble(source,dict(SELECTOR=(0xa740,127)))
    rows=[(65,0xa740,original['images']['SELECTOR']+bytes.fromhex('205a014c58ab'),selector['images']['SELECTOR'].ljust(133,b'\xea'),'route shared Sh services through existing epoch transport'),
        (65,0xa7d5,Prince.Shared.S.checked_branches(original),Prince.Shared.S.checked_branches(selector),'existing checked-result branches'),
        (65,0xa849,bytes.fromhex('08488a48ada17d48a2038ea17d8e1651a20fbde0dfdd78aad008ca10f5a9008de0dfaea17dcae001d0e0688da17d8d165168aa682860'),retire.ljust(54,b'\xea'),'private retire compact plus route-aware full fallback'),
        (85,0xa8ed,bytes.fromhex('206bb0'),bytes.fromhex('208eb0'),'existing epoch reader call')]
    reject,_=Asm.assemble('bne $a878',0xa815)
    rows.append((65,0xa815,bytes.fromhex('d0a8'),reject,'relocated unchanged rejection FarCall/epilogue'))
    rows.extend(Transport.changes()[0])
    # These are the existing source-owned helper/mirror bytes. New bodies may
    # occupy old internal entry operands, so full-span authentication is used.
    expected=bytes.fromhex('4c8fb0ffc89003adf0c3f008c50ed004e02b8a60a90060a90320c28020f0b8684cc280ffe026f02ce027f028e029adffc890d7adf0c34c75b0')
    expected+=bytes.fromhex('4cdca8')*9
    expected+=bytes.fromhex('adff5f4a90baadfa01c983d0b3adf901c952d0aca50fc908d0a6ad770729010d4a07d09ce027f00badaac0f093ada9c04c75b0adffc34c75b0')
    expected+=bytes.fromhex('4cdca8')*2
    assert len(expected)==147,len(expected)
    new=bytearray(expected)
    # Retire the old reader/foreground bodies and unused mirrors completely,
    # preserving the two live fixed veneers and Sonic's fixed continuations.
    for lo,hi in((0xb06b,0xb082),(0xb08e,0xb0b0),(0xb0b3,0xb0bc),(0xb0bf,0xb0fe)):
        new[lo-0xb06b:hi-0xb06b]=b'\xff'*(hi-lo)
    for _,(pc,code)in blocks.items():new[pc-0xb06b:pc-0xb06b+len(code)]=code
    rows.append((85,0xb06b,expected,bytes(new),'existing epoch utility/mirror lease, dual prefixes unchanged'))
    assert new[0xb082-0xb06b:0xb08e-0xb06b]==expected[0xb082-0xb06b:0xb08e-0xb06b]
    return rows,labels


def transform(raw,reverse=False):
    rows,labels=changes(raw);out=bytearray(raw)
    for bank,pc,before,after,role in rows:
        if reverse:before,after=after,before
        at=off(bank,pc)
        assert len(before)==len(after)and raw[at:at+len(before)]==before,(role,hex(pc),raw[at:at+len(before)].hex(),before.hex())
        out[at:at+len(after)]=after
    return bytes(out),labels


def compose(raw):
    assert sha256(raw).hexdigest()==PIN
    image,_=transform(raw);assert sha256(image).hexdigest()==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    raw,_=transform(image,True)
    if expected_parent is not None:assert sha256(raw).hexdigest()==expected_parent
    assert transform(raw)[0]==image
    return raw


if __name__=='__main__':
    raw=BASE.read_bytes();assert sha256(raw).hexdigest()==PIN
    image,labels=transform(raw);restored,_=transform(image,True);assert restored==raw
    print('SHINOBI_EPOCH_COMPILE '+json.dumps(dict(passed=True,parent_SHA256=PIN,
        candidate_memory_SHA256=sha256(image).hexdigest(),inverse_exact=True,
        spans=[dict(bank=b,PC=p,bytes=len(a),role=r)for b,p,a,z,r in changes(raw)[0]],
        labels=labels,outputs=0)),flush=True)
