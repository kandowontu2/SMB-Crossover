"""Byte-budget inspection only; no ROM transform, candidate or writer.

Existing movement/classifier envelopes pay for a shared target selector.
The C1 arm is an unqualified design, not an ABI/performance/ingress result.
"""
from functools import lru_cache
from hashlib import sha256

import prince_private_first_1129 as Asm

H=lambda data:sha256(data).hexdigest()
INPUTS={
 'c128a0ec84de03bb905fc331fbf585c06bc3b1025743c0b056226c3cb7c1143f',
 'daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'}
SPANS=((0xA614,49,'f0d7b5bc33dd304c3bfb39c161b2e56ba8e643abb60f10ca53fc222b926450b2'),
       (0xA73D,73,'f8291bf8c1570daafacb3b969d0b4b96ff997ce26849a9d2f52dc6ba67e134bb'))
FIRST='''sta $016a
php
tya
pha
lda $6002
jmp CheckSpecial
Emit:
lda Lo,y
sta $016c
lda Hi,y
sta $016d
lda Banks,y
sta $0162
pla
tay
plp
jmp $015d
'''
SECOND='''sta $016a
php
tya
pha
lda $6002
jmp NoSpecial
CheckSpecial:
ldy #0
cmp #10
bne Common
lda $5fe5
and #$44
cmp #$40
bne GoEmit
ldy #3
bne GoEmit
NoSpecial:
ldy #0
Common:
cmp #41
beq Mini
cmp #14
beq Thomas
cmp #19
beq Turtle
cmp #37
bcc GoEmit
ldy #4
GoEmit:
jmp Emit
Mini:
ldy #5
bne GoEmit
Thomas:
ldy #1
bne GoEmit
Turtle:
ldy #2
bne GoEmit
'''


@lru_cache(maxsize=2)
def program(rare=True):
    targets=[(0xA0B0,0xDD),(0xA0B2,0xD1),(0xA352,0xD7),(0xB400,0xD5),
             (0xB08C,0xC1),(0xB420,0xD4)]
    second=SECOND
    if not rare:
        targets.pop(4)
        second=second.replace('cmp #37\nbcc GoEmit\nldy #4\n','').replace('ldy #5\n','ldy #4\n')
    fields=dict(CheckSpecial=0xA749,Emit=0xA620,Lo=0xA638,
                Hi=0xA638+len(targets),Banks=0xA77F if rare else 0xA779)
    first,a=Asm.Pipe.Cold.Lift.assemble(FIRST,fields,0xA614)
    last,b=Asm.Pipe.Cold.Lift.assemble(second,fields,0xA73D)
    assert len(first)==36 and len(last)==(66 if rare else 60)
    assert a['Emit']==fields['Emit'] and b['CheckSpecial']==fields['CheckSpecial']
    assert 0xA73D+len(last)==fields['Banks']
    lo=bytes(p&255 for p,k in targets);hi=bytes(p>>8 for p,k in targets);banks=bytes(k for p,k in targets)
    used=(len(first)+len(lo)+len(hi),len(last)+len(banks))
    assert used==((48,72) if rare else (46,65))
    chunks={0xA614:(first+lo+hi).ljust(49,b'\xea'),0xA73D:(last+banks).ljust(73,b'\xea')}
    assert chunks[0xA73D][:4]==bytes.fromhex('8d6a0108'),'Keep original CdCamera entry prefix exact'
    return dict(source_first=FIRST,source_second=second,chunks=chunks,fields=fields,labels={**a,**b},
                tables=dict(low=lo.hex(),high=hi.hex(),bank=banks.hex()),
                used=used,total=sum(used),available=122,spare=122-sum(used))


def inspect(raw):
    raw=bytes(raw);assert H(raw)in INPUTS
    for pc,n,digest in SPANS:
        at=16+86*8192+(pc&8191);assert H(raw[at:at+n])==digest
    # Current CF row0 high-owner path: >=37 selects descriptor3, which
    # remains C1:B08C even for currently unsupported high raw values.
    get=lambda tag,pc,n:raw[16+(tag&127)*8192+(pc&8191):16+(tag&127)*8192+(pc&8191)+n]
    assert get(0xCF,0xA707,27)==bytes.fromhex('9005f00dc8d00aad6c01490ac901982aa8ad6c010a6d6c0179bfbf')
    assert (get(0xCF,0xBFC2,1),get(0xCF,0xBFC6,1),get(0xCF,0xBFCA,1))==(b'\x8c',b'\xb0',b'\xc1')
    base,rare=program(False),program(True)
    return dict(inspection_only=True,candidate_constructed=False,ROM_copies=0,output_files=0,
        input_SHA256=H(raw),owned_spans=SPANS,
        original_only=dict(used=base['used'],total=base['total'],spare=base['spare']),
        C1_arm=dict(used=rare['used'],total=rare['total'],spare=rare['spare'],fields=rare['fields'],labels=rare['labels'],tables=rare['tables']),
        protected_entry='A73D retains its original STA016A/PHP; old internal A741 edge from A640 would be retired together with the rewritten A614 prefix.',
        semantics='Keep exact14/19/41/10-alternate target identities; direct A73D still skips10-alternate admission. Only proposed >=37 except41 route goes to unchanged C1B08C instead of DD/FC/CF.',
        possible_additional_retirement='Original A3D9..A3E8 Mini emitter15B, only if every genuine ingress/reader closes after its two known selector callers are replaced.',
        missing_for_43B_worker_with_original_only_and_retired_Mini=43-(base['spare']+15),
        qualification=False,pending=['Complete code/data/entry ownership','All-input AXYP/flags/SMC/stack ABI','Full old-route guards and owning entry contract','Measured net Main benefit','IRQ/NMI and ancestor-sensitive callees'])
