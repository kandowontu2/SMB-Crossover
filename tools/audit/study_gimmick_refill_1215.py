"""Private cache refill on each lives screen, including after death music."""
from unittest.mock import patch
import study_gimmick_mirror_1215 as mirror

pack = mirror.pack
P = pack.P
BASE = mirror.BASE
CHILD = 'f85b1b410714d7cf757ea4efa10bc16d1fd4e9c3d1936fb447b8fe2586e1dcce'
SOURCE = '''
 lda $de31
 beq Idle
 jmp $d809
Idle:
 php
 lda $0771
 cmp #1
 bne Done
 lda $0773
 cmp #1
 bne Done
 lda $073f
 cmp #7
 bne Done
 txa
 pha
 tya
 pha
 ldx #0
Scan:
 lda PrimePages,x
 tay
 lda $deb0,y
 bmi Missing
 inx
 cpx #6
 bne Scan
 beq Restore
Missing:
 sty $de51
 jsr PrimeRead
Restore:
 pla
 tay
 pla
 tax
Done:
 plp
 lda $de31
 rts
PrimeRead:
 php
 jmp $d644
PrimePages:
 .byte 22,24,25,23,29,40
'''


def expand(stream, extra):
    # Split literals without changing the decoded bytes or the storage lease.
    assert extra >= 0
    out = bytearray()
    i = 0
    while i < len(stream):
        token = stream[i]
        if token < 128:
            split = min(extra, token)
            for value in stream[i+1:i+1+split]:
                out.extend((0,value))
            extra -= split
            out.append(token-split)
            out.extend(stream[i+1+split:i+2+token])
            i += 2+token
        else:
            size = 2+int(token>=240)
            out.extend(stream[i:i+size])
            i += size
    assert not extra and i==len(stream)
    return bytes(out)


def compose(raw):
    base = mirror.parent.compose(raw)
    assert P.H(base)==BASE
    with patch.object(P,'SOURCE',SOURCE):
        banks, info = P.prototype(base)
    assert banks[1][0x1804:0x180b]==bytes.fromhex('ad31def03ba900')
    data = pack.layout(b''.join(banks),pack.ORDER)
    stream = b''.join(P.G.F.encode(data[i:i+8192]) for i in (0,8192))
    print('packed',len(stream),'helper',info['helper_bytes'],flush=True)
    image = pack.store(base,expand(stream,10936-len(stream)),10933)
    assert P.H(image)==CHILD
    return image


def inverse(image):
    assert P.H(image)==CHILD
    with patch.multiple(pack, BASE=BASE, CANDIDATE=CHILD):
        base = pack.inverse(image)
    assert P.H(base)==BASE
    return mirror.parent.inverse(base)
