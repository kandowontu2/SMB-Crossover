"""Direct E0 leaf exit after the unchanged D7/WWF ready resolver.

Only E0 leaves use the direct exit. Other ready banks retain the original
SFC/D7 return. Three equivalent Mike wrappers fund the worker while keeping
their public and original Own entries fixed. No new RAM or cache is used.
"""
from functools import lru_cache
from hashlib import sha256
import prince_private_first_1129 as Asm

PARENT='b96c8832f0565e52fb11c137d6ff07072ffca289979ce8a599ca1ac3f22f091f'
CANDIDATE='cbc483eb7c192e0b84ff1576687338b288439822e9487234315a0997ed51e240'
BANK=0xE0
HOOK=0xB7BF
COMMON=bytes.fromhex('8d6c01a9aa8d6d01a9da4c5a01')
READY_CONTEXT=bytes.fromhex('b02a88f011a92b8d6c01a9b28d6d016868a9c34c6301a82039b6900fb9dcb78d6c01b9ddb78d6d01b9deb760')
TABLE_SHA256='19b85930226440162a178db781c83690af6939e4a90521413194fc176b6343e5'
FUNDER=(
 ('JnGraphicsDispatch',0xA540,0x66,'bne',bytes.fromhex('ad0260c910d0034c5ca58d6a01a9668d6c01a9aa8d6d01a9da4c5a014cf4a1')),
 ('JnPortraitDispatch',0xA55F,0x80,'bne',bytes.fromhex('ad0260c910d0034c7ba58d6a01a9808d6c01a9aa8d6d01a9da4c5a014c6ba2')),
 ('JnInjuryStartDispatch',0xA5CB,0xCE,'jmp',bytes.fromhex('ad0260c910d0034ce7a58d6a01a9ce8d6c01a9aa8d6d01a9da4c5a014c31a1')),
)
ORIGINS=(0xA54E,0xA56D,0xA5DA)
FIELDS=dict(Shared=0xA530,Piece2=ORIGINS[1],Piece3=ORIGINS[2])
SOURCES=(
 '''lda $b7de,y
cmp #$e0
beq Piece2
sec
rts
''',
 '''sta $0179
tsx
txa
adc #4
tax
txs
pla
tay
bcc Piece3
''',
 '''pla
tax
pla
sta $016a
plp
ora #0
jmp ($016c)
''',
)


def H(raw):return sha256(raw).hexdigest()


def off(tag,pc):return 16+(tag&127)*8192+(pc&8191)


def assemble(text,pc,fields=None):
    return Asm.Pipe.Cold.Lift.assemble(text,dict(FIELDS,**(fields or {})),pc)[0]


@lru_cache(maxsize=1)
def static_extents(raw=None):
    rows=[]
    for (name,pc,low,method,old),origin,source in zip(FUNDER,ORIGINS,SOURCES,strict=True):
        lead=assemble('lda $6002\ncmp #16\nbeq Own\nsta $016a\n'
                      f'lda #${low:02x}\n{method} Shared\n',pc,dict(Own=pc+28))
        assert pc+len(lead)==origin
        room=28-len(lead)
        worker=assemble(source,origin)
        assert len(worker)<=room and len(old)==31
        new=lead+worker.ljust(room,b'\xea')+old[-3:]
        assert len(new)==31 and new[28:]==old[28:]
        rows.append((off(BANK,pc),old,new))
    rows.append((off(BANK,HOOK),bytes.fromhex('b9deb7'),assemble('jmp $a54e',HOOK)))
    return tuple(rows)


def ownership(raw):
    assert len(raw)==2097168
    assert raw[off(BANK,0xA530):off(BANK,0xA530)+13]==COMMON
    assert raw[off(BANK,0xB639):off(BANK,0xB639)+13]==bytes.fromhex('ade85f2907c906b00238601860')
    assert raw[off(BANK,0xB797):off(BANK,0xB7C3)]==READY_CONTEXT
    assert H(raw[off(BANK,0xB7DC):off(BANK,0xB848)])==TABLE_SHA256
    for at,old,_ in static_extents():
        assert raw[at:at+len(old)]==old,('E0 ready exit preimage',hex(at))


def transform(raw,reverse=False):
    if not reverse:ownership(raw)
    out=bytearray(raw)
    for at,old,new in static_extents():
        before,after=(new,old)if reverse else(old,new)
        assert raw[at:at+len(before)]==before,('E0 ready extent',hex(at),reverse)
        out[at:at+len(after)]=after
    image=bytes(out)
    if reverse:ownership(image)
    return image


def compose(raw):
    image=transform(raw)
    if H(raw)==PARENT:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    raw=transform(image,True)
    assert compose(raw)==image
    if expected_parent is not None:
        assert H(raw)==(H(expected_parent)if isinstance(expected_parent,bytes)else expected_parent)
    return raw


def describe():
    return dict(parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,
        hook=[BANK,HOOK],pieces=[[BANK,pc,len(assemble(s,pc))]for pc,s in zip(ORIGINS,SOURCES)],
        owning_checks_and_target_table_unchanged=True,only_ready_E0_leaves_shortcut=True,
        other_ready_banks_original_SFC_return=True,
        helper_existing_frame='discard resolver SFC return/saved D7/near return; restore original Y/X/arg/P; retain original outer SFC return and saved bank',
        original_public_and_Own_entries_fixed=True,new_RAM=0,ROM_writer=False)
