"""Add raw6 Pit/GB Pit to the exact Parodius area's joint A102 ingress.

Only C38 DFE8's owned23-byte resident is replaced. The root-owned A102 BE60
entry must select raw6 before its Parodius-specific checks. This component
does not mount a Pit player or qualify its event, menu or sound-test policy.
"""
from hashlib import sha256
from pathlib import Path

import compose_parodius_area_1212 as Area

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
PARENT='ae2ea6efc0c16b97369514181617d1831032936bd464e181a990200eb319687f'
HOST_ENTRY=0xbe60
OLD=bytes.fromhex('ad0260c912d008a9e68d15514c60be4cfe99eaeaeaeaea')
# LDA6002; CMP6; BEQ Map; CMP18; BNE Legacy; Map:LDAE6;STA5115;
# JMPBE60; Legacy:JMP99FE; NOP. CMP18 retains all original flags for others.
NEW=bytes.fromhex('ad0260c906f004c912d008a9e68d15514c60be4cfe99ea')


def plan(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    at=off(38,0xdfe8);assert raw[at:at+23]==OLD and len(NEW)==23
    return (dict(bank=38,PC=0xdfe8,offset=at,before=OLD,after=NEW,
        role='Raw6 andraw18 resident enter root-owned A102 BE60, allotherraw retain FE99FE'),)


def compose(raw):
    out=bytearray(raw)
    for row in plan(raw):
        at=row['offset'];out[at:at+len(row['after'])]=row['after']
    return bytes(out)


apply=compose


def inverse(image):
    image=bytes(image);at=off(38,0xdfe8);assert image[at:at+23]==NEW
    out=bytearray(image);out[at:at+23]=OLD;raw=bytes(out)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=Area.ROM.read_bytes()
    if H(raw)==PARENT:return raw
    if H(raw)==Area.PARENT:return Area.compose(raw)
    return inverse(raw)
