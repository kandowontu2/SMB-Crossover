"""Collapse only the completed Nr far frame before its existing public route.

All selectors, class/alternate tables, and owning public services remain exact.
The reset prefix and rare helper relocate by one byte inside their owned area;
one of the helper's three explicit NOPs funds the transport-equivalent tail.
"""
from functools import lru_cache
from hashlib import sha256
import prince_private_first_1129 as Asm
import prince_cold_header_compact_1130 as Header
import check_legacy_ui_weapon_dispatch_1130 as Q

H=lambda b:sha256(b).hexdigest()
PARENT='f7e26f1e35ff981c8450109d8c065d6fb08cd3480073c83d994c46c7e7017d9e'
CANDIDATE='769fe948a95818fbdf5dc2011736b5ecc456bc1121ed6e4231e23519bee78e6c'
off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)
OLD=bytes.fromhex('0a0a8d6c01a9b669008d6d0198aa6868a9cf4c0da689eb4cae0f70f95abc1d7e7ff5588cffffffffff0848ad0260d007ad0a73c904f023ad0260c914f01cc915f018c917f01468284c04a48aa8babd01017d02014cfba4eaeaea')
CALLERS=(0xa0e6,0xa147,0xa1a8,0xa209,0xa26a,0xa2cb,0xa353,0xa3b4,0xa415,0xa476,0xa4d7,0xa5d7,0xa64c,0xa6af,0xaadf)
TAIL='''asl a
asl a
sta $016c
; The fifteen rows are0..14, so their public high byte is alwaysB6.
; Saved entry P is restored below before any callee can consume it.
lda #$b6
sta $016d
tya
tax
pla
pla
; Consume the original Nr saved Y/P frame.
pla
tay
plp
; Discard only the completed Nr SFC return word, retaining its saved bank.
pla
pla
lda #$cf
sta $0162
jmp $0163
'''
RESET='''php
pha
lda $6002
bne CheckSelected
lda $730a
cmp #4
beq Own
CheckSelected:
lda $6002
cmp #20
beq Own
cmp #21
beq Own
cmp #23
beq Own
pla
plp
jmp $a404
'''
RARE='''txa
tay
tsx
lda $0101,x
adc $0102,x
jmp $a4fb
nop
nop
'''


@lru_cache(maxsize=1)
def static_extents(raw=None):
    assemble=Asm.Pipe.Cold.Lift.assemble
    tail,_=assemble(TAIL,{},0xa509)
    reset,_=assemble(RESET,dict(Own=0xa563),0xa533)
    rare,_=assemble(RARE,{},0xa555)
    assert(len(tail),len(reset),len(rare))==(27,34,14)
    table=OLD[21:36]
    assert len(table)==15 and len(set(table))==15
    new=tail+table+reset+rare
    assert len(new)==len(OLD)==90
    return((off(252,0xa509),OLD,new),
           (off(252,0xa4fe),bytes.fromhex('1ea5'),bytes.fromhex('24a5')),
           (off(252,0xa1e3),bytes.fromhex('54a5'),bytes.fromhex('55a5')),
           (off(221,0xa096),bytes([0x32]),bytes([0x33])))


@lru_cache(maxsize=1)
def ownership(raw):
    assert len(raw)==2097168
    guards=((252,0xa4fb,'a20edd1ea5f004ca10f8004c16a7'),
            (252,0xa1e2,'4c54a5'),(252,0xa824,'8a0a0a4c09a5'),
            (221,0xa095,'a9328d6c01a9a58d6d01a9fc205a01'))
    for bank,pc,text in guards:
        data=bytes.fromhex(text);at=off(bank,pc)
        assert raw[at:at+len(data)]==data,('Nr guard',bank,hex(pc))
    assert raw[off(252,0xa509):off(252,0xa563)]==OLD
    table=OLD[21:36]
    page=raw[off(252,0xa000):off(252,0xa000)+8192]
    for row,pc in enumerate(CALLERS):
        assert page[pc&8191:(pc&8191)+3]==bytes.fromhex('20cca1')
        ret=pc+2
        assert table[row]==((ret&255)+(ret>>8)+1)&255
    far=[];near=[];transitive_near=[]
    transitive={0xa4fb,0xa716,0xa824}
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8180):
            if(data[i]==data[i+5]==data[i+10]==0xa9 and
               data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==252):
                target=data[i+1]|data[i+6]<<8
                if 0xa509<=target<0xa563:far.append((bank,0xa000+i,target))
                assert target not in transitive,('Unexpected transitive far entry',bank,hex(target))
        if bank in(124,126,127):
            for i in range(8190):
                target=data[i+1]|data[i+2]<<8
                if data[i]in(0x20,0x4c)and 0xa509<=target<0xa563:
                    near.append((bank,i,target))
                if data[i]in(0x20,0x4c)and target in transitive:
                    transitive_near.append((bank,i,target))
    assert far==[(93,0xa095,0xa532)],far
    assert near==[(124,0x1e2,0xa554),(124,0x827,0xa509),(127,0x203,0xa560)],near
    assert transitive_near==[(124,0x506,0xa716),(124,0x55d,0xa4fb),
                            (124,0x71d,0xa824),(124,0x8d2,0xa824)],transitive_near
    # The fixed-bank alias is an operand: CMP#$20/RTS/LDA$BD.
    assert raw[off(127,0xe202):off(127,0xe202)+5]==bytes.fromhex('c92060a5bd')
    for pc in range(0xa509-128,0xa563+128):
        if page[pc&8191]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
            delta=page[(pc+1)&8191]
            target=pc+2+(delta if delta<128 else delta-256)
            assert not(0xa509<=target<0xa563 and not 0xa509<=pc<0xa563),(hex(pc),hex(target))
    pub=raw[off(79,0xa000):off(79,0xa000)+8192]
    for row in range(144):
        ix=pub[0x1975+row];target=pub[0x18e5+row]|pub[0x1a05+ix]<<8
        assert not(pub[0x1a33+ix]==252 and(0xa509<=target<0xa563 or target in transitive))
    # Conservative literal triples find only an independently named music asset.
    triples=[]
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            if data[i+2]==252 and 0xa509<=int.from_bytes(data[i:i+2],'little')<0xa563:
                triples.append((bank,i,data[i:i+3].hex()))
    assert triples==[(54,0xa84,'57a5fc')],triples
    bundle=Q.W.Symbols.bundle()
    seg=next(s for s in bundle['segs'].values()if s.get('name')=='"XG_MUSIC_36"')
    assert int(seg['ooffs'],0)==16+54*8192 and int(seg['size'],0)==8192
    for count,bs,hs in((192,'RdaLowerBankTable','RdaLowerHighTable'),(32,'RdaUpperRawBankTable','RdaUpperRawHighTable')):
        at=Q.W.location(bundle,bs)
        assert all(tag&127!=124 for tag in raw[at:at+count]),bs
    # Directly authenticate either retained current header format. No legacy
    # constants or repacker hooks are patched by this native-only component.
    chunks=Header.extract(raw)[0]
    for data in(raw[1048592:],*chunks):
        for i in range(len(data)-11):
            if(data[i]==data[i+5]==data[i+10]==0xa9 and
               data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==252):
                target=data[i+1]|data[i+6]<<8
                assert not(0xa509<=target<0xa563 or target in transitive),('Private target',hex(target))
    for target in transitive:
        for pc in range(target-130,target+129):
            if page[pc&8191]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                delta=page[(pc+1)&8191]
                assert pc+2+(delta if delta<128 else delta-256)!=target,('Transitive relative entry',hex(pc),hex(target))
    return dict(passed=True,owned_span=[252,0xa509,0xa563],bytes=90,
        actual_native_far=[(221,0xa095,0xa532)],near=[(252,0xa1e2,0xa554),(252,0xa827,0xa509)],
        fixed_alias='E203 is the immediate of E202 CMP#$20, not an instruction',
        literal_alias='B6:AA84 is in compiled XG_MUSIC_36 asset',
        all144_public_targets_exclude_span=True,all224_RDA_descriptors_excludeFC=True,
        literal_CHR_and_four_Prince_chunks_exclude_native_call_prefix=True,
        exact_fifteen_return_hashes=True,hash_old_new=[0xa51e,0xa524],
        public_setup_reachable_only_from_bounded_15_entry_lookup=True,
        direct_old_and_compact_header_reader=True,
        Reset_old_new=[0xa532,0xa533],rare_old_new=[0xa554,0xa555],
        only_one_of_three_explicit_NOP_bytes_retired=True,
        no_new_RAM_CHR_or_ROM_capacity=True)


def compose(raw):
    ownership(raw)
    out=bytearray(raw)
    for at,old,new in static_extents():
        assert raw[at:at+len(old)]==old,('Nr preimage',hex(at))
        out[at:at+len(new)]=new
    image=bytes(out)
    if H(raw)==PARENT:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    out=bytearray(image)
    for at,old,new in static_extents():
        assert image[at:at+len(new)]==new,('Nr inverse',hex(at))
        out[at:at+len(old)]=old
    raw=bytes(out);ownership(raw)
    assert compose(raw)==image
    if expected_parent is not None:assert H(raw)==expected_parent
    if H(image)==CANDIDATE:assert H(raw)==PARENT
    return raw


def transform(raw,reverse=False):
    return inverse(raw)if reverse else compose(raw)
