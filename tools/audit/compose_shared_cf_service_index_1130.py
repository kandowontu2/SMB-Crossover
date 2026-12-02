"""Typed CF service-index normalization inside its existing C2 router lease.

The native87 caller establishes C1 and X=(FarLo-32)&255. The typed path
uses four carry-fed ADC/ROR/LSR stages; every malformed offset takes the
original subtract decoder. Complete authentication and all saved SMC bytes
remain. Four fixed MapC calls, common target lookup and stack-path factoring
fund the code without growing its 370-byte envelope or changing assets.
"""
from functools import lru_cache
from hashlib import sha256
import check_prince_wall_sweep_1110_v6 as Asm

H=lambda data:sha256(data).hexdigest()
PARENT='5430f6c5c9e50e5fe0b3d26789430d4c6632a72024c779a814103d93d67ef12b'
CARRIER=1048592+935*1024
C2=CARRIER+8192
START,END=0xBE6E,0xBFE0
OLD=bytes.fromhex('0848ada17d488a489848ad6c01c912d00baddfa21006ada17d8dd1bda9ce8da17d8d1651a20fe002f008bde0bfdd86cfd048ca10f1ade85f4a4a4a2903cde2bfd038a9028da17d8d1651ad6c01a200c9039005e903e8d0f7e024b01ebd49bf8deca2bd6dbf8deda2200bdf20f5be68a868aa6828200bca4c18bf20f5be68a868aa6828184c18bfbabd0501a8bd06019d0501bd07019d0601989d070160a003e008d002a0888ceec260ff081890020838488a48ba9007ada17dc902d009bd04018da17d8d1651bd03019d040168aa6828286048b51f0a6860ffffff1b617161947153fe3a4cd67f8b8fe308927f0173fefefe40225686febf8e54fef3fe94fea9b3b3b3b6abbeb8afb3aaaaaaaaaaa8aab3bda8b8b8b8dfb8abbcb8aabcbdb8bcb8b6b84ce4b0ada17d48a9028da17d8d1651209887cefa014c1cbf8aa2ffe8e903b0fbe0242ac9fad0d9e006d00baddfc21006adf2018dd1ddbd49df8decc2bd6ddf8dedc2200bdf68a868aa68284c0bcaff')
OLD_COOKIE=bytes.fromhex('a71f00058afa746869acf1538f99d5f9')
OLD_CARRIER='8afa746869acf1538f99d5f9989112416979e6abd0d0408c2820d983e1ecd868'
COOKIE_FILES=(573373,642966)
R87=bytes.fromhex('08488a489848ad02604a904ae90dc904b044a8ad6c0169e0aaadfa01c984d008cca17dd0034ca9df8e6a01c003d0168a29b3c913f020a911e033f02fa991e04ef029a2ad38a9978d6c01a9b78d6d01a9e0205a01b001188d620168a868aa688d6a019004284c2ffe2818608d6c01a9c8d0e5')
off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)
PREFIX=r'''
Slow:
 php
 pha
 lda $7da1
 pha
 txa
 pha
 tya
 pha
 lda $016c
 cmp #18
 bne NotLate
 lda $a2df
 bpl NotLate
 lda $7da1
 sta $bdd1
NotLate:
 lda #$ce
 jsr $80c2
 ldx #15
Cookie:
 cpx #2
 beq NextCookie
 lda $bfe0,x
 cmp $cf86,x
 bne SlowFail
NextCookie:
 dex
 bpl Cookie
 lda $5fe8
 lsr a
 lsr a
 lsr a
 and #3
 cmp $bfe2
 bne SlowFail
 lda #2
 jsr $80c2
 lda $016c
 ldx #0
SlowDivide:
 cmp #3
 bcc SlowIndex
 sbc #3
 inx
 bne SlowDivide
SlowIndex:
 cpx #36
 bcs SlowFail
 jsr TargetC
 sec
 bcs SlowRestore
SlowFail:
 clc
SlowRestore:
 tsx
 lda $0103,x
 tay
 lda $0104,x
 sta $0103,x
 lda $0105,x
 sta $0104,x
 tya
 sta $0105,x
 pla
 tay
 pla
 tax
 pla
 bcc SlowBadFlags
 plp
 jsr $ca0b
SlowReturnJump:
 jmp ReturnNormal
SlowBadFlags:
 plp
 clc
 bcc SlowReturnJump
Target:
 lda TableLoC,x
 sta $c2ec
 lda TableHiC,x
 sta $c2ed
 ldy #3
 cpx #8
 bne PublishBank
 ldy #$88
PublishBank:
 sty $c2ee
 rts
'''
HEAD=r'''Maturity:
 pha
 lda $1f,x
 asl a
 pla
 rts
ReturnNormal:
 php
 clc
ReturnBody:
 pha
 txa
 pha
 tsx
 bcc MapOldC
 lda $7da1
 cmp #2
 bne ReturnDrop
MapOldC:
 lda $0104,x
 jsr $80c2
ReturnDrop:
 lda $0103,x
 sta $0104,x
 pla
 tax
 pla
 plp
 plp
 rts
Special:
 cpx #6
 bne FastTarget
 lda $c2df
 bpl FastTarget
 lda $01f2
 sta $ddd1
FastTarget:
 jsr TargetC
 pla
 tay
 pla
 tax
 pla
 plp
 jmp $ca0b
'''
MIDDLE=r'''Main:
 lda $7da1
 pha
 lda #2
 jsr $80c2
 jsr $8798
 dec $01fa
ReturnScoped:
 php
 sec
 jmp ReturnBody
'''
TAIL=r'''Typed:
 cpx #108
 bcs Original
 lda #43
 adc $016c
 ror a
 lsr a
 adc $016c
 ror a
 lsr a
 adc $016c
 ror a
 lsr a
 adc $016c
 ror a
 bcc Original
 lsr a
 bcc Original
 sbc #10
 tax
 bpl Special
Original:
 sec
OriginalRaw:
 txa
 ldx #$ff
OriginalDivide:
 inx
 sbc #3
 bcs OriginalDivide
 cpx #36
 rol a
 cmp #$fa
 beq Special
FastFail:
 jmp $b0e4
End:
'''


@lru_cache(maxsize=1)
def program():
    symbols={name:START for name in ('ReturnNormal','Special','SlowFail')}
    symbols.update(TargetC=0xDE6E,TableLoC=0xDF0A,TableHiC=0xDF2E)
    for _ in range(10):
        first,labels=Asm.assemble(PREFIX,START,symbols)
        assert len(first)==156
        second,head=Asm.assemble(HEAD,0xBF52,dict(symbols,**labels))
        middle,mid=Asm.assemble(MIDDLE,0xBF94,symbols|labels|head)
        tail,last=Asm.assemble(TAIL,0xBFA9,symbols|labels|head|mid)
        newer=labels|head|mid|last
        newer.update(TargetC=newer['Target']+8192,TableLoC=0xDF0A,TableHiC=0xDF2E)
        if newer==symbols:break
        symbols=newer
    else:raise AssertionError('CF router label convergence')
    assert(len(second),len(middle),len(tail))==(66,20,54)
    assert newer['Main']==0xBF94 and newer['Typed']==0xBFA9 and newer['End']==0xBFDF
    tables=bytearray(OLD[0xBF49-START:0xBF91-START])
    assert len(tables)==72 and tables[23]|tables[59]<<8==0xDF40
    maturity=newer['Maturity']+8192
    tables[23],tables[59]=maturity&255,maturity>>8
    code=first+tables+second+middle+b'\xff'+tail+b'\xff'
    assert len(code)==END-START==370
    return code,newer


def guard(raw,reverse=False):
    assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    actual=bytearray(raw[off(87,0xB08E):off(87,0xB100)])
    assert bytes(actual)==R87,'Actual native87 typed ingress'
    assert raw[off(87,0xB020):off(87,0xB08C)]==bytes.fromhex('4c8eb0')*36
    assert raw[off(126,0x80C2):off(126,0x80C9)]==bytes.fromhex('8da17d8d165160')
    assert raw[off(69,0xBF94):off(69,0xBFAD)]==bytes.fromhex('ad0260c91fd00d2047bf9008eefa01a9024c5a014c9887ffff')
    if not reverse:
        assert H(raw[CARRIER:CARRIER+24576])==OLD_CARRIER
        assert raw[C2+(START&8191):C2+(END&8191)]==OLD
        assert all(raw[at:at+16]==OLD_COOKIE for at in COOKIE_FILES)


def transform(raw,reverse=False):
    raw=bytes(raw);guard(raw,reverse)
    code,labels=program();at=C2+(START&8191);target=labels['Typed']+8192
    image=bytearray(raw)
    if reverse:
        assert raw[at:at+len(code)]==code
        cookie=bytes.fromhex('a71f0005')+bytes.fromhex(H(raw[CARRIER:CARRIER+24576]))[:12]
        assert all(raw[p:p+16]==cookie for p in COOKIE_FILES)
        image[at:at+len(OLD)]=OLD
        for p in COOKIE_FILES:image[p:p+16]=OLD_COOKIE
        guard(bytes(image))
    else:
        image[at:at+len(code)]=code
        cookie=bytes.fromhex('a71f0005')+bytes.fromhex(H(image[CARRIER:CARRIER+24576]))[:12]
        for p in COOKIE_FILES:image[p:p+16]=cookie
    return bytes(image)


def compose(raw):
    image=transform(raw)
    assert transform(image,True)==raw
    return image


def inverse(image):
    raw=transform(image,True)
    assert transform(raw)==image
    return raw


def static_extents(raw):
    """Exact byte-local forward spans, including both required cookie bindings."""
    image=compose(raw)
    fields=((C2+(START&8191),len(OLD)),*((p,16)for p in COOKIE_FILES))
    return tuple((p,raw[p:p+n],image[p:p+n])for p,n in fields)

