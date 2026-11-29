"""Equivalent shared callback argument/result copy; native65, no new state."""
import inspect_shared_header_pair_1130 as H

START,END=0xab1d,0xab4f
OLD=bytes.fromhex('babd0a0148bd09018d6a01bd080148bd0701a868aa28a903205a0108488aba9d0a01989d0901689d0b01689d0c014c58abea')
SOURCE='''
 tsx
 lda $010a,x
 pha
 lda $0109,x
 sta $016a
 ldy $0107,x
 lda $0108,x
 tax
 plp
 lda #3
 jsr $015a
Result:
 php
 txa
 tsx
 sta $0109,x
 tya
 sta $0108,x
 lda $0179
 sta $010a,x
 pla
 sta $010b,x
 jmp $ab58
'''


def changes():
    code,labels=H.Asm.assemble(SOURCE,START)
    assert len(OLD)==END-START==50 and len(code)==47,(len(OLD),len(code))
    assert labels['Result']==0xab35
    return [(65,START,OLD,code.ljust(50,b'\xea'),'shared argument/result transport, existing returned-A SMC')],labels


def transform(raw,reverse=False):
    rows,_=changes();out=bytearray(raw)
    for bank,pc,a,b,_ in rows:
        if reverse:a,b=b,a
        at=H.off(bank,pc);assert raw[at:at+len(a)]==a
        out[at:at+len(b)]=b
    return bytes(out)
