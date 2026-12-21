"""Private menu-fast bridge; mode LDA N/Z are killed by actual guard entry.

Only the zero-mode path avoids PHP/PLP. Carry/overflow stay exact, and every
path reaches the literal first guard LDA before any old N/Z can be observed.
The full public continuation and source/native timing need qualification.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_jay_typed_nmi_bridge_v3_1215 as V3
from qualify_cf_history_cursor_1215 import adapt

C=V3.C
H=lambda b:sha256(b).hexdigest()
guard=V3.guard


def program(identity_pc,pump_pc):
    old=V3.program(identity_pc,pump_pc)['source']
    before='Bridge:\nphp\nlda $0771\ncmp #1\nbne BridgeDone\nbit $01\n'
    after='Bridge:\nlda $0771\nbeq Pre\nphp\nbit $01\n'
    assert old.count(before)==1
    source=old.replace(before,after,1)
    p=C.assembler().assemble(source,{'PRE':(C.PRE,307)})
    assert p['symbols']['Pre']-C.PRE==42 and len(p['images']['PRE'])==305
    return dict(code=p['images']['PRE'],source=source,symbols=p['symbols'],instructions=p['instructions'])


def compose(raw,identity_pc=None,pump_pc=None):
    old=C.program();at=C.off(116,C.PRE)
    assert raw[at:at+328]==(old['code']+old['header']).ljust(328,b'\xea')
    body=guard()if identity_pc is None else program(identity_pc,pump_pc)
    return raw[:at]+body['code'].ljust(307,b'\xea')+old['header']+b'\xea'*2+raw[at+328:]


def inverse(image,parent,identity_pc=None,pump_pc=None):
    expected=compose(parent,identity_pc,pump_pc);at=C.off(116,C.PRE)
    assert image[at:at+328]==expected[at:at+328]
    return image[:at]+parent[at:at+328]+image[at+328:]


def finite(raw,p):
    function=adapt(V3.V2,V3.V2.finite,[
        ('[]if high&128 else[0xec,1,a_shadow]if typed else[0xec,a_shadow]',
         '[]if high&128 or mode==0 else[0xec,1,a_shadow]if typed else[0xec,a_shadow]'),
        ("if cpu.pc==prog['symbols']['Pre']:break","if cpu.pc==prog['symbols']['Pre']+3:break"),
        ('assert(cpu.x,cpu.y,cpu.p,cpu.sp)==(19,13,status,0xe0)',
         "assert(cpu.x,cpu.y,cpu.p&0x7d,cpu.sp)==(19,13,status&0x7d,0xe0)\n        assert cpu.p&0x82==((m[0x73ed]&0x80)|(2 if m[0x73ed]==0 else 0))")])
    return function(raw,p)


def main():
    # Adapt only the qualification observer's entry boundary: the first real
    # guard LDA is consumed in BOTH reference and candidate before flags compare.
    function=adapt(V3.V2,V3.V2.main,[
        ('guard_bytes=270,bridge_bytes=37','guard_bytes=263,bridge_bytes=42'),
        ("if pc==p['symbols']['Pre']:","if pc==p['symbols']['Pre']+3:"),
        ("assert m.bridge_entry==m.bridge_exit,('Immediate bridge continuation',m.bridge_entry,m.bridge_exit)",
         "assert {k:v for k,v in m.bridge_entry.items()if k!='regs'}=={k:v for k,v in m.bridge_exit.items()if k!='regs'}\n                    assert m.bridge_entry['regs'][:2]==m.bridge_exit['regs'][:2]\n                    assert m.bridge_entry['regs'][2]&0x7d==m.bridge_exit['regs'][2]&0x7d\n                    assert m.bridge_entry['regs'][3]==m.bridge_exit['regs'][3]"),
        ('jay-typed-nmi-bridge-v2-1215.json','jay-typed-nmi-bridge-v4-1215.json'),
        ('Corrected37B BIT-NmiR1 ROM gate/0145 A-shadow/exactjob1/realScreenIdentity child plus270B guard.',
         'Menu-fast42B bridge plus263B guard. Initial mode LDA N/Z are killed by first literal Pre LDA; C/V remain exact. Full NMI public comparison stays strict.')])
    function.__globals__.update(program=program,compose=compose,inverse=inverse,finite=finite,guard=guard,__file__=__file__)
    return function()


if __name__=='__main__':main()
