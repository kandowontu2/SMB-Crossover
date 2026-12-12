"""Fixed-preimage A102/E return overlay; preserve main shadow and caller A.

ECF5 -> B500 is the actual A7 RemainingAudioTick status ancestry. Other
registered joint status callers retain their original A29 return. The helper
uses existing live stack cells inside the previously funded A102 host slot.
"""
from hashlib import sha256
import json
from pathlib import Path

H=lambda data:sha256(data).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
off=lambda bank,pc:16+bank*8192+(pc&8191)
FUNDING=ROOT/'docs/qa/kirby-bank-lease-review-1211.json'
FUNDING_SHA='04a9c786ae216440bdc29e2910f9d43203deccca6f4462808510d1c680182201'
HELPER=0xbe58
HELPER_BEFORE=bytes.fromhex('d60100a00d012b42810d1933f7020f0eb1d56d0e0100860e81ac0500509f09e50bf4836f2839101101f0f1000c22501df6f0300c12')
HELPER_AFTER=bytes.fromhex('488a48babd02019d040108bd0501c9f5d017bd0601c9ecd010bd0901d00bbd0a01c9b5d004a987d002a99d9d02012868aa684c1aed')
FOOTER_BEFORE=bytes.fromhex('688d4501a99d8d15516860')
FOOTER_AFTER=bytes.fromhex('8d1551688d45016860eaea')


def funding():
    raw=FUNDING.read_bytes();assert H(raw)==FUNDING_SHA;q=json.loads(raw);host=q['packing']['host_proposal']
    a,z=off(102,HELPER),off(102,HELPER)+len(HELPER_AFTER)
    assert host['file_half_open'][0]<=a<z<=host['file_half_open'][1]
    assert all(z<=row['new_span'][0]or row['new_span'][1]<=a for row in q['packing']['placements'])
    return dict(receipt=FUNDING.relative_to(ROOT).as_posix(),SHA256=FUNDING_SHA,
        granted_host_span=host['file_half_open'],helper_span=[a,z],retained_streams_disjoint=True,new_RAM=0)


def plan():
    funding();rows=[dict(bank=102,PC=0xbe2b,before=bytes.fromhex('488a48'),after=bytes.fromhex('4c58be')),
        dict(bank=102,PC=HELPER,before=HELPER_BEFORE,after=HELPER_AFTER)]
    rows += [dict(bank=bank,PC=0xed1a,before=FOOTER_BEFORE,after=FOOTER_AFTER)for bank in(109,110)]
    for row in rows:row['offset']=off(row['bank'],row['PC']);assert len(row['before'])==len(row['after'])
    return tuple(rows)


def apply(image):
    image=bytes(image);out=bytearray(image);assert image[:4]==b'NES\x1a'and image[4]==64
    for row in plan():
        at=row['offset'];assert image[at:at+len(row['before'])]==row['before'],('Return-bank overlay preimage',row['bank'],hex(row['PC']))
        out[at:at+len(row['after'])]=row['after']
    return bytes(out)


def inverse(image):
    image=bytes(image);out=bytearray(image)
    for row in plan():
        at=row['offset'];assert image[at:at+len(row['after'])]==row['after'];out[at:at+len(row['before'])]=row['before']
    restored=bytes(out);assert apply(restored)==image;return restored


def instructions():
    opcodes={0x48:('PHA','imp',1),0x8a:('TXA','imp',1),0xba:('TSX','imp',1),0xbd:('LDA','abx',3),
        0x9d:('STA','abx',3),0x08:('PHP','imp',1),0xc9:('CMP','imm',2),0xd0:('BNE','rel',2),0xa9:('LDA','imm',2),
        0x28:('PLP','imp',1),0x68:('PLA','imp',1),0xaa:('TAX','imp',1),0x4c:('JMP','abs',3),
        0x8d:('STA','abs',3),0x60:('RTS','imp',1),0xea:('NOP','imp',1)}
    rows=[]
    for bank,pc,data in((102,HELPER,HELPER_AFTER),(109,0xed1a,FOOTER_AFTER),(110,0xed1a,FOOTER_AFTER)):
        at=0
        while at<len(data):
            op,mode,size=opcodes[data[at]];value=int.from_bytes(data[at+1:at+size],'little')if size>1 else None
            if mode=='rel':value=pc+at+2+(value if value<128 else value-256)
            rows.append(dict(bank=bank,PC=pc+at,op=op,mode=mode,operand=value));at+=size
    return rows
