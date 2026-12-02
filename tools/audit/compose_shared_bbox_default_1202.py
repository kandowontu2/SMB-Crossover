"""Bypass only the default bounding-box forwarding prefixes.

All owning gates and the original native box calculation remain live. Exact
duplicate mapper emitters fund the worker; no padding, RAM or cache is leased.
"""
from functools import lru_cache
from hashlib import sha256
import compose_shared_e0_ready_exit_1130 as Asm

PARENT='5430f6c5c9e50e5fe0b3d26789430d4c6632a72024c779a814103d93d67ef12b'
CANDIDATE='86228845f5cc3dc96105d304f23459f497dca49db4b2eacfa66eba8ac3341400'
BANK=0xDD
H=lambda raw:sha256(raw).hexdigest()
off=lambda tag,pc:16+(tag&127)*8192+(pc&8191)
FIELDS=dict(First=0xA38E,Second=0xA79B,Third=0xA7BB,Native=0xA779,Slow=0xA785)
TAIL_D9=bytes.fromhex('8d6c01a9aa8d6d01a9d94c5a01')
TAIL_FC=bytes.fromhex('8d6c01a9a48d6d01a9fc4c5a01')
FOOT=bytes.fromhex('8d6a01a9008d6c01a9a08d6d01a9d64c5a01')
SOURCES=(
    (0xA38B,TAIL_D9,'jmp $a2d9',10,'''
cmp #15
bne Continue
rts
Continue:
sbc #17
jmp Second
'''),
    (0xA776,FOOT,'jmp $ad7c',15,'''
pla
pla
pla
tay
pla
plp
jsr $9f4e
jmp $ad7c
clc
rts
nop
'''),
    (0xA798,TAIL_D9,'jmp $a2d9',10,'''
cmp #2
bcc Slow
cmp #19
beq Slow
bne Third
'''),
    (0xA7B8,TAIL_FC,'jmp $a35a',10,'''
sbc #22
cmp #3
bcc Slow
bcs Native
'''),
)


def assemble(text,pc):
    return Asm.assemble(text,pc,FIELDS)


@lru_cache(maxsize=1)
def static_extents(raw=None):
    rows=[]
    for pc,old,lead,size,source in SOURCES:
        code=assemble(source,pc+3)
        assert len(code)<=size and len(old)==size+3,(hex(pc),len(code),size)
        new=assemble(lead,pc)+code.ljust(size,b'\xea')
        assert len(new)==len(old)
        rows.append((off(BANK,pc),old,new))
    rows.append((off(BANK,0xA716),bytes.fromhex('200ca0'),assemble('jsr First',0xA716)))
    return tuple(rows)


def ownership(raw):
    for tag,pc,old in (
        (BANK,0xA2D9,TAIL_D9),(BANK,0xA35A,TAIL_FC),(BANK,0xAD7C,FOOT),
        (BANK,0xA00C,bytes.fromhex('ad0260c90ff00218603860')),
        (0xDA,0xA000,bytes.fromhex('ad0260c911f00218603860')),
        (0xCD,0xA000,bytes.fromhex('ad0260c912f00218603860')),
        (0xC1,0xADD8,bytes.fromhex('08ad0260c924f00ae927c9039004284c4e9f')),
    ):
        at=off(tag,pc)
        assert raw[at:at+len(old)]==old,('Box source/anchor preimage',hex(tag),hex(pc))
    for at,old,new in static_extents():
        assert raw[at:at+len(old)]==old,('Box owned preimage',hex(at))


def transform(raw,reverse=False):
    if not reverse:ownership(raw)
    image=bytearray(raw)
    for at,old,new in static_extents():
        before,after=(new,old)if reverse else(old,new)
        assert raw[at:at+len(before)]==before,('Box local extent',hex(at),reverse)
        image[at:at+len(after)]=after
    image=bytes(image)
    if reverse:ownership(image)
    return image


def compose(raw):
    assert H(raw)==PARENT
    image=transform(raw)
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    raw=transform(image,True)
    assert transform(raw)==image
    if expected_parent is not None:
        assert H(raw)==(H(expected_parent)if isinstance(expected_parent,bytes)else expected_parent)
    return raw


def describe():
    return dict(parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,
        hook=[BANK,0xA716],worker=FIELDS,
        exact_owning_raw_paths=[15,17,18,19,36,39,40,41],
        original_DA_CD_C1_owning_and_auth_functions_unchanged=True,
        original_native_9F4E_and_D6_A000_support_cleanup_unchanged=True,
        duplicate_emitters_only=True,added_cycles_per_original_funded_emitter=3,
        original_public_and_Own_entries_fixed=True,new_RAM=0,ROM_writer=False)
