"""Private mode-gated NMI bridge, funded inside the existing328-byte owner.

Two guard-only changes fund an exact Mode1 gate before any A-window loan:
FullControl falls through Cancel; DeferAttr saves its stable native X instead
of rebuilding it from unchanged X5HudChrUpper after UpdateScreen. The ROM
pointer guard remains. Source/runtime/native qualification is still required.
"""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_jay_typed_nmi_bridge_v2_1215 as V2
from qualify_cf_history_cursor_1215 import adapt

C=V2.C
H=lambda b:sha256(b).hexdigest()


@lru_cache(None)
def guard():
    source=V2.guard()['source']
    block='''FullControl:
Source22:
cmp #6
Source23:
Long23:
beq Native
Source24:
jmp Cancel
'''
    assert source.count(block)==1
    source=source.replace(block,'',1)
    source=source.replace('Cancel:\n',block.replace('jmp Cancel\n','')+'Cancel:\n',1)
    old='''Source119:
jsr UpdateScreen
Source120:
lda X5HudChrUpper
Source121:
and #$7c
Source122:
lsr
Source123:
lsr
Source124:
tax
'''
    new='''Source119:
txa
pha
jsr UpdateScreen
Source120:
pla
tax
'''
    assert source.count(old)==1
    source=source.replace(old,new,1)
    p=C.assembler().assemble(source,{'PRE':(C.PRE,307)})
    assert len(p['images']['PRE'])==263
    return dict(code=p['images']['PRE'],source=source,symbols=p['symbols'],instructions=p['instructions'],
        proof='FullControl JMP Cancel removed by equivalent fallthrough (3B). DeferAttr saves stable X across native UpdateScreen instead of rederiving it from unchanged HUD upper bits (4B); actual I-set/NMI and callee-state proof required.')


def program(identity_pc,pump_pc):
    assert 0xb800<=pump_pc<0xbd00
    old=V2.program(identity_pc,pump_pc)['source'].split('Bridge:\n',1)[1].split('Pre:\n',1)[0]
    old='Bridge:\n'+old
    assert old.count('php\nbit $01\n')==1
    source=old.replace('php\nbit $01\n','php\nlda $0771\ncmp #1\nbne BridgeDone\nbit $01\n',1)
    source=guard()['source'].replace('Pre:\n',source+'Pre:\n',1)
    p=C.assembler().assemble(source,{'PRE':(C.PRE,307)})
    assert p['symbols']['Pre']-C.PRE==44 and len(p['images']['PRE'])==307
    return dict(code=p['images']['PRE'],source=source,symbols=p['symbols'],instructions=p['instructions'])


def compose(raw,identity_pc=None,pump_pc=None):
    old=C.program();at=C.off(116,C.PRE)
    assert raw[at:at+328]==(old['code']+old['header']).ljust(328,b'\xea')
    body=guard()if identity_pc is None else program(identity_pc,pump_pc)
    data=body['code'].ljust(307,b'\xea')+old['header']+b'\xea'*2
    return raw[:at]+data+raw[at+328:]


def inverse(image,parent,identity_pc=None,pump_pc=None):
    expected=compose(parent,identity_pc,pump_pc);at=C.off(116,C.PRE)
    assert image[at:at+328]==expected[at:at+328]
    return image[:at]+parent[at:at+328]+image[at+328:]


def finite(raw,prog):
    function=adapt(V2,V2.finite,[
        ('[]if high&128 else[0xec,1,a_shadow]if typed else[0xec,a_shadow]',
         '[]if high&128 or mode!=1 else[0xec,1,a_shadow]if typed else[0xec,a_shadow]')])
    return function(raw,prog)


def main():
    function=adapt(V2,V2.main,[
        ('guard_bytes=270,bridge_bytes=37','guard_bytes=263,bridge_bytes=44'),
        ('Corrected37B BIT-NmiR1 ROM gate/0145 A-shadow/exactjob1/realScreenIdentity child plus270B guard.',
         'Mode-gated44B bridge, original ROM guard, real A shadow and ScreenIdentity plus263B guard. DeferAttr stable X is saved on one additional stack byte.'),
        ('jay-typed-nmi-bridge-v2-1215.json','jay-typed-nmi-bridge-v3-1215.json')])
    function.__globals__.update(program=program,compose=compose,inverse=inverse,finite=finite,guard=guard,__file__=__file__)
    return function()


if __name__=='__main__':main()
