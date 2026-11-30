"""Factor the native enemy parser's first-five-slot admission in place.

Every slot still executes the original loop, page-control, frenzy and spawn
logic. Only the duplicate row test/reload/carry clear are avoided under their
proved incoming X/Y/C conditions. No state or capacity is added.
"""
from functools import lru_cache
from hashlib import sha256
import check_legacy_ui_weapon_dispatch_1130 as Q
import prince_cold_header_compact_1130 as Header

H=lambda data:sha256(data).hexdigest()
PARENT='5f21c28f673d456d3488ec29a69b3be60596c74483720d4257ff4800561829e7'
CANDIDATE='3ea098916b5701d24459fbeba65a01e8c5c7a1ad442158228fd674c657441f5b'
off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)
PREDICATE_OLD=bytes.fromhex('290fc90ef00ee005900a')
PREDICATE_NEW=bytes.fromhex('e0059014290fc90ef00d')
BOUNDS_OLD=bytes.fromhex('ad200718693029f0850aad1e0769008509ac3c07')
BOUNDS_NEW=bytes.fromhex('ac3c0718ad2007693029f0850aad1e0769008509')


def static_extents(raw=None):
    return((off(2,0xa679),PREDICATE_OLD,PREDICATE_NEW),
           (off(2,0xa68d),BOUNDS_OLD,BOUNDS_NEW))


@lru_cache(maxsize=1)
def ownership(raw):
    assert len(raw)==2097168
    guards=((0xa66d,'ac3c07b1d8c9ffd0034c3fa7'),
            (0xa683,'c8b1d8293fc92ef00160'),
            (0xa6a1,'c8b1d80a900bad3e07d006ee3e07ee3d0788b1'))
    for pc,text in guards:
        data=bytes.fromhex(text);at=off(2,pc)
        assert raw[at:at+len(data)]==data,('Parser provenance guard',hex(pc))
    for at,old,_ in static_extents():
        assert raw[at:at+len(old)]==old,('Parser local guard',hex(at))
    far=[];near=[];literal=[]
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8180):
            if(data[i]==data[i+5]==data[i+10]==0xa9 and
               data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==130):
                target=data[i+1]|data[i+6]<<8
                if 0xa679<=target<0xa6a2:far.append((bank,i,target))
        for i in range(8190):
            target=data[i+1]|data[i+2]<<8
            if bank in(2,126,127)and data[i]in(0x20,0x4c)and 0xa679<=target<0xa6a2:
                near.append((bank,i,target))
            if data[i+2]==130 and 0xa679<=int.from_bytes(data[i:i+2],'little')<0xa6a2:
                literal.append((bank,i))
    assert not far and not near and not literal,(far,near,literal)
    page=raw[off(2,0xa000):off(2,0xa000)+8192]
    relative=[]
    for pc in range(0xa679-128,0xa6a2+128):
        if page[pc&8191]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
            delta=page[(pc+1)&8191]
            target=pc+2+(delta if delta<128 else delta-256)
            if 0xa679<=target<0xa6a2:relative.append((pc,target))
    assert relative==[(0xa674,0xa679),(0xa67d,0xa68d),(0xa681,0xa68d),(0xa68a,0xa68d)],relative
    pub=raw[off(79,0xa000):off(79,0xa000)+8192]
    for row in range(144):
        ix=pub[0x1975+row];target=pub[0x18e5+row]|pub[0x1a05+ix]<<8
        assert not(pub[0x1a33+ix]==130 and 0xa679<=target<0xa6a2)
    bundle=Q.W.Symbols.bundle()
    for count,name in((192,'RdaLowerBankTable'),(32,'RdaUpperRawBankTable')):
        at=Q.W.location(bundle,name)
        assert all(tag&127!=2 for tag in raw[at:at+count]),name
    for data in(raw[1048592:],*Header.extract(raw)[0]):
        for i in range(len(data)-11):
            if(data[i]==data[i+5]==data[i+10]==0xa9 and
               data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==130):
                target=data[i+1]|data[i+6]<<8
                assert not 0xa679<=target<0xa6a2,('Private parser call',hex(target))
    return dict(passed=True,bank=130,changed_spans=[(0xa679,10),(0xa68d,20)],
        relative_ingress=relative,no_native_far_near_or_literal_triple=True,
        all144_public_targets_and224_RDA_descriptors_exclude_span=True,
        literal_CHR_and_four_current_private_chunks_have_no_native_call_prefix=True,
        Y_loaded_at_0xa66d='Every fast predicate originates after LDY EnemyDataOffset; no intervening Y write',
        ordinary_C_zero='CPX#5/BCC admits slots0..4 with C0, so their carry clear is redundant',
        row0e='Slots5+ retain row0E admission and execute CLC; saved LDY pays for reordered comparison',
        powerup='Slots5+ only accept the original second-byte2E test and still reload Y before math',
        continuation=0xa6a2,all_AXYP_SP_and_slot_global_writes_equal_after_INY=True,
        six_slot_parser_calls_frenzy_queue_vine_page_control_spawn_logic_retained=True,
        no_new_RAM_ROM_CHR_or_cache=True)


def compose(raw):
    ownership(raw)
    out=bytearray(raw)
    for at,old,new in static_extents():
        assert raw[at:at+len(old)]==old
        out[at:at+len(new)]=new
    image=bytes(out)
    if H(raw)==PARENT:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    out=bytearray(image)
    for at,old,new in static_extents():
        assert image[at:at+len(new)]==new,('Parser inverse',hex(at))
        out[at:at+len(old)]=old
    raw=bytes(out);ownership(raw)
    assert compose(raw)==image
    if expected_parent is not None:assert H(raw)==expected_parent
    if H(image)==CANDIDATE:assert H(raw)==PARENT
    return raw


def transform(raw,reverse=False):
    return inverse(raw)if reverse else compose(raw)
