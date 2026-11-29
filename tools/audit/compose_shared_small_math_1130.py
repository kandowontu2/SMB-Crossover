"""Two shared fixed-bank math reductions over current6e67, with no new state.

GetY's starting edge uses the equivalent LDY/DEY zero test and a fallthrough
negative exit. BlockBufferCollision omits only a carry clear proved redundant
by its bounded column+page ADC. Entry points and both lookup tables stay fixed.
"""
from hashlib import sha256
from pathlib import Path

import inspect_shared_header_pair_1130 as Hdr

H=lambda b:sha256(b).hexdigest()
BASE=Path('build/prince-brick-current-1130/candidate.nes')
PIN='6e67e18ee1821078b5a2fed9e13d56725d7d6341e7651e5fd5f022ff840af088'
CANDIDATE='92590755ef93bc8b2edc0fe20d099b401b9a87ba56e5bf0d7577e9757eb1140f'
off=Hdr.off
Asm=Hdr.Asm
GUARDS=((126,0x8bbd,bytes.fromhex('ff000080c0e0f0703010'),'fixed GetY edge/bit tables'),
    (126,0x95d8,bytes.fromhex('00d00303'),'bounded block pointer table'),
    (126,0x9586,bytes.fromhex('c8a900f002a901a200'),'unchanged feet/head/side/player entries'))

Y_START,Y_END=0x8b73,0x8bbd
Y_OLD=bytes.fromhex('8607a001b5a4c901d00188b9bd8b38f5bd850aa901f5a43029d023a9208509a9048508a50ac920b0154a4a4ac001b0026904aabdbf8bd005a6078810ce6098d0066088300210c4a9f060')
Y_SOURCE='''
 stx $07
 ldy $a4,x
 dey
 beq Loop
 ldy #1
Loop:
 lda $8bbd,y
 sec
 sbc $bd,x
 sta $0a
 lda #1
 sbc $a4,x
 bmi Negative
 bne Far
 lda #$20
 sta $09
 lda #4
 sta $08
 lda $0a
 cmp #$20
 bcs Far
 lsr a
 lsr a
 lsr a
 cpy #1
 bcs Index
 adc #4
Index:
 tax
 lda $8bbf,x
 bne Return
 ldx $07
 dey
 bpl Loop
Return:
 rts
Far:
 tya
 bne F0
 rts
Negative:
 dey
 bpl Loop
F0:
 lda #$f0
 rts
'''

BLOCK_START,BLOCK_END=0x958f,0x95d8
BLOCK_OLD=bytes.fromhex('488407b93ee11875758508b55c69002901a8a903850aa5084a4a4a4a1879d8958509a407b5bd187994e129f038e9208505a8b1098506a40768d005b5bd4cd195b575290f8507a50660')
BLOCK_SOURCE='''
 pha
 sty $07
 lda $e13e,y
 clc
 adc $75,x
 sta $08
 lda $5c,x
 adc #0
 and #1
 tay
 lda #3
 sta $0a
 lda $08
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc $95d8,y
 sta $09
 ldy $07
 lda $bd,x
 ; C is already0: 0..15 plus either00 orD0 never exceedsDF.
 adc $e194,y
 and #$f0
 sec
 sbc #$20
 sta $05
 tay
 lda ($09),y
 sta $06
 ldy $07
 pla
 bne RetX
 lda $bd,x
 jmp RetY
RetX:
 lda $75,x
RetY:
 and #$0f
 sta $07
 lda $06
 rts
'''


def changes():
    y,yl=Asm.assemble(Y_SOURCE,Y_START)
    block,bl=Asm.assemble(BLOCK_SOURCE,BLOCK_START)
    assert len(Y_OLD)==74 and len(y)==70
    assert len(BLOCK_OLD)==73 and len(block)==72
    assert bl['RetX']==0x95ce and bl['RetY']==0x95d0
    rows=((126,Y_START,Y_OLD,y.ljust(74,b'\xea'),'equivalent vertical edge selection and negative fallthrough'),
        (126,BLOCK_START,BLOCK_OLD,block.ljust(73,b'\xea'),'remove redundant vertical ADC carry clear'))
    return rows,dict(Y=yl,Block=bl)


def transform(raw,reverse=False):
    assert len(raw)==2097168
    for bank,pc,expected,role in GUARDS:
        at=off(bank,pc);assert raw[at:at+len(expected)]==expected,('Shared math guard',role)
    out=bytearray(raw)
    for bank,pc,a,b,_ in changes()[0]:
        if reverse:a,b=b,a
        at=off(bank,pc)
        assert raw[at:at+len(a)]==a,('Shared math preimage',bank,hex(pc))
        out[at:at+len(b)]=b
    return bytes(out)


def compose(raw):
    assert H(raw)==PIN
    image=transform(raw);assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=PIN):
    raw=transform(image,True)
    if expected_parent is not None:assert H(raw)==expected_parent
    assert transform(raw)==image
    return raw


def check_input_guards(raw,image):
    assert transform(raw)==image and transform(image,True)==raw
    rejected=0
    for bank,pc,data,role in GUARDS:
        for i in range(len(data)):
            for original,reverse in((raw,False),(image,True)):
                changed=bytearray(original);changed[off(bank,pc)+i]^=1
                try:transform(bytes(changed),reverse)
                except AssertionError:rejected+=1
                else:raise AssertionError(('Missing immutable input guard',role,i,reverse))
    return dict(passed=True,forward_reverse_wrong_byte_rejections=rejected,
        immutable_inputs=[dict(bank=b,PC=p,bytes=len(d),hex=d.hex(),role=r)for b,p,d,r in GUARDS])
