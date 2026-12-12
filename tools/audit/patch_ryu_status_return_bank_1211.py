"""Versioned fixed-preimage E109/E110 status return-bank correction.

The inherited return loadedA9D before restoring5115. Restore the saved caller
A bank first, then keep the old LDA9D/PLA/RTS register/flag tail unchanged.
No frozen constructor, RAM allocation, sample image or other bank changes.
"""
from hashlib import sha256

H=lambda data:sha256(data).hexdigest()
BANKS=(109,110)
PC=0xed1a
BEFORE=bytes.fromhex('688d4501a99d8d15516860')
AFTER=bytes.fromhex('688d45018d1551a99d6860')
off=lambda bank,pc:16+bank*8192+(pc&8191)


def plan():
    return tuple(dict(bank=bank,PC=PC,offset=off(bank,PC),before=BEFORE,after=AFTER)for bank in BANKS)


def apply(image):
    image=bytes(image);out=bytearray(image)
    assert image[:4]==b'NES\x1a'and image[4]==64
    for row in plan():
        at=row['offset'];assert image[at:at+len(BEFORE)]==BEFORE,('Status return preimage',row['bank'])
        out[at:at+len(AFTER)]=AFTER
    return bytes(out)


def inverse(image):
    image=bytes(image);out=bytearray(image)
    for row in plan():
        at=row['offset'];assert image[at:at+len(AFTER)]==AFTER
        out[at:at+len(BEFORE)]=BEFORE
    restored=bytes(out);assert apply(restored)==image;return restored


def instructions():
    return [dict(PC=PC,op='PLA',mode='imp'),dict(PC=PC+1,op='STA',mode='abs',operand=0x145),
        dict(PC=PC+4,op='STA',mode='abs',operand=0x5115),dict(PC=PC+7,op='LDA',mode='imm',operand=0x9d),
        dict(PC=PC+9,op='PLA',mode='imp'),dict(PC=PC+10,op='RTS',mode='imp')]
