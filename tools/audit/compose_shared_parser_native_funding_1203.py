"""UNQUALIFIED native funding for the shared distant-enemy batch worker.

Memory-only proposal. The Bill bridge and byte-identical terrain clear can
be tested separately; the parser gateway is unusable until the inventory
getter and worker are composed and all ownership/interrupt gates close.
"""
from hashlib import sha256
import check_shared_empty_sfx_mix_1202 as T

H=lambda data:sha256(data).hexdigest()
PARENT='a6bfa900428b902a968fe2dc504d8810395d9b3748f16d7fde3084b7715ae6e0'
QUALIFIED=False
off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)
OLD_BRIDGE=bytes.fromhex('8d6a01ad02604903d00d20a4ac0848a902203792682860ad6a018d6a01a9388d6c01a9b48d6d01a9c24c5a01eaeaeaeaea')
NEW_BRIDGE=bytes.fromhex('8d6a01ad02604903d00620a4ac4c3792a9388d6c01a9b48d6d01a9c24c5a01')
CLEAR=bytes.fromhex('8a99516099f16199d16698e910a8b0f060')
OLD_FRONT=bytes.fromhex('e0059014290fc90ef00dc8b1d8293fc92ef00160ac3c0718ad2007693029f0850aad1e0769008509c8b1d80a900bad3e07d006ee3e07ee3d0788b1d8290fc90fd019ad3e07d014c8b1d8293f8d3d07ee3c07ee3c07ee3e074ce6a5')
FRONT='''
 cpx #5
 bcc Bounds
 and #15
 cmp #14
 beq ClearCarry
 iny
 lda ($d8),y
 and #63
 cmp #46
 beq RestoreY
 rts
Gateway:
 jmp $bfdd
RestoreY:
 dey
ClearCarry:
 clc
Bounds:
 lda $0720
 adc #$30
 and #$f0
 sta $0a
 lda $071e
 adc #0
 sta $09
 iny
 lda ($d8),y
 asl a
 bcc PageRow
 lda $073e
 bne PageRow
 inc $073e
 inc $073d
PageRow:
 dey
 lda ($d8),y
 and #15
 cmp #15
 bne $a6d4
 lda $073e
 bne $a6d4
 iny
 lda ($d8),y
 and #63
 sta $073d
 iny
 sty $073c
 dey
 inc $073e
 jmp $a5e6
'''


def front_program():
    code,labels=T.C.assemble(FRONT,0xa679)
    assert len(code)==len(OLD_FRONT)==91
    assert labels['Gateway']==0xa68d and labels['Bounds']==0xa692
    assert code[-3:]==bytes.fromhex('4ce6a5')
    return code,labels


def extents(raw,parser=False):
    raw=bytes(raw);assert H(raw)==PARENT
    assert len(OLD_BRIDGE)==49 and len(NEW_BRIDGE)==31 and len(CLEAR)==17
    rows=[(off(b,0xe5cc),OLD_BRIDGE,NEW_BRIDGE+CLEAR+b'\xea')for b in(119,120,125,127)]
    rows.append((off(126,0x908b),bytes.fromhex('20ddbf'),bytes.fromhex('20ebe5')))
    tail=bytes.fromhex('a9ae8d6c01a9ae8d6d01a9bb4c2cfe') if parser else b'\xea'*15
    rows.append((off(2,0xbfdd),CLEAR,tail+b'\xea\xea'))
    if parser:
        code,_=front_program()
        rows.extend(((off(2,0xa679),OLD_FRONT,code),
                     (off(2,0xa6fc),bytes.fromhex('9041'),bytes.fromhex('908f'))))
    for at,old,new in rows:
        assert len(old)==len(new) and raw[at:at+len(old)]==old,('Native source guard',hex(at))
    return tuple(rows)


def prototype(raw,parser=False):
    raw=bytes(raw);image=bytearray(raw)
    rows=extents(raw,parser)
    for at,old,new in rows:image[at:at+len(new)]=new
    image=bytes(image)
    owned={p for at,old,new in rows for p in range(at,at+len(old))}
    assert all(a==b or i in owned for i,(a,b)in enumerate(zip(raw,image)))
    assert raw[1048592:]==image[1048592:],'All CHR/private packets remain exact'
    return image,dict(parent_SHA256=H(raw),candidate_SHA256=H(image),
        qualified=False,parser_gateway_present=parser,
        fixed_bridge_bytes=31,relocated_clear_bytes=17,
        no_RAM_CHR_or_new_ROM_file=True,
        pending='Source ingress, actual Bill/terrain callbacks and interrupts; row0F intermediate-offset store lifetime and full joint composition.')
