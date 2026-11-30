"""Shared bank4 carry-clipped renderer, funded by one merged actor loop.

Mini's real imported-world caller enters the retained ordinary24-slot loop.
Its old native-Goomba preparation remains selected only for owner41. Every
other owner keeps DrawMetasprite, including the Link/Shinobi flash paths.
The freed92-byte alternate loop carries a guarded generic fast path. A first
clipped cell hands the remainder to the untouched generic loop.
"""
from hashlib import sha256

import compose_shared_metasprite_positive_1129 as Positive

PARENT = '61357f1e5ba59f6ec2fe34ebb1e4d0e59d774bd4966971826104bd562a6d9dab'
CANDIDATE = '05b20fb82e89f956b6cc181d713f7195ee9045799efec19c72e6e23304f30f4d'
START, END, GATE = 0xA038, 0xA094, 0xA094
OLD = bytes.fromhex(
    'a917850bade006186913c9189002e9188de006a50e4aade006902118690dc9189002e918'
    'f00fa8bee106f0032094a0c60b10e8301d2061a2a900f0f338e90db0026918f010a8be'
    'e106f0032094a0c60b10ea4cbaa12061a2a900f0f2e0fcb00548209ea06860')
assert len(OLD) == 102
H = lambda data: sha256(data).hexdigest()


def off(bank, pc):
    return 16 + bank * 8192 + (pc & 8191)


def worker():
    # Generic always leaves V0 for these origin pages. No foreground branch
    # consumes V in the fast loop; restore it at handoff/return. The original
    # generic is retained for every other high page, Atr, header and capacity.
    source = '''
 tya
 bmi Clip4
 lda $0a
 eor #1
 ora $08
 ora $06
 bne Slow
Fast:
 clc
 lda ($03),y
 bpl PositiveX
 adc $07
 sta $0203,x
 bcc Clip4
 bcs ContinueX
PositiveX:
 adc $07
 sta $0203,x
 bcs Clip4
ContinueX:
 dey
 clc
 lda ($03),y
 bpl PositiveY
 adc $09
 sta $0200,x
 bcc Clip3
 bcs ContinueY
PositiveY:
 adc $09
 sta $0200,x
 bcs Clip3
ContinueY:
 dey
 lda ($03),y
 and #$f3
 sta $0202,x
 dey
 lda ($03),y
 sta $0201,x
 inx
 inx
 inx
 inx
 dey
 bne Fast
 jmp $bf28
Clip4:
 dey
Clip3:
 clv
 jmp $a65e
Slow:
 jmp $a5e5
'''
    code, labels = Positive.Base.Asm.assemble(source, START)
    assert len(code) <= END - START
    return code + b'\xea' * (END - START - len(code)), labels, dict(
        source=source, source_SHA256=H(source.encode()), bytes=len(code),
        extent_bytes=END-START, new_RAM=0, new_PRG_or_CHR_bytes=0,
        guard='((Yhi xor1)|Xhi|Atr)==0; otherwise original generic',
        clipping='Real signed offset carry checked for each X/Y; firstclip hands off',
        V='CLV at firstclip or existingBF28 before originalA644 tail')


def edits():
    code, labels, proof = worker()
    gate = bytes.fromhex('ad0260c929f0034cf1a3')
    return (
        (off(4, START), OLD, code+gate),
        (off(4, 0xA5E2), bytes.fromhex('983078'), bytes.fromhex('4c38a0')),
        (off(4, 0xA184), bytes.fromhex('20f1a3'), bytes.fromhex('2094a0')),
        (off(4, 0xA1B2), bytes.fromhex('20f1a3'), bytes.fromhex('2094a0')),
        (off(20, 0xBDE5), b'\x38', b'\x55'),
        (off(20, 0xBDEA), b'\xa0', b'\xa1'),
    )


def guards(raw):
    code, labels, proof = Positive.worker()
    assert raw[Positive.Base.OFFSET:Positive.Base.OFFSET+len(code)] in (
        code, code[:0xA5E2-Positive.Base.START] + bytes.fromhex('4c38a0') +
        code[0xA5E5-Positive.Base.START:])
    for bank, pc, value in (
        (4, 0xA030, 'a9f8202ca34cf2a0'),
        (4, 0xA09E, 'e067f004e068d048c007b044'),
        (4, 0xA0EE, '4cf1a3ea8ede06'),
        (4, 0xBF28, 'b84c44a6'),
        (20, 0xBDE1, '20c280'),
    ):
        wanted=bytes.fromhex(value);at=off(bank,pc)
        assert raw[at:at+len(wanted)] == wanted, (bank, hex(pc), 'render dependency')


def transform(raw, reverse=False):
    guards(raw)
    result=bytearray(raw)
    for at, old, new in edits():
        before, after=(new,old) if reverse else (old,new)
        assert len(before)==len(after) and raw[at:at+len(before)]==before, hex(at)
        result[at:at+len(after)]=after
    result=bytes(result);guards(result)
    return result


def compose(raw):
    image=transform(raw)
    if H(raw)==PARENT and CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image):
    return transform(image,True)
